# GreenVerse: AI-based Digital Carbon Credit Verification and Validation System

This document describes implemented controls and remaining gaps in the local GreenVerse MRV subsystem within GreenTrade. It is not a security certification.

## Authentication and authorization

The browser uses Supabase Auth for signup/login/session/logout. Protected FastAPI routes require a bearer token that is checked against the configured Supabase `/auth/v1/user` endpoint. Missing or invalid credentials are rejected; a provider/configuration failure does not create a guest session.

The server derives ownership from the verified user ID, not a submitted `owner_id`. Reviewer/admin roles come from trusted `app_metadata`, not signup profile fields. Project/audit/report access checks enforce owner or reviewer/admin scope. Submission is owner-only; review requires a different reviewer/admin account. Repeated review transitions conflict rather than silently overwrite the first decision.

Privileged role assignment is an administrator task in the development identity provider. The application provides no self-service elevation endpoint. Supabase may cache browser session credentials as part of its SDK; that cache is not evidence of authorization until the backend verifies the token.

## Evidence and storage

- Upload extension, declared MIME and decoded image format must agree.
- Per-file byte and pixel limits, actual decode and UUID filenames protect the ingestion path.
- Request middleware also bounds the aggregate request body, including streamed requests.
- Evidence originals receive SHA-256 hashes; missing GPS/time is preserved.
- Public result JSON omits local filesystem paths; asset resolution must stay inside the evidence directory.
- Report identifiers are UUID-validated and require authorized audit access. Generated report files are removed after delivery.
- SQLite queries use bound parameters. Database failures return structured unavailable errors.

Hashes are integrity references, not digitally signed capture attestations. A local administrator can alter database/files. No object-store immutability, cryptographic audit-log signing, per-record encryption or independently verified chain of custody is implemented. Protect and back up the database and evidence directory together; define retention/deletion policies before using sensitive field evidence.

## Configuration and secrets

The project-root `.env.example` contains blank placeholders and conservative defaults. `.env`, local environment files, database files and generated evidence are ignored by Git. Do not copy real credentials into source, reports or issue text.

| Setting group | Exposure and behavior |
| --- | --- |
| `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Browser-visible public project configuration; backend still verifies user sessions |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY` | Matching backend auth configuration |
| `SUPABASE_SERVICE_KEY` | Reserved server-only value, not required by the current MRV workflow |
| `NEXT_PUBLIC_API_BASE`, `CORS_ORIGINS` | Frontend API target and allowed origins; loopback defaults for local use |
| `FRONTEND_URL`, `BACKEND_URL` | Descriptive placeholders; current MRV routing relies on `NEXT_PUBLIC_API_BASE` and `CORS_ORIGINS` |
| `GOOGLE_MAPS_API_KEY`, `GEMINI_API_KEY` | Server secrets; never put in `NEXT_PUBLIC_*` variables |
| `ENABLE_PAID_SATELLITE` | False by default; only enable with permission for potential charges |
| `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | Server secrets; webhook verification is not implemented despite the reserved placeholder |
| `ENABLE_RAZORPAY_TEST`, `RAZORPAY_KEY_ID` | Disabled by default; adapter accepts test keys only and never settles credits |
| `BLOCKCHAIN_RPC_URL`, `CHAIN_ID`, `CARBON_CONTRACT_ADDRESS` | Server-side read-only chain target, gated by `ENABLE_BLOCKCHAIN_READS` |
| `NEXT_PUBLIC_BLOCKCHAIN_RPC_URL` | Browser-visible if used; never place a privileged/private RPC credential here |
| `THIRDWEB_SECRET_KEY` | Reserved server secret; legacy mutation routes are unavailable |
| Upload, GPS, HSV and score settings | Algorithm/runtime controls, not scientific validation of chosen thresholds |

No production secret, paid API request, deployment or irreversible blockchain transaction is required for local tests. Changing a flag is not approval to incur a charge or use production credentials.

## Payments and blockchain

Payment order amounts come from stored integer INR paise prices and requested quantity. Owner-scoped idempotency keys prevent duplicate local orders, and inventory reservations occur in a transaction. Verification uses constant-time HMAC comparison and a server fetch of the payment's captured status, matching provider order ID, amount and currency. It ends at settlement pending with `credits_issued=false`.

Only Razorpay test mode is supported. Webhooks, refunds, reconciliation and timeout reservation recovery remain unfinished. Listing provenance is a local database assertion until an issuance/ownership ingestion process is implemented; writing `confirmed_issuance` into a record does not establish real issuance.

Blockchain tracking validates configured chain and target contract, requires a receipt and the configured confirmation count, and records canonical-block observations. Any receipt can be inspected by an authenticated caller; this does not bind its sender to that user's wallet or grant credits. Reorganizations require another observation; there is no background chain indexer.

Mint/sell/retire operations and legacy mutation endpoints are unavailable. Existing Solidity source and handwritten ABI fragments are not an audited deployment. They must not be re-enabled solely because a transaction has a valid-looking hash.

## Service controls and remaining hardening

The API has an explicit local-origin CORS configuration, structured validation/errors, and a bounded single-process per-IP request counter. Legacy debug routes are disabled or not registered. Internal exception details are logged on the server and are not intended for client responses.

Before internet deployment, complete reverse-proxy/TLS setup, trusted proxy handling, distributed limits, auth abuse controls, cookie/token threat review, dependency pinning and audit, storage quotas/retention, backup recovery, observability and incident response. The current health route is liveness, not full dependency readiness. Other GreenTrade calculators, wallet diagnostics and retained legacy modules require a separate security review; the MRV changes are not a blanket attestation for the whole repository.
