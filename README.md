# GreenVerse: AI-based Digital Carbon Credit Verification and Validation System

GreenVerse is the Digital MRV, audit and carbon pre-verification subsystem inside the wider GreenTrade platform. This repository now provides an authenticated image-evidence pipeline, local project/audit persistence, independent review and downloadable reports. It is **not production-ready** and does not issue verified carbon credits.

The current image engine uses deterministic computer vision and configurable HSV color thresholds. No trained vegetation model or scientifically validated biomass/carbon model is included. The project name describes the intended system, not a claim that an AI model formally verifies carbon credits.

## What works in the current implementation

- Supabase signup, login, session handling and logout integration. FastAPI validates bearer tokens with Supabase; project ownership and reviewer roles are enforced server-side.
- Owned project creation and real multipart baseline/current image submission at `/audit`.
- Server-side image decoding, MIME/extension checks, limits, UUID filenames and SHA-256 hashes.
- Metadata from both images, GPS distance, optional simple boundary checks, capture-time checks, ORB/RANSAC registration, SSIM, HSV color coverage, change heatmaps and ELA.
- SQLite audit snapshots with UTC processing timestamps, versions, warnings and review decisions. `/review` is restricted to reviewer/admin accounts, and self-review is rejected.
- Authenticated PDF generation from a persisted audit snapshot, plus evidence downloads.
- Marketplace records read from local storage without demo seeding. An empty database displays an empty marketplace.
- Disabled-by-default Razorpay test order/signature/capture verification and read-only blockchain receipt tracking interfaces.

Missing evidence remains missing. An unavailable database returns an error. Missing satellite configuration returns an unavailable reference. Carbon estimation currently always returns `insufficient_data` with `eligible_for_credit_issuance=false`. Minting, sales settlement and retirement are unavailable.

## Local setup

Run commands from the directory containing this file and `package.json` (the inner `GreenTrade-main` directory). The active frontend is `src/app`; `frontend/` contains legacy source and is not a separate supported app.

Use a recent Node.js version compatible with the checked-in Next.js dependencies and Python 3.10 or newer. The commands below are for Windows PowerShell.

```powershell
npm ci
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m pip install pytest
Copy-Item .env.example .env
```

Do not overwrite an existing `.env`. Set the matching browser/server Supabase URL and public anon key in `.env`. Use a development Supabase project. No service-role key is needed for the current MRV workflow. A blank configuration deliberately disables authentication; there is no guest token or login bypass.

Start the API in one terminal:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Start the frontend from the project root in another terminal:

```powershell
npm run dev -- --hostname 127.0.0.1 --port 3000
```

Open `http://127.0.0.1:3000/audit`. API health is `http://127.0.0.1:8000/api/health`; the API schema is at `/docs`. Restart the frontend/backend after changing configuration.

With the backend working directory above, defaults store the database at `backend/data/greenverse.sqlite3` and evidence at `backend/temp_audit_files`. These files must be retained together; the directory name does not imply automatic evidence expiration. Use explicit absolute storage paths if launching from another directory.

## Using the evidence workflow

1. Sign up, confirm the email if required by Supabase, and log in.
2. Create a project with actual known attributes. Leave unavailable area, coordinates and methodology empty. A supplied methodology name is not a validated methodology implementation.
3. Choose the project, upload baseline and current evidence images, and submit. The browser waits for the real API response.
4. Save the returned audit ID. Load it later to retrieve the persisted result or download its report.
5. An independent user with trusted Supabase `app_metadata.role` of `reviewer` or `admin` can record a reasoned approval or rejection at `/review`. User-editable profile metadata cannot grant this role.

Review approval is an evidence decision. It does not certify carbon, establish ownership of issued credits or authorize a blockchain transaction.

## Validation and current limits

The development validation record is in [docs/VALIDATION.md](docs/VALIDATION.md). Backend tests use generated fixtures and mocked external providers only inside tests. They are not proof of real field-photo accuracy, a live Supabase session, a provider transaction or a deployed contract.

```powershell
npm run lint
npm run typecheck
npm run build
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

External-provider checks and a complete authenticated browser journey require development credentials and real evidence. Production payments, credit issuance, settlement and retirement remain blocked until the methodology, governance, ownership ledger and deployed contract integrations exist and are independently validated.

## Technical documents

- [Architecture](docs/ARCHITECTURE.md)
- [MRV pipeline and scientific meaning](docs/MRV_PIPELINE.md)
- [Validation record](docs/VALIDATION.md)
- [Security and configuration](docs/SECURITY.md)
- [Implementation report](FINAL_IMPLEMENTATION_REPORT.md)
- [Remaining limitations](REMAINING_LIMITATIONS.md)

Legacy Solidity contracts and wider-platform calculators remain in the repository. Their presence does not establish a deployment, correct carbon accounting, registry recognition or production readiness. No production deployment, live payment or irreversible blockchain operation was performed as part of this implementation.
