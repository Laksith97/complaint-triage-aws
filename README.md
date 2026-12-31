# Complaint Triage Assistant (Applied AI Deployment assessment)

A SageMaker classifier picks the support queue; a guarded Bedrock model drafts the handover note.

[Proposal](PROPOSAL.md) · [Decision note](DECISION_NOTE.md) · [Architecture](docs/architecture.md) · [Evidence](docs/evidence/README.md)

All test data is synthetic and all personal details in it are fabricated.

## Reused code and my contributions

| Part | Origin |
|---|---|
| Training, evaluation, serving, dataset, Dockerfile, CloudFormation, pipeline and deploy scripts | Reused from [sagemaker-ai-signal-to-action-workshop](https://github.com/rav94/sagemaker-ai-signal-to-action-workshop) (MIT, see LICENSE) |
| Output schema, JSON parsing idea, guardrail content filters | Adapted from [ai-signal-insight-action-workshop](https://github.com/rav94/ai-signal-insight-action-workshop) (MIT) |
| Two-metric release gate (`src/gate.py`) and local failure test | Mine |
| `app/` (IAM-authenticated triage API, PII masking, anonymising guardrail, output screening, fail-safe handling) | Mine |
| Tests, `scripts/call-api.sh`, `scripts/cleanup.sh`, documentation | Mine |
| Changes to reused scripts (CloudShell support, CI unit tests) | Mine |

AI coding assistance (Claude Code) was used.

## Run local tests (no AWS)

Python 3.13 (3.12 also works):

```bash
pip install -r requirements.txt boto3
python -m unittest discover -s tests -v
```

## Deploy (AWS CloudShell, us-east-1)

```bash
git clone https://github.com/Laksith97/complaint-triage-aws.git && cd complaint-triage-aws
export AWS_REGION=us-east-1
export WORKSHOP_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
```

**1. Check quotas** (each must be at least 1, otherwise request an increase in Service Quotas):

```bash
aws service-quotas list-service-quotas --service-code sagemaker --output table --query "Quotas[?QuotaName=='ml.t3.large for training job usage' || QuotaName=='ml.t3.medium for processing job usage' || QuotaName=='ml.t2.medium for endpoint usage' || QuotaName=='ml.m5.large for training job usage' || QuotaName=='ml.m5.large for processing job usage' || QuotaName=='ml.m5.large for endpoint usage'].[QuotaName,Value]"
```

To use other types: `export WORKSHOP_TRAINING_INSTANCE_TYPE=ml.m5.large WORKSHOP_EVALUATION_INSTANCE_TYPE=ml.m5.large WORKSHOP_INSTANCE_TYPE=ml.m5.large`

**2. Build the model** (images, pipeline, registry, Studio; then starts the pipeline):

```bash
bash scripts/deploy.sh release-v1
```

**3. GitHub deployment access.** Get the subject with `gh api repos/Laksith97/complaint-triage-aws --jq '"repo:\(.owner.login)@\(.owner.id)/\(.name)@\(.id):ref:refs/heads/main"'`, then:

```bash
bash scripts/setup-github-iam.sh '<subject>'
```

Add the outputs as GitHub **Actions variables**: `AWS_DEPLOY_ROLE_ARN` (GitHubDeployRoleArn), `AWS_MODEL_EXECUTION_ROLE_ARN` (ModelExecutionRoleArn), `AWS_REGION`, `WORKSHOP_ACCOUNT_ID`.

**4. Approve** (after the pipeline succeeds):

```bash
group=sagemaker-ai-signal-insight-action-workshop-registry
arn=$(aws sagemaker list-model-packages --model-package-group-name $group --sort-by CreationTime --sort-order Descending --query 'ModelPackageSummaryList[0].ModelPackageArn' --output text); echo $arn
aws sagemaker update-model-package --model-package-arn $arn --model-approval-status Approved
```

**5. Deploy:** GitHub → Actions → *Deploy approved SageMaker release* → Run workflow → paste the ARN, leave `rollback_demo` unchecked.

**6. Authenticated inference:**

```bash
aws sagemaker-runtime invoke-endpoint --endpoint-name sagemaker-ai-signal-insight-action-workshop --content-type application/json --body fileb://events/complaint.json out.json && cat out.json
```

An unsigned request to the triage API must be rejected with `Forbidden` (run after step 7):

```bash
curl -i -X POST "$(aws cloudformation describe-stacks --stack-name complaint-triage-app --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue | [0]" --output text)" -d '{"message":"test"}'
```

**7. Deploy the triage app:**

```bash
sam deploy --template-file app/template.yaml --stack-name complaint-triage-app --resolve-s3 --capabilities CAPABILITY_IAM
bash scripts/call-api.sh events/triage-normal.json
bash scripts/call-api.sh events/triage-pii.json
bash scripts/call-api.sh events/triage-attack.json
bash scripts/call-api.sh events/triage-invalid.json   # rejected with HTTP 400
```

If Claude is not available in your account, add `--parameter-overrides BedrockModelId=global.amazon.nova-2-lite-v1:0`.

**8. Dependency failure check:** redeploy with `--parameter-overrides BedrockModelId=invalid-model`, call `triage-normal.json` (expect `foundation_model_unavailable`), then redeploy with the real ID.

**9. Clean up:** `bash scripts/cleanup.sh`
