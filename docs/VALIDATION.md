# GreenVerse: AI-based Digital Carbon Credit Verification and Validation System

Validation record for local development on 2026-10-05. Passing these checks does not establish accredited carbon verification or production readiness.

## Executed checks

| Check | Observed result | Qualification |
| --- | --- | --- |
| Backend unit/integration suite | 34 tests passed in the final run | Generated image fixtures; external services mocked in tests |
| Frontend lint | Passed with two warnings | Legacy `UploadSection.tsx` uses `<img>`; no lint errors |
| Frontend TypeScript check | Passed | Compile-time check, not browser behavior |
| Next.js production build | Passed, exit code 0 | Compiled and prerendered 49 pages |
| Backend startup | `/api/health` returned HTTP 200 | Liveness only |
| Missing auth | `/api/projects` returned HTTP 401 | No anonymous project access |
| Browser audit page | Rendered missing-Supabase configuration state | Authenticated workflow not exercised in that check |
| Browser marketplace | Rendered authoritative database empty state | No live listing or purchase exercised |

The completed backend run emitted one Starlette/httpx deprecation warning. A development Supabase setup is pending; successful signup/login and an authenticated browser E2E journey have not yet been demonstrated in this validation record.

## Reproduction

From the project root, after installing runtime requirements and pytest:

```powershell
npm run lint
npm run typecheck
npm run build
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

Tests use isolated temporary SQLite/evidence paths. Test authentication overrides and `httpx.MockTransport` remain inside `backend/tests`. Test images include generated color fields, seeded texture and images with deliberately populated EXIF; they are not field observations and are not seeded into production storage.

## Coverage provided

| Area | Assertions exercised | Test file |
| --- | --- | --- |
| GPS | DMS/rational conversion, N/S/E/W signs, axis/hemisphere validation, invalid values, Haversine, missing GPS and location match | `backend/tests/test_mrv.py` |
| Metadata/time | Written EXIF extraction, missing EXIF, timezone-aware interval, reversed/equal times and missing timezone | `backend/tests/test_mrv.py` |
| File handling | SHA-256, valid/corrupt bytes, decoded format mismatch, size/pixel limits, hostile filename and invalid report identifier | `backend/tests/test_mrv.py` |
| Image computation | EXIF orientation, feature-registration success and fallback, SSIM, actual green-pixel count, mutually exclusive stress masks | `backend/tests/test_mrv.py` |
| Scientific interpretation | Missing evidence score, SSIM/ELA/satellite do not produce score points, carbon insufficient data/ineligible issuance | `backend/tests/test_mrv.py` |
| Persistence/report | Multipart analysis to SQLite, saved audit round trip, project status, PDF signature/size, protected ELA/mask/overlay downloads, database failure handling | `backend/tests/test_mrv.py` |
| Ownership/review | Missing auth, cross-user audit/report denial, ordinary user review denial, independent approval, repeated decision conflict, mint rejection after approval | `backend/tests/test_mrv.py` |
| Market/fallback | Empty unseeded marketplace, trade unavailable and satellite disabled/unavailable | `backend/tests/test_mrv.py` |
| Auth provider | Supabase-response role taken from trusted app metadata, invalid token and invalid auth scheme | `backend/tests/test_payments_auth.py` |
| Payments | Server-side listing price, client amount ignored, order idempotency/conflict, HMAC, captured order/amount/currency, no credit issuance | `backend/tests/test_payments_auth.py` |
| Blockchain | Missing configuration, receipt pending/confirmed/failed, canonical block mismatch, wrong chain and stored observation | `backend/tests/test_blockchain.py` |

## Not established by these checks

- Real development Supabase signup, email confirmation, session refresh, logout and independent reviewer account operation.
- A browser-driven authenticated journey from project creation through image upload, persisted result, PDF download and reviewer approval.
- Accuracy on representative real field photos, EXIF supplied by field devices, calibrated vegetation/stress metrics, spatial generalization or carbon estimation.
- Live Google Static Maps responses, provider acquisition dates, secondary satellite fallback or satellite visual matching.
- Live Razorpay test-account behavior, webhook delivery/replay handling, refunds, reservation expiry or settlement reconciliation.
- A real blockchain RPC/contract deployment, contract ABI/deployment compatibility, mint/retire events or ownership ledger updates.
- PDF visual layout on long/multilingual content. The automated assertion checks a nonempty PDF, not every rendered page.
- Security/load/soak testing, distributed rate limits, backup restoration, migration rollback, decoder fuzzing or dependency security certification.

## Acceptance status

The local automated suite demonstrates input-derived computation, persistence and guarded transitions with isolated fixtures. It does not complete the requested live chain from login to approved methodology, mint, confirmed transaction and owned portfolio. That chain is intentionally unavailable because a validated carbon method, issuance governance, deployed integration and authoritative settlement ledger have not been implemented.

No mock response in the test suite is treated as an observed production payment, satellite reference, blockchain transaction or carbon credit.
