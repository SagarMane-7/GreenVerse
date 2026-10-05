# GreenVerse: AI-based Digital Carbon Credit Verification and Validation System

This FastAPI service implements the local MRV evidence workflow within GreenTrade. Supabase provides authentication; MRV projects, audits and reviews use SQLite. There is no automatic migration of legacy records into the new `mrv_*` tables.

## Start locally

Install dependencies and configure the project-root `.env` as described in [the root README](../README.md). From the project root:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

The default SQLite and evidence paths are relative to this working directory. Bind to loopback for development. `/api/health` is a process liveness check; it does not prove that Supabase, disk storage or optional providers are ready.

## API surface

| Endpoint | Purpose | Access |
| --- | --- | --- |
| `POST /api/auth/signup`, `POST /api/auth/login` | Supabase auth adapters | Public, provider configured |
| `GET /api/auth/me`, `POST /api/auth/logout` | Current user/logout | Bearer session |
| `GET /api/projects`, `POST /api/projects` | List owned projects/create project | Bearer session |
| `GET /api/projects/{project_id}` | Project details | Owner, reviewer or admin |
| `POST /api/audit/analyze` | Analyze and persist multipart evidence | Project owner |
| `GET /api/audit/{audit_id}` | Persisted audit | Owner, reviewer or admin |
| `GET /api/audit/queue` | Pending review queue | Reviewer or admin |
| `POST /api/audit/{audit_id}/review` | Approve/reject with reason | Independent reviewer or admin |
| `GET /api/audit/report/{audit_id}_report.pdf` | Generate report from saved audit | Owner, reviewer or admin |
| `GET /api/audit/{audit_id}/assets/{kind}` | Saved evidence download | Owner, reviewer or admin |
| `GET /api/credits/projects` | Stored marketplace listings | Public |
| `GET /api/credits/portfolio/{user_id}` | Explicit issuance-unavailable state | Same user |
| `POST /api/credits/mint/{audit_id}` | Eligibility gate; no mint submission | Admin, with audit access |
| `POST /api/payments/orders`, `POST /api/payments/verify` | Disabled-by-default Razorpay test verification | Bearer session |
| `GET /api/blockchain/transactions/{tx_hash}` | Configured read-only receipt observation | Bearer session |

Audit multipart fields are `previous_image` (baseline), `current_image` and `project_id`. Supported upload formats are JPEG, PNG, WebP and TIFF. `kind` supports `baseline`, `current`, `heatmap`, `ela`, `satellite`, `baseline_mask`, `current_mask`, `baseline_overlay` and `current_overlay`.

Errors use `{"success":false,"error":{"code":"...","message":"..."}}`. Internal database errors and unexpected exceptions are logged server-side rather than returned as stack traces.

## Persistence and validation

`services/store.py` creates additive `mrv_projects`, `mrv_audits`, `mrv_reviews` and `mrv_listings` tables. Payment and receipt tables are created by their respective adapters. Audit JSON snapshots contain the actual processing result and private evidence paths; public responses omit filesystem paths. Review changes are serialized in a database transaction and recorded separately.

Run backend tests from the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

See [validation](../docs/VALIDATION.md), [pipeline](../docs/MRV_PIPELINE.md) and [limitations](../REMAINING_LIMITATIONS.md). This is a development service, not an accredited verifier or a supported credit settlement service.
