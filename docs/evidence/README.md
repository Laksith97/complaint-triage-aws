# Supporting evidence

| Assessment criterion | Evidence |
|---|---|
| Automated cloud ML pipeline | [Pipeline run](01-pipeline-succeeded.png) |
| Evaluation gate and failure test | [Gate condition](02-gate-condition.png), [gate test in CI](02-gate-test.png), [local test output](local-tests.txt) |
| Model registry, versioning and approval | [Approved model version](03-model-registry-approved.png) |
| Separate CI/CD deployment workflow | [Deployment run](04-github-deploy-run.png), [CI run](05-ci-run.png) |
| Authenticated inference | [Signed invocation](06-invoke-endpoint.png), [unsigned request rejected](07-unsigned-request-forbidden.png) |
| Rollback strategy and verification | [Decision note](../../DECISION_NOTE.md) (procedure; no live rollback performed) |
| Foundation model integration and output validation | [Successful call](08-triage-normal.png), [local test output](local-tests.txt) |
| Sensitive data protection | [PII masked](09-triage-pii.png) |
| Output safety and guardrails | [Blocked request](10-triage-attack.png) |
| Dependency failure handling | [Model unavailable](11-fm-unavailable.png) |
| Resource cleanup | [Cleanup](12-cleanup.png) |
