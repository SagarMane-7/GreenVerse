# GreenVerse: AI-based Digital Carbon Credit Verification and Validation System

The active Next.js frontend for this project is **`../src/app`**, with shared components in `../src/components` and API helpers in `../src/lib`. Run npm commands from the repository root containing `package.json`.

This `frontend/` directory is retained legacy source. It is not the supported runtime entry point and should not be treated as a separate verified application.

Active routes include `/login`, `/signup`, `/audit`, `/review`, `/marketplace` and `/portfolio`. Authentication uses Supabase. The MRV API helper sends its session bearer token to FastAPI; it does not create a local authentication token. Audit uploads use real multipart requests and reports are downloaded with authorization.

See [the root setup guide](../README.md), [architecture](../docs/ARCHITECTURE.md) and [validation record](../docs/VALIDATION.md). Marketplace, payment and blockchain unavailable states are intentional whenever authoritative data or a supported integration is absent.
