FROM python:3.13-slim

# Local development image for the trusted CodeSentry repository.
# The build context is the backend/ directory.
COPY requirements.lock.txt /tmp/requirements.lock.txt

RUN pip install --no-cache-dir -r /tmp/requirements.lock.txt \
    && rm /tmp/requirements.lock.txt

WORKDIR /workspace

# Avoid writing caches and bytecode into the read-only workspace.
ENV RUFF_NO_CACHE=true \
    PYTEST_ADDOPTS="-p no:cacheprovider" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/workspace/backend

USER 65534:65534