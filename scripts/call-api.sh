#!/usr/bin/env bash
# Usage: bash scripts/call-api.sh events/triage-pii.json   (SigV4-signed with your AWS session)
set -euo pipefail
stack="${TRIAGE_STACK:-complaint-triage-app}"
region="${AWS_REGION:-us-east-1}"
url=$(aws cloudformation describe-stacks --stack-name "$stack" --region "$region" \
  --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue | [0]" --output text)
eval "$(aws configure export-credentials --format env)"
curl -sS --aws-sigv4 "aws:amz:$region:lambda" \
  --user "$AWS_ACCESS_KEY_ID:$AWS_SECRET_ACCESS_KEY" \
  -H "x-amz-security-token: ${AWS_SESSION_TOKEN:-}" \
  -H 'Content-Type: application/json' --data-binary "@$1" "$url" | python3 -m json.tool
