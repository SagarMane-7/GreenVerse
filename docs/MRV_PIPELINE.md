# GreenVerse: AI-based Digital Carbon Credit Verification and Validation System

## Evidence intake

`POST /api/audit/analyze` accepts `previous_image`, `current_image` and an owned `project_id`. Authorization runs before evidence processing. The server checks allowed extension/MIME combinations, streams each upload under the configured byte limit, validates the decoded format, fully decodes the image and checks dimensions/pixel limits in addition to Pillow decoder safeguards. JPEG, PNG, WebP and TIFF are accepted; HEIF is not accepted by the upload route despite a legacy dependency.

Stored filenames are generated UUIDs. The submitted filename never determines a filesystem path. Each original receives a SHA-256 digest. Hashes identify stored bytes; they do not prove that an image depicts a real scene or was captured at the claimed time.

## Metadata and spatial/temporal checks

Both images are inspected for EXIF. Timestamp preference is `DateTimeOriginal`, then `DateTimeDigitized`, then `DateTime`, with the corresponding offset when present. GPS DMS values support rational components and hemisphere signs. Coordinates must be within latitude/longitude ranges. Camera make/model, software and orientation are extracted when present.

Missing GPS is unavailable metadata requiring manual evidence; it is not automatic fraud. Haversine distance compares baseline/current GPS in meters against `GPS_MATCH_THRESHOLD_METERS`. Neither image's GPS is replaced with the project coordinates or a fixed location.

An optional project boundary is a closed ring of `[longitude, latitude]` pairs. A planar point-in-polygon test checks each available GPS position. Antimeridian-spanning rings require manual review. Holes, multipolygons, self-intersection validation, cadastral accuracy and geodesic geometry are not implemented.

Capture timestamps are kept distinct from server-created UTC submission/completion timestamps. A monitoring interval is calculated only when both capture timestamps parse and both timezone offsets are known. Missing timezone evidence preserves uncertainty. Equal or reversed times fail ordering. No fixed monitoring period is substituted.

EXIF can be modified. Consistent GPS and time metadata are useful screening evidence, not a trusted capture attestation.

## Image analysis

1. **Orientation:** Pillow EXIF transpose is applied before image computation.
2. **Registration:** ORB features are matched using a ratio test; RANSAC estimates a homography. Match count, inliers, ratio, overlap and quality are returned. Insufficient features, matches, inliers or overlap reject registration.
3. **Fallback:** unregistered images use a central common crop without stretching. This crop does not establish matching ground footprints; SSIM and heatmaps are explicitly marked as unregistered/low-confidence.
4. **SSIM:** structural similarity is computed from grayscale image data. Aligned comparisons exclude invalid warp support from the score. SSIM is not an authenticity, location, biomass or carbon measurement.
5. **HSV color coverage:** green, yellow and brown masks are configurable and mutually exclusive. Green takes precedence, then yellow, then brown. Actual pixel counts supply percentages. Mask and overlay images are written to evidence storage. Engine/version/config provenance is included.
6. **Vegetation change:** current green percentage minus baseline green percentage is a **percentage-point difference**. The legacy JSON key `vegetation_change_percent` retains that name. The two masks currently cover each whole input image, not a scientifically normalized common ground area. Framing and illumination can change the result.
7. **Heatmap:** grayscale differences are normalized and colorized. A successful geometric registration gives the existing `confidence=high` label; this label refers only to the registration branch and is not a calibrated probability or evidence of biological growth. Failure gives `confidence=low`.
8. **ELA:** the current submitted image is recompressed to JPEG and the pixel error is amplified. ELA is a visual screening artifact only. It provides no authentic/tampered probability and can reflect ordinary compression history.

HSV is a deterministic color heuristic named `HSVVegetationAnalyzer` in result provenance. There is no trained `MLVegetationAnalyzer`. Yellow/brown coverage can include soil, buildings and other objects; it is not a validated plant-health classifier.

## Satellite reference

With explicit enablement and a configured key, Google Static Maps is requested at available image GPS. Returned image bytes are decoded and hashed. Provider, requested coordinates, request/fetch times, zoom and hash are recorded; imagery acquisition date remains unavailable when the provider does not supply it.

`satellite_retrieved` means a usable image was downloaded. `satellite_match` remains null and `satellite_visual_match` remains `not_evaluated`. No raw SSIM comparison between a ground photo and overhead imagery is performed. Use the wording **latest available satellite reference**; no real-time acquisition guarantee exists.

Missing credentials, disabled paid usage, provider errors or invalid imagery leave the reference unavailable. No alternate provider or invented image is substituted.

## Pre-verification evidence score

The legacy result field `trust_score` now contains an explainable evidence rubric, version `evidence-2.0`. The supported default components are:

| Component | Default weight | Actual input |
| --- | --- | --- |
| Metadata completeness | 0.30 | Fraction of the two images with EXIF present |
| GPS consistency | 0.30 | Whether the Haversine comparison is matched |
| Timestamp consistency | 0.20 | Whether timezone-aware ordering is valid |
| Registration quality | 0.20 | Good = 1, moderate = 0.5, otherwise 0 |

`total_score = 100 * sum(weight * component_value)`. Configured weights must cover exactly these components, be finite/nonnegative and sum to one. Missing evidence yields zero contribution and warnings. The metadata component is deliberately simple EXIF presence, not a validated count of mandatory scientific metadata fields.

SSIM, ELA, vegetation color and satellite retrieval do not contribute authenticity points. Boundary and reviewer results are stored separately and currently do not change the score. The score is neither AI confidence nor accredited verification, and its weights have not been empirically calibrated.

## Carbon and review

`CarbonEstimator` always returns `carbon_status=insufficient_data`, `estimated_tco2=null` and `eligible_for_credit_issuance=false`. There is no operational prototype carbon estimator even if the compatibility environment flag is changed. Project area is stored without an invented default. RGB color change cannot establish biomass, sequestration or verified credits.

A defensible carbon method still needs an identified methodology, field inventory or validated remote-sensing inputs, baseline/additionality evidence, allometry where applicable, uncertainty, leakage, permanence and appropriate independent validation. Storing a methodology string does not satisfy those requirements.

Audits end in `NEEDS_REVIEW`. An independent reviewer can record an approval or rejection with rationale. Neither automated completion nor reviewer approval authorizes minting.

## Report provenance

An authorized report request loads the persisted audit and renders identity, timestamps, versions, original hashes, project attributes, both-image metadata, spatial/temporal checks, registration, SSIM, vegetation/stress values, score breakdown, carbon status and reviewer history. Submitted baseline/current images, vegetation masks/overlays, heatmap, ELA and available satellite reference are embedded. These images are also available through authorized asset downloads.

The generated PDF is a pre-verification evidence report. It is not a registry certificate. The current PDF font fallback replaces characters unsupported by Latin-1, so full Unicode fidelity remains unfinished.
