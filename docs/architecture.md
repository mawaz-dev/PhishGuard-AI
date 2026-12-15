# Architecture — v1.0.0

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

No URL resolution, browsing, reputation service, attachment extraction or mailbox connection is involved in inspection. Message parsing is limited to 64 KiB UTF-8 input, 32 inspected
parts, depth 8, 64 KiB decoded text and 30 distinct valid HTTP(S) links.
The HTML parser extracts anchor href attributes without rendering or
executing markup. Plain text URLs are heuristically extracted.
Attachments and embedded messages are counted but their payloads are not
inspected. Link features omit URL values, fields omit sender domains,
subjects and body content. Reply-To domain comparison is structural, not
sender authentication or a phishing verdict. MIME parsing can be malformed
or incomplete; an empty feature result does not establish safety.

The API accepts bounded JSON bodies and emits feature-only responses with
no-store headers and generic failures. Reader/analyst tokens gate protected
routes; inspection itself remains stateless. The analyst may explicitly save
computed signals to PostgreSQL or SQLite, review a case, and acknowledge
a local alert. Browser credentials remain in memory. Grouped logistic
regression is trained offline from synthetic fixtures; optional configured
numeric JSON enables separate research inference.

```mermaid
flowchart LR
  UI[Local dashboard or API] --> Auth[Scoped authentication]
  Auth --> Inspect[Bounded URL and MIME features]
  Inspect --> Rules[Explainable heuristic]
  Inspect --> Model[Optional synthetic model]
  Rules --> Save[Explicit analyst case save]
  Save --> DB[(PostgreSQL or SQLite)]
  DB --> Review[Decisions and history]
  DB --> Alert[Local alert queue]
  DB --> Report[Aggregate CSV]
```

Loopback use only; per-request body limits are not concurrency or rate limits.
No production capability or real-world model accuracy is claimed.
