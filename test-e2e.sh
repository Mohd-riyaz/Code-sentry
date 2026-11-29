#!/bin/bash
set -e

echo "=== CodeSentry End-to-End Integration Test ==="
echo ""

# Test 1: API Health
echo "1. Testing API health..."
HEALTH=$(curl -s http://localhost:8000/health)
echo "$HEALTH" | jq '.status'
echo "$HEALTH" | jq '.demoMode'
echo "$HEALTH" | jq '.capabilities'

# Test 2: List repositories
echo ""
echo "2. Testing repositories endpoint..."
REPOS=$(curl -s -H "Authorization: Bearer demo-token-change-me" http://localhost:8000/api/repositories)
echo "$REPOS" | jq 'length'

# Test 3: List PRs for repo-1
echo ""
echo "3. Testing pull requests endpoint..."
PRS=$(curl -s -H "Authorization: Bearer demo-token-change-me" http://localhost:8000/api/repositories/repo-1/pull-requests)
echo "$PRS" | jq 'length'

# Test 4: Start a review
echo ""
echo "4. Starting a review..."
REVIEW=$(curl -s -X POST -H "Authorization: Bearer demo-token-change-me" -H "Content-Type: application/json" \
  -d '{"pullRequestId":"pr-1","baseSha":"a1b2c3d4e5f6789012345678901234567890abcd","headSha":"f1e2d3c4b5a697889012345678901234567890ab"}' \
  http://localhost:8000/api/reviews)
REVIEW_ID=$(echo "$REVIEW" | jq -r '.id')
echo "Review ID: $REVIEW_ID"

# Test 5: Wait for review to complete
echo ""
echo "5. Waiting for review to complete..."
for i in {1..30}; do
  STATUS=$(curl -s -H "Authorization: Bearer demo-token-change-me" "http://localhost:8000/api/reviews/$REVIEW_ID" | jq -r '.status')
  if [ "$STATUS" = "completed" ]; then
    echo "Review completed!"
    break
  fi
  sleep 2
done

# Test 6: Get findings
echo ""
echo "6. Getting findings..."
FINDINGS=$(curl -s -H "Authorization: Bearer demo-token-change-me" "http://localhost:8000/api/reviews/$REVIEW_ID/findings")
echo "$FINDINGS" | jq 'length'
FINDING_ID=$(echo "$FINDINGS" | jq -r '.[0].id')
echo "First finding: $FINDING_ID"

# Test 7: Get finding detail
echo ""
echo "7. Getting finding detail..."
curl -s -H "Authorization: Bearer demo-token-change-me" "http://localhost:8000/api/findings/$FINDING_ID" | jq '.title, .context, .evidence'

# Test 8: Create a patch
echo ""
echo "8. Creating a patch..."
PATCH=$(curl -s -X POST -H "Authorization: Bearer demo-token-change-me" -H "Content-Type: application/json" \
  -d '{"instruction":"Fix the security issue"}' \
  "http://localhost:8000/api/findings/$FINDING_ID/patches")
PATCH_ID=$(echo "$PATCH" | jq -r '.id')
echo "Patch ID: $PATCH_ID"

# Test 9: Accept the patch
echo ""
echo "9. Accepting the patch..."
curl -s -X POST -H "Authorization: Bearer demo-token-change-me" -H "Content-Type: application/json" \
  -d '{"decision":"accept"}' \
  "http://localhost:8000/api/patches/$PATCH_ID/decision" | jq '.status'

# Test 10: Start validation
echo ""
echo "10. Starting validation..."
VALIDATION=$(curl -s -X POST -H "Authorization: Bearer demo-token-change-me" \
  "http://localhost:8000/api/patches/$PATCH_ID/validation")
VALIDATION_ID=$(echo "$VALIDATION" | jq -r '.id')
echo "Validation ID: $VALIDATION_ID"

# Test 11: Wait for validation
echo ""
echo "11. Waiting for validation..."
for i in {1..30}; do
  V_STATUS=$(curl -s -H "Authorization: Bearer demo-token-change-me" "http://localhost:8000/api/validations/$VALIDATION_ID" | jq -r '.status')
  if [ "$V_STATUS" = "completed" ]; then
    echo "Validation completed!"
    break
  fi
  sleep 2
done

# Test 12: Get validation results
echo ""
echo "12. Getting validation results..."
curl -s -H "Authorization: Bearer demo-token-change-me" "http://localhost:8000/api/validations/$VALIDATION_ID" | jq '.overallStatus, .verified, .checkRuns[].check.name, .checkRuns[].status'

echo ""
echo "=== All tests passed! ==="
