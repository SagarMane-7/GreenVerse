"""
GreenVerse Audit Core — Real MRV Analysis Engine
No fake data. Every value computed from actual inputs.
"""

import cv2
import numpy as np
import math
import os
import hashlib
import uuid
import json
from datetime import datetime, timezone
from fpdf import FPDF
from PIL import Image, ImageChops, ImageEnhance, ExifTags, ImageOps
from PIL.ExifTags import TAGS, GPSTAGS
from skimage.metrics import structural_similarity as ssim
from dotenv import load_dotenv

try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

load_dotenv()


def _env_or_default(key: str, default: str) -> str:
    value = os.getenv(key)
    return default if value in (None, "") else value


# ──────────────────── Configuration ────────────────────
GOOGLE_API_KEY = _env_or_default("GOOGLE_MAPS_API_KEY", "")
from pathlib import Path
TEMP_DIR = _env_or_default("AUDIT_TEMP_DIR", str(Path(__file__).resolve().parents[1] / 'temp_audit_files'))
GPS_MATCH_THRESHOLD_METERS = float(_env_or_default("GPS_MATCH_THRESHOLD_METERS", "500"))
ENABLE_PROTOTYPE_CARBON_HEURISTIC = _env_or_default("ENABLE_PROTOTYPE_CARBON_HEURISTIC", "false").lower() == "true"

# HSV Vegetation Ranges (mutually exclusive)
HSV_HEALTHY_GREEN = json.loads(_env_or_default("HSV_HEALTHY_GREEN", '{"lower":[36,40,40],"upper":[85,255,255]}'))
HSV_YELLOW_STRESS = json.loads(_env_or_default("HSV_YELLOW_STRESS", '{"lower":[20,30,30],"upper":[35,255,255]}'))
HSV_BROWN_STRESS = json.loads(_env_or_default("HSV_BROWN_STRESS", '{"lower":[10,30,30],"upper":[19,255,255]}'))

ALGORITHM_VERSION = "2.0.0"
CONFIG_VERSION = "2.0.0"

CONFIG_VERSION = hashlib.sha256(json.dumps({"gps_threshold": GPS_MATCH_THRESHOLD_METERS, "green": HSV_HEALTHY_GREEN, "yellow": HSV_YELLOW_STRESS, "brown": HSV_BROWN_STRESS, "score_weights": _env_or_default("EVIDENCE_SCORE_WEIGHTS", "default-v2")}, sort_keys=True).encode()).hexdigest()[:16]

os.makedirs(TEMP_DIR, exist_ok=True)


# ──────────────────── Utility Functions ────────────────────

def sha256_file(path: str) -> str:
    """Compute SHA-256 hash of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

from functools import lru_cache

@lru_cache(maxsize=16)
def _cached_safe_read_image_cv2(path: str):
    """Load image via PIL (handles HEIC etc) then convert to OpenCV BGR."""
    pil_img = Image.open(path)
    # Respect EXIF orientation
    try:
        from PIL import ImageOps
        pil_img = ImageOps.exif_transpose(pil_img)
    except Exception:
        pass
    pil_img = pil_img.convert("RGB")
    img = np.array(pil_img)
    return cv2.cvtColor(img, cv2.COLOR_RGB2BGR)

def safe_read_image_cv2(path: str):
    return _cached_safe_read_image_cv2(path).copy()


def validate_image_file(path: str) -> dict:
    """Server-side image validation: type, size, dimensions, corruption."""
    result = {"valid": True, "errors": [], "warnings": []}

    # Check file exists and size
    if not os.path.exists(path):
        result["valid"] = False
        result["errors"].append("File does not exist")
        return result

    file_size = os.path.getsize(path)
    max_size = int(os.getenv("MAX_UPLOAD_BYTES") or "20971520")
    if file_size > max_size:
        result["valid"] = False
        result["errors"].append(f"File too large: {file_size} bytes (max {max_size})")
        return result

    if file_size == 0:
        result["valid"] = False
        result["errors"].append("File is empty")
        return result

    # Try to open image
    try:
        img = Image.open(path)
        img.verify()  # Verify it's not corrupt
        img = Image.open(path)  # Re-open after verify
        w, h = img.size

        # Decompression bomb check
        if w * h > int(os.getenv("MAX_IMAGE_PIXELS") or "16000000") or min(w, h) < 16:
            result["valid"] = False
            result["errors"].append(f"Image too large: {w}x{h} pixels (potential decompression bomb)")
            return result

        img.load()
        img.close()
        result["width"] = w
        result["height"] = h
        result["format"] = img.format
        result["mode"] = img.mode

    except Exception as e:
        result["valid"] = False
        result["errors"].append("Image decode failed")

    return result


# ──────────────────── EXIF Extraction ────────────────────

def _to_float(val):
    """Convert EXIF rational to float."""
    if hasattr(val, "numerator"):
        return float(val.numerator) / float(val.denominator) if val.denominator else float("nan")
    if isinstance(val, tuple) and len(val) == 2:
        return float(val[0]) / float(val[1]) if val[1] else float("nan")
    return float(val)


def _convert_gps_dms_to_decimal(coord_tuple, ref):
    """Convert GPS DMS coordinates to decimal degrees with hemisphere sign."""
    d = _to_float(coord_tuple[0])
    m = _to_float(coord_tuple[1])
    s = _to_float(coord_tuple[2])
    decimal = d + (m / 60.0) + (s / 3600.0)
    if isinstance(ref, bytes):
        ref = ref.decode("ascii")
    if ref not in ("N", "S", "E", "W") or not all(math.isfinite(v) for v in (d, m, s)) or d < 0 or not 0 <= m < 60 or not 0 <= s < 60:
        raise ValueError("Invalid GPS DMS")
    if ref in ("S", "W"):
        decimal = -decimal
    return decimal


def extract_exif_metadata(path: str) -> dict:
    """
    Extract comprehensive EXIF metadata from an image.
    Returns GPS, timestamps, camera info — all from actual data.
    """
    meta = {
        "has_exif": False,
        "gps": {"latitude": None, "longitude": None, "has_gps": False},
        "timestamp": {
            "datetime_original": None,
            "datetime_digitized": None,
            "datetime": None,
            "best_timestamp": None,
            "timezone_offset": None,
            "timezone_status": "unknown",
        },
        "camera": {
            "make": None,
            "model": None,
            "software": None,
        },
        "orientation": None,
    }

    try:
        img = Image.open(path)
        raw_exif = dict(img.getexif())
        for ifd in (34665, 34853):
            try:
                nested = img.getexif().get_ifd(ifd)
                if ifd == 34853 and nested:
                    raw_exif[ifd] = nested
                elif nested:
                    raw_exif.update(nested)
            except (KeyError, TypeError, ValueError):
                pass
        if not raw_exif:
            return meta

        meta["has_exif"] = True
        exif_data = {}
        for tag_id, value in raw_exif.items():
            tag_name = TAGS.get(tag_id, str(tag_id))
            exif_data[tag_name] = value

        # Camera info
        meta["camera"]["make"] = exif_data.get("Make")
        meta["camera"]["model"] = exif_data.get("Model")
        meta["camera"]["software"] = exif_data.get("Software")
        meta["orientation"] = exif_data.get("Orientation")

        # Timestamps — prefer DateTimeOriginal
        for key in ["DateTimeOriginal", "DateTimeDigitized", "DateTime"]:
            val = exif_data.get(key)
            if val:
                meta["timestamp"][key.lower().replace("datetime", "datetime_").replace("__", "_").rstrip("_")] = str(val)

        meta["timestamp"]["datetime_original"] = str(exif_data.get("DateTimeOriginal", "")) or None
        meta["timestamp"]["datetime_digitized"] = str(exif_data.get("DateTimeDigitized", "")) or None
        meta["timestamp"]["datetime"] = str(exif_data.get("DateTime", "")) or None

        # Best timestamp selection
        best = (
            meta["timestamp"]["datetime_original"]
            or meta["timestamp"]["datetime_digitized"]
            or meta["timestamp"]["datetime"]
        )
        meta["timestamp"]["best_timestamp"] = best if best else None

        # Timezone offset
        offset_key = "OffsetTimeOriginal" if meta["timestamp"]["datetime_original"] else ("OffsetTimeDigitized" if meta["timestamp"]["datetime_digitized"] else "OffsetTime")
        offset = exif_data.get(offset_key)
        if offset:
            meta["timestamp"]["timezone_offset"] = str(offset)
            meta["timestamp"]["timezone_status"] = "known"
        else:
            meta["timestamp"]["timezone_status"] = "timezone_unknown"

        # GPS extraction
        gps_info = exif_data.get("GPSInfo")
        if gps_info:
            gps_decoded = {}
            for gps_tag_id, gps_value in gps_info.items():
                gps_tag_name = GPSTAGS.get(gps_tag_id, str(gps_tag_id))
                gps_decoded[gps_tag_name] = gps_value

            lat_dms = gps_decoded.get("GPSLatitude")
            lat_ref = gps_decoded.get("GPSLatitudeRef")
            lon_dms = gps_decoded.get("GPSLongitude")
            lon_ref = gps_decoded.get("GPSLongitudeRef")

            if lat_dms and lat_ref and lon_dms and lon_ref:
                # EXIF references are axis-specific: E/W cannot describe latitude,
                # and N/S cannot describe longitude. Keep malformed GPS unavailable.
                if isinstance(lat_ref, bytes):
                    lat_ref = lat_ref.decode("ascii")
                if isinstance(lon_ref, bytes):
                    lon_ref = lon_ref.decode("ascii")
                if lat_ref not in ("N", "S") or lon_ref not in ("E", "W"):
                    raise ValueError("Invalid GPS hemisphere reference")
                lat = _convert_gps_dms_to_decimal(lat_dms, lat_ref)
                lon = _convert_gps_dms_to_decimal(lon_dms, lon_ref)

                # Validate ranges
                if -90 <= lat <= 90 and -180 <= lon <= 180:
                    meta["gps"]["latitude"] = round(lat, 7)
                    meta["gps"]["longitude"] = round(lon, 7)
                    meta["gps"]["has_gps"] = True

    except Exception as e:
        meta["_exif_error"] = "Metadata could not be fully decoded"

    return meta


# ──────────────────── GPS Validation ────────────────────

def haversine_distance(lat1, lon1, lat2, lon2) -> float:
    """Calculate distance in meters between two GPS points using Haversine."""
    R = 6371000  # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    a = min(1.0, max(0.0, a))
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def validate_gps_consistency(baseline_meta: dict, current_meta: dict) -> dict:
    """Compare GPS between baseline and current image."""
    result = {
        "baseline_gps": None,
        "current_gps": None,
        "distance_meters": None,
        "same_location": None,
        "status": "insufficient_data",
        "threshold_meters": GPS_MATCH_THRESHOLD_METERS,
    }

    b_gps = baseline_meta.get("gps", {})
    c_gps = current_meta.get("gps", {})

    if b_gps.get("has_gps"):
        result["baseline_gps"] = {"lat": b_gps["latitude"], "lon": b_gps["longitude"]}
    if c_gps.get("has_gps"):
        result["current_gps"] = {"lat": c_gps["latitude"], "lon": c_gps["longitude"]}

    if b_gps.get("has_gps") and c_gps.get("has_gps"):
        dist = haversine_distance(
            b_gps["latitude"], b_gps["longitude"],
            c_gps["latitude"], c_gps["longitude"]
        )
        result["distance_meters"] = round(dist, 2)
        result["same_location"] = dist <= GPS_MATCH_THRESHOLD_METERS
        result["status"] = "matched" if result["same_location"] else "mismatch"
    elif b_gps.get("has_gps") or c_gps.get("has_gps"):
        result["status"] = "partial_gps"
    else:
        result["status"] = "no_gps_data"

    return result


# ──────────────────── Timestamp Validation ────────────────────

def register_images(prev_path: str, curr_path: str) -> dict:
    """Attempt image registration using ORB features + RANSAC homography."""
    result = {
        "success": False,
        "method": "ORB_RANSAC",
        "keypoints_baseline": 0,
        "keypoints_current": 0,
        "raw_matches": 0,
        "inliers": 0,
        "inlier_ratio": 0.0,
        "quality": "failed",
        "aligned_current": None,
    }

    try:
        prev = safe_read_image_cv2(prev_path)
        curr = safe_read_image_cv2(curr_path)

        prev_gray = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)
        curr_gray = cv2.cvtColor(curr, cv2.COLOR_BGR2GRAY)

        # Resize current to match baseline dimensions for comparison
        h, w = prev_gray.shape
        curr_resized = curr_gray
        curr_color_resized = curr

        # ORB feature detection
        orb = cv2.ORB_create(nfeatures=2000)
        kp1, des1 = orb.detectAndCompute(prev_gray, None)
        kp2, des2 = orb.detectAndCompute(curr_resized, None)

        result["keypoints_baseline"] = len(kp1) if kp1 else 0
        result["keypoints_current"] = len(kp2) if kp2 else 0

        if des1 is None or des2 is None or len(kp1) < 10 or len(kp2) < 10:
            result["quality"] = "insufficient_features"
            return result

        # BFMatcher
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
        matches = bf.knnMatch(des1, des2, k=2)

        # Lowe's ratio test
        good = []
        for pair in matches:
            if len(pair) == 2:
                m, n = pair
                if m.distance < 0.75 * n.distance:
                    good.append(m)

        result["raw_matches"] = len(good)

        if len(good) < 10:
            result["quality"] = "insufficient_matches"
            return result

        # RANSAC homography
        src_pts = np.float32([kp1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        dst_pts = np.float32([kp2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)

        M, mask = cv2.findHomography(dst_pts, src_pts, cv2.RANSAC, 5.0)
        if M is None:
            result["quality"] = "homography_failed"
            return result

        inliers = int(mask.sum())
        result["inliers"] = inliers
        result["inlier_ratio"] = round(inliers / len(good), 3)

        if inliers < 10 or result["inlier_ratio"] < 0.5 or not np.isfinite(M).all():
            result["quality"] = "rejected_homography"
            return result

        # Warp current to align with baseline
        aligned = cv2.warpPerspective(curr_color_resized, M, (w, h))
        coverage = cv2.warpPerspective(np.ones(curr.shape[:2], np.uint8), M, (w, h))
        result["overlap_fraction"] = float(np.mean(coverage > 0))
        if result["overlap_fraction"] < 0.95:
            result["quality"] = "insufficient_overlap"
            return result
        result["aligned_current"] = aligned
        result["aligned_mask"] = coverage
        result["success"] = True

        if result["inlier_ratio"] > 0.5:
            result["quality"] = "good"
        elif result["inlier_ratio"] > 0.25:
            result["quality"] = "moderate"
        else:
            result["quality"] = "low"

    except Exception as e:
        result["error"] = "Provider or analysis operation failed"

    return result


# ──────────────────── SSIM ────────────────────

def compute_ssim(prev_path: str, curr_path: str, aligned_current=None, aligned_mask=None) -> dict:
    """Compute real SSIM between baseline and current images."""
    prev = safe_read_image_cv2(prev_path)
    prev_gray = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)

    if aligned_current is not None:
        curr_gray = cv2.cvtColor(aligned_current, cv2.COLOR_BGR2GRAY)
    else:
        curr = safe_read_image_cv2(curr_path)
        from services.science import fit_pair
        prev, curr = fit_pair(prev, curr)
        prev_gray = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)
        curr_gray = cv2.cvtColor(curr, cv2.COLOR_BGR2GRAY)

    score, diff_map = ssim(prev_gray, curr_gray, full=True)
    if aligned_mask is not None:
        valid = cv2.erode(aligned_mask, np.ones((7, 7), np.uint8)) > 0
        valid[:3, :] = False; valid[-3:, :] = False
        valid[:, :3] = False; valid[:, -3:] = False
        score = np.mean(diff_map[valid]) if np.any(valid) else float('nan')
        if not math.isfinite(float(score)):
            raise ValueError('Insufficient registered overlap')

    return {
        "ssim_score": round(float(score), 4),
        "used_aligned": aligned_current is not None,
        "comparison_mode": "aligned" if aligned_current is not None else "unregistered_center_crop_low_confidence",
        "note": "SSIM measures structural similarity. It is NOT authenticity proof, GPS verification, or carbon verification.",
    }


# ──────────────────── Vegetation Analysis ────────────────────

def validate_agricultural_scene(path: str) -> dict:
    """Validate whether the image is agricultural evidence, rejecting portraits/documents."""
    img = safe_read_image_cv2(path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    try:
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        face_cascade = cv2.CascadeClassifier(cascade_path)
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5)
        
        if len(faces) > 0:
            img_area = img.shape[0] * img.shape[1]
            for (x, y, w, h) in faces:
                if (w * h) / img_area > 0.05:
                    return {
                        "status": "NON_AGRICULTURAL",
                        "reason": "The uploaded image does not appear to contain agricultural or vegetation evidence."
                    }
    except Exception:
        pass
    
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    green_mask = cv2.inRange(hsv, np.array(HSV_HEALTHY_GREEN["lower"]), np.array(HSV_HEALTHY_GREEN["upper"]))
    brown_mask = cv2.inRange(hsv, np.array(HSV_BROWN_STRESS["lower"]), np.array(HSV_BROWN_STRESS["upper"]))
    
    pct = (cv2.countNonZero(green_mask) + cv2.countNonZero(brown_mask)) / (img.shape[0] * img.shape[1])
    
    if pct > 0.02:
        return {"status": "AGRICULTURAL_SCENE", "reason": "Vegetation/soil color signature detected."}
        
    return {"status": "UNCERTAIN", "reason": "Image lacks clear vegetation signatures or is ambiguous."}


def analyze_vegetation(path: str) -> dict:
    """HSV-based vegetation analysis with mutually exclusive ranges."""
    img = safe_read_image_cv2(path)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    total_pixels = hsv.shape[0] * hsv.shape[1]

    # Healthy green vegetation
    green_mask = cv2.inRange(hsv,
        np.array(HSV_HEALTHY_GREEN["lower"]),
        np.array(HSV_HEALTHY_GREEN["upper"]))
    green_pct = (cv2.countNonZero(green_mask) / total_pixels) * 100

    # Yellow stress
    yellow_mask = cv2.inRange(hsv,
        np.array(HSV_YELLOW_STRESS["lower"]),
        np.array(HSV_YELLOW_STRESS["upper"]))
    yellow_mask = cv2.bitwise_and(yellow_mask, cv2.bitwise_not(green_mask))
    yellow_pct = (cv2.countNonZero(yellow_mask) / total_pixels) * 100

    # Brown stress
    brown_mask = cv2.inRange(hsv,
        np.array(HSV_BROWN_STRESS["lower"]),
        np.array(HSV_BROWN_STRESS["upper"]))
    brown_mask = cv2.bitwise_and(brown_mask, cv2.bitwise_not(cv2.bitwise_or(green_mask, yellow_mask)))
    brown_pct = (cv2.countNonZero(brown_mask) / total_pixels) * 100

    stress_pct = yellow_pct + brown_pct
    asset_id = str(uuid.uuid4())
    mask_path = os.path.join(TEMP_DIR, asset_id + '_vegetation.png')
    overlay_path = os.path.join(TEMP_DIR, asset_id + '_overlay.jpg')
    mask = np.zeros_like(img)
    mask[green_mask > 0] = (0, 200, 0)
    mask[yellow_mask > 0] = (0, 200, 200)
    mask[brown_mask > 0] = (40, 80, 140)
    cv2.imwrite(mask_path, mask)
    cv2.imwrite(overlay_path, cv2.addWeighted(img, .65, mask, .35, 0))

    return {
        "mask_path": mask_path,
        "overlay_path": overlay_path,
        "note": "HSV color coverage heuristic; yellow/brown can include soil or non-vegetation.",
        "healthy_vegetation_percent": round(green_pct, 2),
        "yellow_stress_percent": round(yellow_pct, 2),
        "brown_stress_percent": round(brown_pct, 2),
        "total_stress_percent": round(stress_pct, 2),
        "engine_used": "HSVVegetationAnalyzer",
        "engine_version": "1.0.0",
        "config_version": CONFIG_VERSION,
    }


def compute_vegetation_change(baseline_veg: dict, current_veg: dict) -> dict:
    """Compare vegetation between baseline and current."""
    b = baseline_veg["healthy_vegetation_percent"]
    c = current_veg["healthy_vegetation_percent"]
    change = c - b

    return {
        "baseline_vegetation_percent": b,
        "current_vegetation_percent": c,
        "vegetation_change_percent": round(change, 2),
        "baseline_stress_percent": baseline_veg["total_stress_percent"],
        "current_stress_percent": current_veg["total_stress_percent"],
    }


# ──────────────────── Heatmap ────────────────────

def create_growth_heatmap(prev_path: str, curr_path: str, output_path: str,
                          aligned_current=None, registration_success=False, aligned_mask=None) -> dict:
    """Generate real change heatmap from images."""
    prev = safe_read_image_cv2(prev_path)
    prev_gray = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)

    if aligned_current is not None:
        curr_color = aligned_current
        curr_gray = cv2.cvtColor(aligned_current, cv2.COLOR_BGR2GRAY)
    else:
        curr = safe_read_image_cv2(curr_path)
        from services.science import fit_pair
        prev, curr_color = fit_pair(prev, curr)
        prev_gray = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)
        curr_gray = cv2.cvtColor(curr_color, cv2.COLOR_BGR2GRAY)

    diff = cv2.absdiff(prev_gray, curr_gray)
    diff = cv2.normalize(diff, None, 0, 255, cv2.NORM_MINMAX)
    heatmap = cv2.applyColorMap(diff, cv2.COLORMAP_JET)
    overlay = cv2.addWeighted(curr_color, 0.6, heatmap, 0.4, 0)
    if aligned_mask is not None:
        overlay[aligned_mask == 0] = 0
    cv2.imwrite(output_path, overlay)

    return {
        "path": output_path,
        "confidence": "high" if registration_success else "low",
        "note": "Low confidence heatmap — images not aligned" if not registration_success else "Aligned heatmap",
    }


# ──────────────────── ELA ────────────────────

def perform_ela(path: str, output_path: str) -> dict:
    """Error Level Analysis for forensic screening."""
    try:
        img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        tmp_path = output_path + ".tmp.jpg"
        img.save(tmp_path, "JPEG", quality=90)
        ela = ImageChops.difference(img, Image.open(tmp_path))
        ela = ImageEnhance.Brightness(ela).enhance(30)
        ela.save(output_path)
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

        return {
            "path": output_path,
            "method": "JPEG_recompression_ELA",
            "note": "ELA is forensic screening evidence. It does NOT guarantee authenticity without a validated classifier.",
        }
    except Exception as e:
        return {"path": None, "error": str(e)}


# ──────────────────── Satellite Reference ────────────────────

def fetch_satellite_reference(lat: float, lon: float, output_path: str) -> dict:
    """Fetch satellite reference image from configured provider."""
    result = {
        "available": False,
        "provider": "google_maps_static",
        "requested_gps": {"lat": lat, "lon": lon},
        "acquisition_date": None,
        "requested_at": datetime.now(timezone.utc).isoformat(),
        "fetched_at": None,
        "zoom": 20,
        "path": None,
        "visual_match": "not_evaluated",
        "satellite_visual_match": "not_evaluated",
        "satellite_match": None,
        "satellite_retrieved": False,
        "note": "Satellite reference retrieved. Download does NOT constitute verification.",
    }

    if not GOOGLE_API_KEY or (os.getenv("ENABLE_PAID_SATELLITE") or "false").lower() != "true":
        result["status"] = "provider_unavailable"
        result["note"] = "Google Maps API key not configured"
        return result

    try:
        import requests
        url = (
            f"https://maps.googleapis.com/maps/api/staticmap?"
            f"center={lat},{lon}&zoom=20&size=600x600"
            f"&maptype=satellite&key={GOOGLE_API_KEY}"
        )
        r = requests.get(url, timeout=15)
        if r.status_code == 200 and len(r.content) > 1000:
            with open(output_path, "wb") as f:
                f.write(r.content)
            if not validate_image_file(output_path)["valid"]:
                result["status"] = "invalid_provider_image"
                return result
            result["available"] = True
            result["satellite_retrieved"] = True
            result["fetched_at"] = datetime.now(timezone.utc).isoformat()
            result["path"] = output_path
            result["image_hash"] = hashlib.sha256(r.content).hexdigest()
            result["status"] = "retrieved"
        else:
            result["status"] = f"http_error_{r.status_code}"
    except Exception as e:
        result["status"] = "fetch_failed"
        result["error"] = "Provider or analysis operation failed"

    return result


# ──────────────────── Trust Score ────────────────────

from services.reporting import generate_audit_pdf

from services.science import validate_timestamps, compute_trust_score, CarbonEstimator
estimate_carbon = CarbonEstimator().estimate

def perform_audit(prev_image_path: str, curr_image_path: str, project_id: str, project_area_hectares=None, audit_id=None, created_at=None) -> dict:
    """
    Perform complete audit analysis on two images.
    ALL values are computed from actual input — no fake data.
    """
    import random, string
    audit_id = audit_id or f"GRV-EVD-{datetime.now(timezone.utc).year}-{''.join(random.choices(string.ascii_uppercase + string.digits, k=6))}"
    created_at = created_at or datetime.now(timezone.utc).isoformat()

    # File paths for generated assets
    heatmap_path = os.path.join(TEMP_DIR, f"{audit_id}_heatmap.jpg")
    ela_path = os.path.join(TEMP_DIR, f"{audit_id}_ela.jpg")
    satellite_path = os.path.join(TEMP_DIR, f"{audit_id}_satellite.png")
    pdf_path = os.path.join(TEMP_DIR, f"{audit_id}_report.pdf")

    # ── Step 0: Validate uploaded files ──
    baseline_valid = validate_image_file(prev_image_path)
    current_valid = validate_image_file(curr_image_path)

    if not baseline_valid["valid"]:
        return {"success": False, "error": {"code": "INVALID_BASELINE", "message": str(baseline_valid["errors"])}}
    if not current_valid["valid"]:
        return {"success": False, "error": {"code": "INVALID_CURRENT", "message": str(current_valid["errors"])}}

    # ── Step 1: File hashes for integrity ──
    baseline_hash = sha256_file(prev_image_path)
    current_hash = sha256_file(curr_image_path)
    if baseline_hash == current_hash:
        return {
            "success": True,
            "audit_id": audit_id,
            "project_id": project_id,
            "created_at": created_at,
            "status": "EXACT_DUPLICATE",
            "reason": "The baseline and current images are identical. Independent evidence is required.",
            "evidence_quality": "NOT SCORED",
            "baseline_hash": baseline_hash,
            "current_hash": current_hash,
            "baseline_path": prev_image_path,
            "current_path": curr_image_path
        }

    # ── Step 2: EXIF extraction from BOTH images ──
    baseline_meta = extract_exif_metadata(prev_image_path)
    current_meta = extract_exif_metadata(curr_image_path)

    # ── Step 3: GPS validation ──
    gps_validation = validate_gps_consistency(baseline_meta, current_meta)

    # ── Step 4: Timestamp validation ──
    timestamp_validation = validate_timestamps(baseline_meta, current_meta)

    # ── Step 4.5: Agricultural Scene Validation ──
    baseline_ag_valid = validate_agricultural_scene(prev_image_path)
    current_ag_valid = validate_agricultural_scene(curr_image_path)
    
    if baseline_ag_valid["status"] == "NON_AGRICULTURAL" or current_ag_valid["status"] == "NON_AGRICULTURAL":
        return {
            "success": True,
            "audit_id": audit_id,
            "project_id": project_id,
            "created_at": created_at,
            "status": "INVALID_EVIDENCE",
            "image_validation": "NON_AGRICULTURAL",
            "baseline_validation": baseline_ag_valid,
            "current_validation": current_ag_valid,
            "reason": "The uploaded image does not appear to contain agricultural or vegetation evidence.",
            "evidence_quality": "NOT SCORED",
            "vegetation_change": "NOT ANALYZED",
            "carbon_estimation": "NOT ANALYZED",
            "baseline_hash": baseline_hash,
            "current_hash": current_hash,
            "baseline_metadata": baseline_meta,
            "current_metadata": current_meta,
            "baseline_path": prev_image_path,
            "current_path": curr_image_path
        }

    # ── Step 5: Image registration ──
    registration = register_images(prev_image_path, curr_image_path)
    aligned_current = registration.pop("aligned_current", None)
    aligned_mask = registration.pop("aligned_mask", None)

    # ── Step 6: SSIM ──
    ssim_result = compute_ssim(prev_image_path, curr_image_path, aligned_current, aligned_mask)

    # ── Step 7: Vegetation analysis ──
    baseline_veg = analyze_vegetation(prev_image_path)
    current_veg = analyze_vegetation(curr_image_path)
    vegetation_change = compute_vegetation_change(baseline_veg, current_veg)

    # ── Step 8: Heatmap ──
    heatmap_result = create_growth_heatmap(
        prev_image_path, curr_image_path, heatmap_path,
        aligned_current, registration.get("success", False), aligned_mask
    ) if registration.get('success') else {'status':'UNAVAILABLE','path':None,'confidence':'unavailable','note':'Registration failed; pixel change map is not scientifically interpretable. Independent aggregate metrics remain available.'}
    registration['status'] = 'ALIGNED' if registration.get('success') else 'FAILED'

    # ── Step 9: ELA on current image ──
    ela_result = perform_ela(curr_image_path, ela_path)

    # ── Step 10: Satellite reference ──
    satellite_result = {"available": False, "status": "no_gps_for_satellite", "satellite_retrieved": False, "satellite_match": None, "satellite_visual_match": "not_evaluated"}
    best_gps = None
    if current_meta["gps"]["has_gps"]:
        best_gps = current_meta["gps"]
    elif baseline_meta["gps"]["has_gps"]:
        best_gps = baseline_meta["gps"]

    if best_gps:
        satellite_result = fetch_satellite_reference(
            best_gps["latitude"], best_gps["longitude"], satellite_path
        )

    # ── Step 11: Trust Score ──
    trust_components = {
        "baseline_has_exif": baseline_meta["has_exif"],
        "current_has_exif": current_meta["has_exif"],
        "gps_status": gps_validation["status"],
        "timestamp_status": timestamp_validation["status"],
        "registration_quality": registration.get("quality", "failed"),
        "ssim_score": ssim_result["ssim_score"],
        "vegetation_change_percent": vegetation_change["vegetation_change_percent"],
        "current_vegetation_percent": current_veg["healthy_vegetation_percent"],
        "ela_available": ela_result.get("path") is not None,
        "satellite_available": satellite_result.get("available", False),
    }
    trust_score = compute_trust_score(trust_components)
    if baseline_hash == current_hash:
        trust_score["warnings"].append("Identical evidence files; no independent monitoring evidence.")

    # ── Step 12: Carbon estimation ──
    carbon_estimation = estimate_carbon(vegetation_change, timestamp_validation, project_area_hectares)

    # ── Compile full audit result ──
    audit_data = {
        "success": True,
        "audit_id": audit_id,
        "project_id": project_id,
        "created_at": created_at,
        "algorithm_version": ALGORITHM_VERSION,
        "config_version": CONFIG_VERSION,
        "baseline_hash": baseline_hash,
        "current_hash": current_hash,
        "baseline_metadata": baseline_meta,
        "current_metadata": current_meta,
        "gps_validation": gps_validation,
        "timestamp_validation": timestamp_validation,
        "registration": registration,
        "ssim": ssim_result,
        "baseline_vegetation": baseline_veg,
        "current_vegetation": current_veg,
        "vegetation_change": vegetation_change,
        "heatmap": heatmap_result,
        "ela": ela_result,
        "satellite": satellite_result,
        "trust_score": trust_score,
        "carbon_estimation": carbon_estimation,
        "status": "analysis_complete",
        "reviewer_decision": "pending",
        "crop_consistency": "UNCERTAIN",
        "crop_consistency_reason": "Deterministic classification unavailable; relies on user-provided crop type.",
    }

    audit_data["baseline_path"] = prev_image_path
    audit_data["current_path"] = curr_image_path
    audit_data["heatmap_path"] = heatmap_path if registration.get('success') else None
    audit_data["ela_path"] = ela_result.get("path")
    from services.image_evidence import quality, duplicates, rgb_metrics, rgb_array, geotiff_metadata, quality_evidence
    audit_data['image_quality'] = {'baseline':quality(prev_image_path),'current':quality(curr_image_path)}
    audit_data['integrity'] = duplicates(prev_image_path,curr_image_path,baseline_hash,current_hash)
    audit_data['raster_metadata'] = {'baseline':geotiff_metadata(prev_image_path),'current':geotiff_metadata(curr_image_path)}
    audit_data['spectral_analysis'] = {'baseline':rgb_metrics(rgb_array(prev_image_path)), 'current':rgb_metrics(rgb_array(curr_image_path)),
                                      'status':'FALLBACK','source':'COMPUTED','fallback_used':True,'message':'NIR unavailable; real RGB indices used.'}
    audit_data['evidence_quality'] = quality_evidence(audit_data)
    return audit_data
