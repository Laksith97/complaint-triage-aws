#!/usr/bin/env bash
# Deletes everything this project created. Run only after collecting evidence.
set -euo pipefail
export AWS_PAGER=""
: "${AWS_REGION:?Set AWS_REGION}"
stack=sagemaker-ai-signal-insight-action-workshop

read -r -p "Delete all '$stack' and 'complaint-triage-app' resources? (yes/no) " answer
[[ "$answer" == yes ]] || exit 1

remove() {
  echo "Deleting $1"
  aws cloudformation delete-stack --stack-name "$1"
  aws cloudformation wait stack-delete-complete --stack-name "$1"
}

bucket=$(aws cloudformation describe-stacks --stack-name "$stack-assets" \
  --query "Stacks[0].Outputs[?OutputKey=='ArtifactBucket'].OutputValue | [0]" --output text)
remove complaint-triage-app
remove "$stack"
remove "$stack-pipeline"
for arn in $(aws sagemaker list-model-packages --model-package-group-name "$stack-registry" \
    --query 'ModelPackageSummaryList[].ModelPackageArn' --output text); do
  aws sagemaker delete-model-package --model-package-name "$arn"
done
remove "$stack-registry"
remove "$stack-github-iam"
aws s3 rm "s3://$bucket" --recursive
remove "$stack-assets"
# Studio last: its VPC sometimes keeps security groups and needs a manual retry.
remove "$stack-studio"
echo "Done. Check CloudFormation, SageMaker endpoints and S3 (SAM's own bucket remains)."
