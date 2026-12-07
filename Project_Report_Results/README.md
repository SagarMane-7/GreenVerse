# Project Report Figures & Results Guide
**GreenVerse / GreenTrade: AI-based Digital Carbon Credit Verification and Validation System**

This directory contains the curated, high-resolution figures for inclusion in your project report, research paper, dissertation, or slide deck.

Each figure represents a verified stage of the platform: from frontend user interaction and carbon portfolio tracking to the computer vision MRV (Measurement, Reporting, and Verification) evidence pipeline and backend REST API architecture.

---

## Quick Reference Table

| Figure # | File Name | Recommended Report Section | Description & Purpose |
| :--- | :--- | :--- | :--- |
| **Figure 1** | `Fig_01_GreenTrade_Ecosystem_Landing_Page.png` | **Chapter 3 / 4: UI & System Overview** | Platform landing page introducing GreenTrade & GreenVerse Digital MRV. |
| **Figure 2** | `Fig_02_Climate_Workspace_and_Project_Dashboard.png` | **Chapter 4: Implementation & User Dashboard** | Authenticated climate workspace with active farm projects & verification states. |
| **Figure 3** | `Fig_03_Baseline_Aerial_Monitoring_Image.png` | **Chapter 5: Digital MRV Pipeline (Inputs)** | Baseline aerial monitoring photo ($T_0$) prior to afforestation/planting. |
| **Figure 4** | `Fig_04_Current_Vegetation_Monitoring_Image.png` | **Chapter 5: Digital MRV Pipeline (Inputs)** | Current monitoring photo ($T_1$) at matching geolocations showing canopy growth. |
| **Figure 5** | `Fig_05_Differential_Vegetation_Change_Heatmap.jpg` | **Chapter 5: Results & Computer Vision** | Feature-aligned differential vegetation growth heatmap (+49.16% change). |
| **Figure 6** | `Fig_06_Spectral_Vegetation_Index_Overlay.jpg` | **Chapter 5: Results & Spectral Analysis** | Multi-spectral ExG/VARI vegetation proxy overlay isolating parcel boundaries. |
| **Figure 7** | `Fig_07_Classified_Vegetation_Canopy_Mask.png` | **Chapter 5: Results & Biomass Estimation** | Binary segmented canopy coverage mask for net active vegetation quantification. |
| **Figure 8** | `Fig_08_Forensic_Error_Level_Analysis_ELA.jpg` | **Chapter 5 / 6: Anti-Fraud & Security** | Error Level Analysis (ELA) compression map verifying photo authenticity. |
| **Figure 9** | `Fig_09_Satellite_Cross_Verification_Reference.png` | **Chapter 5: Cross-Verification & Earth Obs.** | Satellite observation cross-check matching coordinates with independent data. |
| **Figure 10**| `Fig_10_FastAPI_Backend_OpenAPI_Swagger_Documentation.png`| **Chapter 4 / 6: Backend Architecture & API** | FastAPI OpenAPI / Swagger interactive schema showing microservice endpoints. |

---

## Detailed Figure Breakdown & Report Text Guide

### Figure 1: Platform Ecosystem & Landing Interface
* **File**: `Fig_01_GreenTrade_Ecosystem_Landing_Page.png`
* **Suggested Title**: *Figure 1: GreenTrade Platform and Digital MRV System Landing Portal.*
* **Report Section**: Chapter 3: System Design or Chapter 4: User Interface Implementation.
* **Explanation for Report**:
  > *"The GreenTrade landing page provides an entry point into the decentralized carbon market and digital MRV subsystem. Designed using Next.js and Tailwind CSS with a modern dark theme, the portal outlines the system’s core mission: tokenizing credible carbon offsets backed by verifiable physical evidence rather than unverified self-reporting."*

---

### Figure 2: Climate Workspace & Farm Project Dashboard
* **File**: `Fig_02_Climate_Workspace_and_Project_Dashboard.png`
* **Suggested Title**: *Figure 2: Authenticated Climate Workspace displaying registered farm projects and audit lifecycle states.*
* **Report Section**: Chapter 4: User Dashboard & Role-Based Workspaces.
* **Explanation for Report**:
  > *"The user workspace displays real-time statistics of the user's registered land parcels, including project counts, persisted audit snapshots, and items awaiting independent reviewer validation. Each parcel card (e.g., Grapes Upperhill, Sugarcane) reflects its current compliance status (`ANALYSIS COMPLETE`, `NEEDS REVIEW`), preventing unverified credits from being listed on the marketplace."*

---

### Figure 3: Baseline Aerial Monitoring Image ($T_0$)
* **File**: `Fig_03_Baseline_Aerial_Monitoring_Image.png`
* **Suggested Title**: *Figure 3: Initial baseline aerial observation ($T_0$) of the agricultural parcel before plantation activities.*
* **Report Section**: Chapter 5: Digital MRV Image Analysis — Data Acquisition.
* **Explanation for Report**:
  > *"The baseline image serves as the initial reference snapshot of the agricultural site. Captured via drone or aerial camera, it documents the pre-existing soil condition, field borders, and initial absence of canopy growth. The image metadata (EXIF GPS coordinates, timestamp, and device parameters) are cryptographically hashed using SHA-256 to ensure data provenance."*

---

### Figure 4: Current Monitoring Imagery ($T_1$)
* **File**: `Fig_04_Current_Vegetation_Monitoring_Image.png`
* **Suggested Title**: *Figure 4: Follow-up monitoring imagery ($T_1$) captured at identical georeferenced coordinates displaying dense vegetation growth.*
* **Report Section**: Chapter 5: Digital MRV Image Analysis — Monitoring Observation.
* **Explanation for Report**:
  > *"The follow-up monitoring image is captured after the growth period to record physical vegetation progress. This image is compared against the baseline image through the computer vision pipeline to calculate biomass delta and verify additionality."*

---

### Figure 5: Differential Vegetation Change Heatmap
* **File**: `Fig_05_Differential_Vegetation_Change_Heatmap.jpg`
* **Suggested Title**: *Figure 5: ORB-aligned differential vegetation heatmap highlighting localized canopy growth and biomass accumulation.*
* **Report Section**: Chapter 5: Results & Discussion — Computer Vision Image Registration.
* **Explanation for Report**:
  > *"To ensure accurate temporal comparison, the engine applies ORB (Oriented FAST and Rotated BRIEF) feature detection and RANSAC homography alignment to align the baseline and monitoring images. A differential HSV and Excess Green (ExG) color thresholding algorithm generates a thermal change heatmap, revealing a +49.16% net increase in active green canopy cover."*

---

### Figure 6: Spectral Vegetation Index Overlay
* **File**: `Fig_06_Spectral_Vegetation_Index_Overlay.jpg`
* **Suggested Title**: *Figure 6: Multi-spectral proxy overlay mapping agricultural boundary zones and vegetation density gradients.*
* **Report Section**: Chapter 5: Results & Discussion — Spectral Indices & Boundary Verification.
* **Explanation for Report**:
  > *"The spectral analysis module extracts ExG and VARI (Visible Atmospherically Resistant Index) metrics across the surveyed area. Non-vegetated structures such as farm roads, unpaved boundaries, and water reservoirs are segmented out to avoid false-positive biomass inflation."*

---

### Figure 7: Classified Binary Canopy Mask
* **File**: `Fig_07_Classified_Vegetation_Canopy_Mask.png`
* **Suggested Title**: *Figure 7: Binary canopy segmentation mask for quantitative surface area estimation.*
* **Report Section**: Chapter 5: Results & Discussion — Quantitative Canopy Segmentation.
* **Explanation for Report**:
  > *"The binary classification mask segments the active photosynthetic canopy (represented in green/yellow) against background soil and non-vegetated terrain (black). This segmentation allows precise quantification of total pixel coverage, providing the raw data required for subsequent carbon stock estimation models."*

---

### Figure 8: Forensic Error Level Analysis (ELA)
* **File**: `Fig_08_Forensic_Error_Level_Analysis_ELA.jpg`
* **Suggested Title**: *Figure 8: Error Level Analysis (ELA) forensic image screening for digital forgery detection.*
* **Report Section**: Chapter 5 / 6: Security, Fraud Prevention, and Data Integrity.
* **Explanation for Report**:
  > *"To combat fraudulent credit claims, the platform incorporates Error Level Analysis (ELA). ELA identifies discrepancies in compression error levels across the image. Spliced, digitally generated, or artificially modified vegetation areas exhibit distinct high-frequency error signatures, triggering a review flag before audit finalization."*

---

### Figure 9: Satellite Cross-Verification Reference
* **File**: `Fig_09_Satellite_Cross_Verification_Reference.png`
* **Suggested Title**: *Figure 9: Secondary satellite Earth observation reference imagery for cross-sensor verification.*
* **Report Section**: Chapter 5: Multi-Sensor Cross-Validation.
* **Explanation for Report**:
  > *"In addition to user-submitted aerial photos, the platform cross-references coordinates against independent satellite imagery. This multi-sensor approach ensures that reported farm locations correspond to genuine physical plots and detects temporal discrepancies."*

---

### Figure 10: FastAPI OpenAPI / Swagger Specifications
* **File**: `Fig_10_FastAPI_Backend_OpenAPI_Swagger_Documentation.png`
* **Suggested Title**: *Figure 10: FastAPI REST API documentation showing authenticated endpoints for MRV evidence, project management, and audit verification.*
* **Report Section**: Chapter 4: System Architecture & Chapter 6: API Integration.
* **Explanation for Report**:
  > *"The backend is implemented using FastAPI and Python 3.10+, providing auto-generated interactive OpenAPI documentation. Endpoints such as `/api/audit`, `/api/projects`, `/api/blockchain`, and `/api/payments` implement strict token validation, role-based access control (RBAC), and server-side cryptographic hashing."*
