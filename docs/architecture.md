# Architecture

```mermaid
flowchart LR
  subgraph Build["Model build"]
    D[Synthetic CSV in S3] --> T[Train] --> E[Evaluate] --> G{Recall >= 0.50 and accuracy >= 0.70?}
    G -- no --> F[Pipeline fails]
    G -- yes --> R[Model Registry: pending]
  end
  R --> H[Human approval]
  H --> CD[GitHub Actions deploy via OIDC]
  CD --> EP[SageMaker endpoint]

  subgraph Run["Inference"]
    U[Support agent] -- SigV4 --> L[Lambda Function URL, AWS_IAM]
    L --> M[1. Mask PII and Guardrail input check]
    M --> EP
    EP --> B[2. Bedrock model]
    B --> V[3. Guardrail output check and schema validation]
    V -- all pass --> Q[ROUTED to queue]
    V -- any failure --> MR[MANUAL_REVIEW]
  end
```

The arrows inside *Inference* show the order of the Lambda's calls; the endpoint does not call Bedrock. A blocked or unavailable guardrail ends the request before any model call.
