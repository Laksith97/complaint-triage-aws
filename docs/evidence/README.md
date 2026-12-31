# Supporting evidence

The AWS deployment has not been run yet (account verification pending). Until a cloud screenshot is captured, use the implementation file listed beside it.

| Assessment criterion | Screenshot / output | Implementation |
|---|---|---|
| Automated cloud ML pipeline | [Pipeline run](01-pipeline-succeeded.png) | [pipeline-definition.py](../../scripts/pipeline-definition.py), [pipeline.yaml](../../pipeline.yaml), [deploy.sh](../../scripts/deploy.sh) |
| Evaluation gate and failure test | [Gate condition](02-gate-condition.png), [gate test in CI](02-gate-test.png), [local test output](local-tests.txt) | [gate.py](../../src/gate.py), [evaluate.py](../../src/evaluate.py), [test_gate.py](../../tests/test_gate.py) |
| Model registry, versioning and approval | [Approved model version](03-model-registry-approved.png) | [registry.yaml](../../registry.yaml), [pipeline-definition.py](../../scripts/pipeline-definition.py) |
| Separate CI/CD deployment workflow | [Deployment run](04-github-deploy-run.png), [CI run](05-ci-run.png) | [deploy-approved.yml](../../.github/workflows/deploy-approved.yml), [deploy-approved.sh](../../scripts/deploy-approved.sh), [ci.yml](../../.github/workflows/ci.yml) |
| Authenticated inference | [Signed invocation](06-invoke-endpoint.png), [unsigned request rejected](07-unsigned-request-forbidden.png) | [template.yaml](../../app/template.yaml), [call-api.sh](../../scripts/call-api.sh), [serve.py](../../src/serve.py) |
| Rollback strategy and verification | No live rollback performed | [Decision note](../../DECISION_NOTE.md), [deploy-approved.sh](../../scripts/deploy-approved.sh) |
| Foundation model integration and output validation | [Successful call](08-triage-normal.png), [local test output](local-tests.txt) | [app.py](../../app/src/app.py), [test_app.py](../../tests/test_app.py) |
| Sensitive data protection | [PII masked](09-triage-pii.png), [local test output](local-tests.txt) | [app.py](../../app/src/app.py), [template.yaml](../../app/template.yaml) |
| Output safety and guardrails | [Blocked request](10-triage-attack.png), [local test output](local-tests.txt) | [app.py](../../app/src/app.py), [template.yaml](../../app/template.yaml) |
| Dependency failure handling | [Model unavailable](11-fm-unavailable.png), [local test output](local-tests.txt) | [app.py](../../app/src/app.py), [test_app.py](../../tests/test_app.py) |
| Resource cleanup | [Cleanup](12-cleanup.png) | [cleanup.sh](../../scripts/cleanup.sh) |

Local tests use stand-in AWS clients; they do not show live AWS behaviour.
