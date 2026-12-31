# Architecture

```mermaid
flowchart LR
  subgraph Build["Model build and release"]
    D["Synthetic CSV in S3"] --> T["Train"] --> E["Evaluate"] --> G{"Billing recall and accuracy pass?"}
    G -- no --> F["Pipeline fails"]
    G -- yes --> R["Model Registry: pending"]
    R --> H["Human approval"]
    H --> CD["GitHub Actions deploy via OIDC"]
  end
  CD --> EP["SageMaker endpoint"]

  subgraph Run["Inference"]
    U["Support agent"] -- "SigV4 signed request" --> L["Triage Lambda (Function URL, AWS_IAM)"]
    L -- "masked text" --> EP
    L -- "input and output checks" --> GR["Bedrock Guardrail"]
    L -- "masked text" --> B["Bedrock foundation model"]
    L -- "all checks pass" --> Q["ROUTED to queue"]
    L -- "any failure" --> MR["MANUAL_REVIEW"]
  end
```

The Lambda works in this order: mask PII, guardrail input check, classify, foundation model, guardrail output check, schema validation. A blocked or unavailable guardrail ends the request before any model call.
