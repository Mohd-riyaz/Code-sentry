"""Real GitHub App adapter: installation-based and read-only.

Required configuration:
* GITHUB_APP_ID
* GITHUB_APP_PRIVATE_KEY_PATH
* An installation with access to the selected repositories.

Required repository permissions:
* Contents: read-only
* Pull requests: read-only
* Metadata: read-only

The archive-download method is currently limited to GitHub.com and must be
tested before it is connected to validation.
"""

from __future__ import annotations

import base64
import re
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx
import jwt

from app.core.errors import NotFoundError
from app.services.github.base import (
    GitHubAdapter,
    GitHubChangedFileData,
    GitHubError,
    GitHubFileContentData,
    GitHubNotFoundError,
    GitHubPermissionError,
    GitHubPullRequestData,
    GitHubRateLimitedError,
    GitHubRepositoryData,
    GitHubTimeoutError,
)

API_VERSION = "2022-11-28"
MAX_ARCHIVE_BYTES = 50 * 1024 * 1024


class GitHubAppAdapter(GitHubAdapter):
    is_mock = False

    def __init__(
        self,
        *,
        app_id: str,
        private_key_path: str,
        api_url: str = "https://api.github.com",
        request_timeout: float = 20.0,
        page_size: int = 50,
    ) -> None:
        self.app_id = app_id
        self.private_key = Path(private_key_path).read_text()
        self.api_url = api_url.rstrip("/")
        self.timeout = request_timeout
        self.page_size = page_size
        self._installation_token_cache: dict[int, tuple[str, float]] = {}

    # --- authentication ----------------------------------------------------

    def _app_jwt(self) -> str:
        now = int(time.time())
        payload = {
            "iat": now - 60,
            "exp": now + 600,
            "iss": self.app_id,
        }
        return jwt.encode(payload, self.private_key, algorithm="RS256")
    def list_revision_files(
        self,
        full_name: str,
        base_sha: str,
        head_sha: str,
    ) -> list[GitHubChangedFileData]:
        """Compare two recorded commits using the GitHub REST API."""
        sha_pattern = r"[0-9a-fA-F]{40}"

        if not re.fullmatch(sha_pattern, base_sha):
            raise GitHubError("A full base commit SHA is required.")

        if not re.fullmatch(sha_pattern, head_sha):
            raise GitHubError("A full head commit SHA is required.")

        repo = self.get_repository(full_name)

        if repo.installation_id is None:
            raise GitHubError(
                "Repository has no GitHub App installation ID."
            )

        # Use the canonical repository name returned by GitHub.
        parts = repo.full_name.split("/")

        if len(parts) != 2 or any(
            not re.fullmatch(r"[A-Za-z0-9_.-]+", part)
            or part in {".", ".."}
            for part in parts
        ):
            raise GitHubError("Invalid repository name.")

        owner, name = parts

        payload = self._request(
            "GET",
            (
                f"/repos/{owner}/{name}/compare/"
                f"{base_sha.lower()}...{head_sha.lower()}"
            ),
            installation=repo.installation_id,
            params={"per_page": 1, "page": 1},
        )

        if not isinstance(payload, dict):
            raise GitHubError("GitHub returned an invalid comparison.")

        items = payload.get("files")

        if not isinstance(items, list):
            raise GitHubError(
                "GitHub did not return the changed-file list."
            )

        if len(items) >= 300:
            raise GitHubError(
                "The comparison reached GitHub's changed-file limit; "
                "a complete review cannot be guaranteed."
            )

        changed_files: list[GitHubChangedFileData] = []

        for item in items:
            if not isinstance(item, dict) or not isinstance(
                item.get("filename"), str
            ):
                raise GitHubError(
                    "GitHub returned invalid changed-file data."
                )

            changed_files.append(
                GitHubChangedFileData(
                    path=item["filename"],
                    change_type=item.get("status", "modified"),
                    additions=item.get("additions", 0),
                    deletions=item.get("deletions", 0),
                    patch=item.get("patch"),
                    blob_sha=item.get("sha"),
                )
            )

        return changed_files
    def installation_token(self, installation_id: int) -> str:
        cached = self._installation_token_cache.get(installation_id)

        if cached and cached[1] > time.time() + 60:
            return cached[0]

        response = self._request(
            "POST",
            f"/app/installations/{installation_id}/access_tokens",
            installation=None,
            jwt_auth=True,
        )

        token = response["token"]
        expires_at = response.get("expires_at")
        ttl = 480

        if expires_at:
            try:
                expiry = datetime.fromisoformat(
                    expires_at.replace("Z", "+00:00")
                ).timestamp()
                ttl = max(60, int(expiry - time.time()))
            except ValueError:
                pass

        self._installation_token_cache[installation_id] = (
            token,
            time.time() + ttl,
        )
        return token

    # --- HTTP --------------------------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        *,
        installation: int | None = None,
        jwt_auth: bool = False,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> Any:
        headers: dict[str, str] = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
        }

        if jwt_auth:
            headers["Authorization"] = f"Bearer {self._app_jwt()}"
        elif installation is not None:
            headers["Authorization"] = (
                f"Bearer {self.installation_token(installation)}"
            )

        url = path if path.startswith("http") else f"{self.api_url}{path}"

        try:
            response = httpx.request(
                method,
                url,
                headers=headers,
                params=params,
                json=json_body,
                timeout=self.timeout,
                follow_redirects=True,
            )
        except httpx.TimeoutException as exc:
            raise GitHubTimeoutError(
                f"GitHub API request timed out: {path}"
            ) from exc
        except httpx.HTTPError as exc:
            raise GitHubError(f"GitHub API request failed: {exc}") from exc

        if response.status_code in (401, 403):
            retry_after = response.headers.get("retry-after")

            if (
                response.status_code == 403
                and response.headers.get("x-ratelimit-remaining") == "0"
            ):
                raise GitHubRateLimitedError(
                    "GitHub API rate limit exceeded.",
                    retry_after=int(retry_after) if retry_after else None,
                )

            raise GitHubPermissionError(
                f"GitHub access denied for {path} "
                "(check the App installation, permissions, and token expiry)."
            )

        if response.status_code == 404:
            raise GitHubNotFoundError(
                f"GitHub resource not found: {path}"
            )

        if response.status_code == 422:
            raise GitHubError(
                f"GitHub rejected the request: {response.text[:300]}"
            )

        if response.status_code >= 400:
            raise GitHubError(
                f"GitHub API error HTTP {response.status_code}: "
                f"{response.text[:300]}"
            )

        return response.json()

    def _paginate(
        self,
        path: str,
        *,
        installation: int | None,
    ) -> Iterator[dict[str, Any]]:
        page = 1

        while True:
            payload = self._request(
                "GET",
                path,
                installation=installation,
                params={
                    "per_page": self.page_size,
                    "page": page,
                },
            )

            items = (
                payload
                if isinstance(payload, list)
                else payload.get("repositories", [])
            )

            yield from items

            if len(items) < self.page_size:
                return

            page += 1

    # --- GitHubAdapter methods ---------------------------------------------

    def list_repositories(
        self, *, page_size: int = 50
    ) -> Iterator[GitHubRepositoryData]:
        installations = self._request(
            "GET",
            "/app/installations",
            jwt_auth=True,
        )

        for installation in installations:
            installation_id = installation["id"]

            for repo in self._paginate(
                "/installation/repositories",
                installation=installation_id,
            ):
                yield self._to_repo_data(repo, installation_id)

    def get_repository(self, full_name: str) -> GitHubRepositoryData:
        # Resolve repository access through the app's installations.
        for repo in self.list_repositories():
            if repo.full_name.lower() == full_name.lower():
                return repo

        raise GitHubNotFoundError(
            f"Repository '{full_name}' is not accessible to this installation."
        )

    def check_access(self, full_name: str) -> bool:
        try:
            self.get_repository(full_name)
        except NotFoundError:
            return False

        return True

    def list_pull_requests(
        self, full_name: str, *, page_size: int = 50
    ) -> Iterator[GitHubPullRequestData]:
        repo = self.get_repository(full_name)

        for pr in self._paginate(
            f"/repos/{full_name}/pulls",
            installation=repo.installation_id,
        ):
            yield self._to_pr_data(pr, repo)

    def get_pull_request(
        self, full_name: str, number: int
    ) -> GitHubPullRequestData:
        repo = self.get_repository(full_name)

        pr = self._request(
            "GET",
            f"/repos/{full_name}/pulls/{number}",
            installation=repo.installation_id,
        )

        return self._to_pr_data(pr, repo)

    def list_pull_request_files(
        self, full_name: str, number: int
    ) -> Iterator[GitHubChangedFileData]:
        repo = self.get_repository(full_name)

        for item in self._paginate(
            f"/repos/{full_name}/pulls/{number}/files",
            installation=repo.installation_id,
        ):
            yield GitHubChangedFileData(
                path=item["filename"],
                change_type=item.get("status", "modified"),
                additions=item.get("additions", 0),
                deletions=item.get("deletions", 0),
                patch=item.get("patch"),
                blob_sha=item.get("sha"),
            )

    def get_file_content(
        self,
        full_name: str,
        path: str,
        ref: str,
    ) -> GitHubFileContentData:
        repo = self.get_repository(full_name)

        payload = self._request(
            "GET",
            f"/repos/{full_name}/contents/{path}",
            installation=repo.installation_id,
            params={"ref": ref},
        )

        if payload.get("encoding") != "base64":
            raise GitHubError(
                f"Unsupported content encoding for {path}: "
                f"{payload.get('encoding')}"
            )

        content = base64.b64decode(
            payload.get("content", "")
        ).decode("utf-8", errors="replace")

        return GitHubFileContentData(
            path=path,
            content=content,
            encoding="utf-8",
            size_bytes=payload.get("size", len(content)),
            truncated=bool(payload.get("truncated", False)),
            blob_sha=payload.get("sha"),
        )

    def download_revision_archive(
        self,
        full_name: str,
        commit_sha: str,
    ) -> bytes:
        """Download a bounded ZIP archive for an exact GitHub commit.

        This implementation is limited to GitHub.com. It does not extract the
        archive; extraction must be validated separately.
        """
        if not re.fullmatch(r"[0-9a-fA-F]{40}", commit_sha):
            raise GitHubError(
                "A full 40-character commit SHA is required."
            )

        repository = self.get_repository(full_name)

        if repository.installation_id is None:
            raise GitHubError(
                "Repository has no GitHub App installation ID."
            )

        # Use the canonical repository name returned by GitHub.
        parts = repository.full_name.split("/")

        if len(parts) != 2 or any(
            not re.fullmatch(r"[A-Za-z0-9_.-]+", part)
            or part in {".", ".."}
            for part in parts
        ):
            raise GitHubError("Invalid repository name.")

        if self.api_url != "https://api.github.com":
            raise GitHubError(
                "Revision archive downloads currently support GitHub.com only."
            )

        owner, name = parts
        url = (
            f"{self.api_url}/repos/{owner}/{name}/zipball/"
            f"{commit_sha.lower()}"
        )

        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "Authorization": (
                f"Bearer {self.installation_token(repository.installation_id)}"
            ),
        }

        try:
            # Do not automatically forward credentials across redirects.
            with httpx.Client(
                timeout=self.timeout,
                follow_redirects=False,
            ) as client:
                response = client.get(url, headers=headers)

                if response.status_code in (401, 403):
                    raise GitHubPermissionError(
                        "GitHub denied access to the repository archive."
                    )

                if response.status_code == 404:
                    raise GitHubNotFoundError(
                        "The repository or requested revision was not found."
                    )

                if response.status_code not in (301, 302, 303, 307, 308):
                    raise GitHubError(
                        "GitHub did not return the expected archive redirect "
                        f"(HTTP {response.status_code})."
                    )

                location = response.headers.get("location")

                if not location:
                    raise GitHubError(
                        "GitHub returned an empty archive redirect."
                    )

                destination = urlsplit(location)

                if (
                    destination.scheme != "https"
                    or destination.hostname != "codeload.github.com"
                    or destination.username is not None
                    or destination.password is not None
                    or destination.port not in (None, 443)
                ):
                    raise GitHubError(
                        "GitHub returned an untrusted archive download location."
                    )

                # Do not send the App token to the redirect destination.
                with client.stream("GET", location) as archive_response:
                    if archive_response.status_code != 200:
                        raise GitHubError(
                            "Archive download failed "
                            f"(HTTP {archive_response.status_code})."
                        )

                    chunks: list[bytes] = []
                    total_bytes = 0

                    for chunk in archive_response.iter_bytes():
                        total_bytes += len(chunk)

                        if total_bytes > MAX_ARCHIVE_BYTES:
                            raise GitHubError(
                                "Repository archive exceeds the 50 MiB limit."
                            )

                        chunks.append(chunk)

                    return b"".join(chunks)

        except httpx.TimeoutException as exc:
            raise GitHubTimeoutError(
                "GitHub repository archive download timed out."
            ) from exc
        except httpx.HTTPError as exc:
            raise GitHubError(
                "GitHub repository archive download failed."
            ) from exc

    # --- mapping helpers ---------------------------------------------------

    def _to_repo_data(
        self,
        repo: dict,
        installation_id: int | None,
    ) -> GitHubRepositoryData:
        owner = (repo.get("owner") or {}).get("login", "")

        return GitHubRepositoryData(
            id=f"gh-{repo['id']}",
            github_repo_id=repo["id"],
            owner=owner,
            name=repo["name"],
            full_name=repo["full_name"],
            description=repo.get("description"),
            visibility="private" if repo.get("private") else "public",
            default_branch=repo.get("default_branch", "main"),
            url=repo.get(
                "html_url",
                f"https://github.com/{repo['full_name']}",
            ),
            installation_id=installation_id,
            is_mock=False,
        )

    def _to_pr_data(
        self,
        pr: dict,
        repo: GitHubRepositoryData,
    ) -> GitHubPullRequestData:
        return GitHubPullRequestData(
            id=f"gh-pr-{pr['id']}",
            number=pr["number"],
            title=pr.get("title", ""),
            description=pr.get("body"),
            base_branch=(pr.get("base") or {}).get("ref", ""),
            head_branch=(pr.get("head") or {}).get("ref", ""),
            base_sha=(pr.get("base") or {}).get("sha", ""),
            head_sha=(pr.get("head") or {}).get("sha", ""),
            author=(pr.get("user") or {}).get("login", ""),
            author_avatar=(pr.get("user") or {}).get("avatar_url", ""),
            state="merged" if pr.get("merged") else pr.get("state", "open"),
            draft=bool(pr.get("draft", False)),
            url=pr.get("html_url", ""),
            created_at=self._parse_dt(pr.get("created_at")),
            updated_at=self._parse_dt(pr.get("updated_at")),
            is_mock=False,
        )

    @staticmethod
    def _parse_dt(value: str | None):
        if not value:
            return None

        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).astimezone(UTC)