# Architecture (Patch 01)

```mermaid
flowchart LR
  A[Local POST JSON] --> B[Bounded byte intake and schema validation]
  B --> U[Offline URL structural features]
  B --> M[Bounded MIME inspection]
  M --> L[Deduplicated passive link extraction]
  L --> U
  U --> R[Typed feature-only response]
  M --> R
```

No URL resolution, browsing, reputation service, attachment extraction,
mailbox connection, credentials, storage or external network access is
involved. Message parsing is limited to 64 KiB UTF-8 input, 32 inspected
parts, depth 8, 64 KiB decoded text and 30 distinct valid HTTP(S) links.
The HTML parser extracts anchor href attributes without rendering or
executing markup. Plain text URLs are heuristically extracted.
Attachments and embedded messages are counted but their payloads are not
inspected. Link features omit URL values, fields omit sender domains,
subjects and body content. Reply-To domain comparison is structural, not
sender authentication or a phishing verdict. MIME parsing can be malformed
or incomplete; an empty feature result does not establish safety.

The API accepts bounded JSON bodies and emits typed feature-only responses
with no-store headers and generic validation failures. It is unauthenticated
and must remain bound to loopback. Body budgets are per request, not a
concurrency or rate limit. Future milestones will evaluate features on
authorized/synthetic datasets, add explicit authentication and review
storage, and build an analyst dashboard. No production capability is claimed.
