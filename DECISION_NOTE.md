# Technical Decision Note

**Architecture.** SageMaker Pipelines (train, evaluate, gate, register), Model Registry (version and approval), GitHub Actions with OIDC (deploy the approved package, no stored AWS keys), a SageMaker real-time endpoint, and one Lambda behind an IAM-authenticated Function URL that calls the endpoint and Bedrock. Build and deployment are separate so that a person approves between them. The app is synchronous and stateless: simple to run, and no complaint text is stored.

**Model and registration criteria.** TF-IDF + logistic regression: small, fast, cheap on CPU. A candidate is registered only if, on the held-out 25% split (16 rows), **billing recall >= 0.50** (a missed billing complaint delays a money problem) and **accuracy >= 0.70** (chance is 0.25; also blocks a model that predicts billing for everything). Current model: recall 0.50, accuracy 0.81. These are prototype thresholds: the test set is too small for production, where I would need far more data and per-class limits.

**Release criteria.** The pipeline registers the package as `PendingManualApproval`. A reviewer checks the metrics and approves. The deploy workflow refuses any package that is not `Approved`, pins the image digest and model artifact, and verifies `modelVersion` after deployment.

**Foundation model safety.**

- _Sensitive data:_ regex masking (email, phone, card, national ID), then Bedrock Guardrails anonymises names, addresses and passwords, before either model sees the text. Logs contain only IDs, reason codes and error types.
- _Unsafe content:_ guardrail filters (hate, insults, sexual, violence, misconduct, prompt attack) on input and output; the prompt treats the complaint as untrusted data.
- _Output validation:_ exact JSON fields, allowed values, word limits, no PII, links or markup. Invalid output is discarded, never repaired or guessed.
- _Human control:_ the output only recommends; the application performs no action.

**Failure handling.** 3 s connect and 10 s read timeouts, two attempts. All failures end in `MANUAL_REVIEW` with a reason code. Guardrail failure: nothing is sent to any model (fail closed). Classifier failure or score below 0.30 (scores are typically 0.3-0.4 with four classes): review queue. Foundation model failure or bad output: the classification is kept for information, no summary is returned.

**Rollback and verification.** Trigger: wrong routing, error or latency increase after a release. (1) Find the previous `Approved` package ARN in Model Registry. (2) Run _Deploy approved SageMaker release_ with that ARN. (3) Verify: workflow succeeds, endpoint is `InService`, and a test call returns the previous `modelVersion`; then re-run the sample requests and watch CloudWatch errors and `ModelLatency`. (4) Set the bad version to `Rejected` so it cannot be redeployed. The workflow also offers an optional blue/green drill with automatic alarm rollback (not run for this submission).

**Limitations.** Regex and guardrail PII detection can miss unusual formats; English only; no rate limiting or monitoring dashboard.
