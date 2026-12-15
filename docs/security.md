# Access and security boundaries

Set distinct random PHISHGUARD_READER_TOKEN and PHISHGUARD_ANALYST_TOKEN
environment variables (32+ characters). Protected endpoints fail closed until
both are configured. Reader scope reads/inspects; analyst scope additionally
permits future case mutations. Health remains public. Bearer tokens are
compared in constant time and never returned or persisted. This is a local
single-analyst research prototype, not a full identity provider. Run on
loopback; an external deployment would require TLS, rate limiting, identity
management and secret rotation. Disable access logs and never put credentials
in URLs or Git. Submit synthetic or authorized data only.
