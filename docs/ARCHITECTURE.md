# GreenVerse: AI-based Digital Carbon Credit Verification and Validation System

## Scope and trust boundaries

GreenVerse provides pre-verification evidence processing within the wider GreenTrade platform. The trusted local state is the FastAPI-managed SQLite database and its associated evidence directory. Supabase authenticates users. No user-facing browser state is authoritative for ownership, audits, credit issuance or payments.

```mermaid
flowchart LR
    UI[Next.js src/app] -->|Sign in and session| AUTH[Supabase Auth]
    UI -->|Bearer token and multipart images| API[FastAPI]
    API -->|Validate session| AUTH
    API -->|Owned projects and audit snapshots| DB[(Local SQLite)]
    API -->|Validated originals and derived evidence| FILES[(Evidence directory)]
    API --> CV[OpenCV / Pillow / scikit-image]
    DB --> PDF[Report generated from persisted audit]
    FILES --> PDF
    API -->|Optional and explicitly enabled| SAT[Google Static Maps reference]
    API -->|Test mode only| PAY[Razorpay verification]
    API -->|Read-only| RPC[Configured blockchain RPC]
```

## Runtime layout

| Location | Responsibility |
| --- | --- |
| `src/app/audit/page.tsx` | Owned project creation, real upload, result display, stored audit retrieval and downloads |
| `src/app/review/page.tsx` | Reviewer queue and reasoned decisions |
| `src/lib/mrv.ts`, `src/lib/supabase.ts` | Session-aware API calls and browser Supabase client |
| `src/components/StoredMarket.tsx` | Database-backed listing display and explicit unavailable portfolio state |
| `backend/main.py` | Router registration, CORS and structured errors |
| `backend/routers/auth.py` | Supabase session verification and trusted role extraction |
| `backend/routers/projects.py`, `audit.py` | Project authorization, uploads, snapshots, evidence/report access and review |
| `backend/services/audit_core.py`, `science.py` | Image processing and conservative scientific interpretation |
| `backend/services/store.py` | SQLite connections, schema and ownership lookup |
| `backend/services/reporting.py` | Persisted-audit PDF renderer |
| `backend/routers/payments.py`, `blockchain.py` | Optional payment verification and receipt observation |
| `frontend/`, legacy contracts and other GreenTrade pages | Retained wider-platform/legacy material; not certified by MRV validation |

## Data model

The additive `mrv_*` schema is separate from legacy storage. It is created with `CREATE TABLE IF NOT EXISTS`; there is no destructive reset or automatic conversion of older records.

| Table | Stored data |
| --- | --- |
| `mrv_projects` | Project UUID, authenticated owner ID and JSON project attributes |
| `mrv_audits` | Audit UUID, project foreign key and full processing/review snapshot |
| `mrv_reviews` | Reviewer ID, audit foreign key, decision, reason and UTC time |
| `mrv_listings` | Authoritative imported/stored listing records; no production seed |
| `mrv_orders` | Owner-scoped idempotency key, reserved order, provider order and verified payment state |
| `mrv_receipts` | Latest transaction observation per transaction/chain/requesting user |

Project attributes include name, location, optional coordinates, area, species, start date, methodology text and optional closed boundary ring. An owner-supplied area or methodology label is a declaration; the system does not certify it.

Evidence originals and derived images are UUID-named files. Audit snapshots store hashes, both-image metadata, processing outputs, versions, project snapshot and private asset paths. Public JSON removes local paths. Reports are rendered after authorized retrieval of the snapshot and therefore include the currently stored reviewer decision.

The database and files are not one atomic storage transaction. Backup, retention, orphan cleanup, recovery and migrations beyond initial additive table creation need an operational design before deployment. SQLite is suitable for this local development implementation, not a claim of multi-instance service readiness.

## Workflow and authorization

A project starts as `DRAFT`. An owner submits evidence, creating a persisted `SUBMITTED` audit. A successful result records the `ANALYSIS_COMPLETE` transition and ends at `NEEDS_REVIEW`. An independent reviewer/admin can transition that audit to `APPROVED` or `REJECTED` once. An analysis failure preserves a failed `NEEDS_REVIEW` record with a generic failure description; that record cannot be approved and must be resubmitted as a new audit.

Project status is updated on submission, successful analysis and review. The review decision updates the project, audit and review record in the same database transaction. Submission/analysis status updates use separate writes, so crash recovery and concurrent audits still need a stronger lifecycle design. There is no audit editing, appeal or re-review workflow. `ANALYSIS_COMPLETE` is recorded in successful audit history rather than exposed as a separately durable processing checkpoint.

Supabase `app_metadata.role` supplies reviewer/admin authority. The API ignores user-editable `user_metadata.role`. Owners can submit evidence; reviewer/admin roles can inspect evidence and reports for review. Self-review is rejected. An ordinary user cannot retrieve another user's project/audit/report.

## External integrations

- **Satellite:** one Google Static Maps adapter, disabled by default. Retrieval records provenance and a hash; visual matching is never inferred from download success. No secondary provider is implemented.
- **Payments:** the server loads listing price and inventory, reserves quantity, calculates INR paise, verifies Razorpay HMAC and independently checks captured amount/order/currency. Only test keys are accepted. The final state is `PAYMENT_VERIFIED_SETTLEMENT_PENDING`; no credits are issued. Provider timeouts can leave a reservation needing manual reconciliation.
- **Blockchain:** read-only RPC tracking checks chain, target contract, receipt status, canonical block hash and configurable confirmation count, then stores the observation. It does not establish a mint event, audited deployment, credit ownership or wallet-to-user binding.
- **Carbon:** `CarbonEstimator` currently always returns insufficient data. Review approval and a mined transaction do not change that.

The active MRV path does not use an LLM to invent missing observations. Wider-platform Gemini routes and legacy contracts require separate validation.
