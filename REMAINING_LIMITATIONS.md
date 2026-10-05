# GreenVerse: AI-based Digital Carbon Credit Verification and Validation System

**Production-ready: no.** The current implementation supports truthful local pre-verification evidence processing within GreenTrade. It does not complete verified carbon issuance, trading or retirement.

## Credentials and end-to-end validation

Development Supabase setup is pending. Auth integration and authorization are implemented and exercised with isolated provider fixtures, but a real signup/login/session/logout plus independently authenticated reviewer browser journey is not yet recorded as passed. No production secrets were used. Actual user field photographs and a development owner/reviewer account pair are needed for an honest live workflow validation.

Optional Google Static Maps, Razorpay test and blockchain RPC adapters have not been exercised against live configured providers during the recorded checks. They correctly remain unavailable when disabled or unconfigured. Paid usage and irreversible transactions require separate authorization.

## Scientific limitations

- No trained or validated ML vegetation model is included. HSV is a color heuristic; yellow/brown can be soil or non-vegetation, and lighting/camera changes can alter counts.
- Vegetation percentages are computed independently over each full image. They are not calibrated ground-area measurements or matched-region biomass observations.
- ORB/RANSAC is suitable only where scene features support a defensible planar registration. Center-crop fallback does not establish physical correspondence. Homography quality labels are not calibrated probabilities.
- SSIM measures structure, ELA visualizes recompression differences, and neither proves authenticity, location or carbon.
- EXIF GPS/time can be forged or stripped. There is no trusted capture attestation, calibrated GPS accuracy handling, signed device record or independent capture-time validation.
- Boundaries support one closed planar ring. Geodesic polygons, holes, multipolygons, antimeridian evaluation and self-intersection validation remain unfinished.
- The evidence score uses four configurable screening components; it is not empirically calibrated. Its metadata component only checks EXIF presence. Boundary, vegetation, satellite and reviewer outcomes do not change the numeric score.
- The only satellite adapter is Google Static Maps. No secondary provider or cross-view visual matcher exists. Acquisition date/resolution may be unknown; zoom is not physical ground resolution.
- There is no scientifically validated carbon methodology implementation. `CarbonEstimator` always returns insufficient data and cannot authorize credits. The prototype flag does not enable a carbon heuristic.

## Persistence, review and reports

SQLite and local evidence files are durable local storage, but not an atomic distributed store. The schema is additive and separate from legacy data; no legacy-data migration has been performed. A production migration/versioning strategy, backups/restores, quotas, retention, orphan cleanup, immutable evidence storage and operational recovery remain necessary.

The workflow supports submission, automatic analysis and one independent review decision. It does not include appeals, evidence amendments, reviewer assignment, multi-reviewer consensus, a signed review trail or registry approval. Approval must not be presented as accredited verification.

The report and authorized asset downloads include submitted images, vegetation masks/overlays, heatmap, ELA and available satellite reference. Long-page layout and multilingual rendering require visual QA; current Latin-1 font fallback can replace unsupported characters. PDF signature/size tests do not establish publication-quality layout.

## Marketplace and payments

The marketplace reads `mrv_listings`; a fresh database is empty. There is no production listing administration/import pipeline backed by verified issuance and no ownership/inventory ledger for settled credits. Portfolio displays issuance unavailable rather than fabricated holdings. Trading, sale and retirement are unavailable.

Razorpay supports test-only server order creation and payment verification. Live charging is blocked. There are no webhook handlers, reconciliation workers, refund flow or recovery/expiry of reservations left after ambiguous provider timeouts. Successful payment verification remains settlement pending and issues no credits. No FX conversion or market-price provider is implemented; absent authoritative prices remain unavailable.

## Blockchain and contracts

The API can observe a configured transaction through RPC, requiring chain/target/receipt/confirmations and saving a UTC block observation. It does not submit transactions, decode issuance into an ownership ledger, bind wallets to authenticated users, implement finality monitoring or authorize carbon creation.

Multiple historical Solidity contracts/ABIs remain in the repository. A single chosen contract, verified deployment, generated matching ABI, issuer governance, audited authorization, methodology linkage and event/indexing process are still required. The current wrappers block unsafe mutations rather than claiming that contract compatibility is fully repaired. No mint or retirement was executed, and no production deployment was performed.

## Broader platform and operations

Legacy marketplace, mock feeds, simulated rewards/mints and local browser trade state have been disabled or replaced on the active paths. Wider GreenTrade calculators, retained wallet diagnostics, old frontend source and other legacy integrations have not all been certified for production accuracy or security. Their presence and a passing frontend build do not certify their claims.

Remaining operations work includes environment validation, reproducible Python dependency locking, dependency/security audit, TLS/proxy configuration, distributed rate limits, load testing, browser E2E automation, stronger persistence observability and real provider contract tests. Health currently reports process liveness only.

The validation record, including explicit untested cases, is [docs/VALIDATION.md](docs/VALIDATION.md). No generated fixture, mocked provider response or empty-state browser check is evidence of a real carbon credit, payment or blockchain settlement.
