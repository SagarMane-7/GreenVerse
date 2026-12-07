"""Conservative scientific helpers; missing evidence stays missing."""
import json
import os
from datetime import datetime
import cv2
import numpy as np

def validate_timestamps(baseline, current):
    b, c = baseline.get('timestamp', {}), current.get('timestamp', {})
    result = dict(baseline_timestamp=b.get('best_timestamp'), current_timestamp=c.get('best_timestamp'),
                  monitoring_interval=None, monitoring_interval_days=None, temporal_order_valid=None,
                  status='insufficient_timestamp_evidence', timezone_uncertain=True)
    if not result['baseline_timestamp'] or not result['current_timestamp']:
        return result
    try:
        dates = []
        for meta in (b, c):
            value = datetime.strptime(meta['best_timestamp'].strip(), '%Y:%m:%d %H:%M:%S')
            offset = meta.get('timezone_offset')
            if offset:
                value = datetime.fromisoformat(value.isoformat() + offset)
            dates.append(value)
        if any(d.tzinfo is None for d in dates):
            result['status'] = 'timezone_unknown'
            result['note'] = 'Exact interval and ordering require timezone evidence.'
            return result
        seconds = (dates[1] - dates[0]).total_seconds()
        result.update(timezone_uncertain=False, monitoring_interval_days=seconds / 86400,
                      monitoring_interval=f'{seconds / 86400:.6f} days', temporal_order_valid=seconds > 0,
                      status='valid' if seconds > 0 else 'invalid_order')
    except (ValueError, TypeError):
        result['status'] = 'unparseable_timestamps'
    return result

def boundary_check(boundary, baseline, current):
    if not boundary:
        return {'status': 'unavailable', 'baseline_inside': None, 'current_inside': None}
    # Antimeridian polygons require a geodesic implementation, so do not guess.
    if max(p[0] for p in boundary) - min(p[0] for p in boundary) > 180:
        return {'status': 'manual_review_required', 'baseline_inside': None, 'current_inside': None}
    polygon = np.array(boundary, dtype=np.float32)
    result = {'status': 'evaluated'}
    for label, meta in [('baseline', baseline), ('current', current)]:
        gps = meta.get('gps', {})
        result[label + '_inside'] = (cv2.pointPolygonTest(polygon, (gps['longitude'], gps['latitude']), False) >= 0
                                     if gps.get('has_gps') else None)
    if None in (result['baseline_inside'], result['current_inside']):
        result['status'] = 'insufficient_evidence'
    return result

def fit_pair(previous, current):
    """Central common crop without distortion; fallback is explicitly unregistered."""
    h, w = min(previous.shape[0], current.shape[0]), min(previous.shape[1], current.shape[1])
    def crop(img):
        y, x = (img.shape[0] - h) // 2, (img.shape[1] - w) // 2
        return img[y:y+h, x:x+w]
    return crop(previous), crop(current)

def compute_trust_score(components):
    weights = json.loads(os.getenv('EVIDENCE_SCORE_WEIGHTS') or '{"metadata_completeness":0.3,"gps_consistency":0.3,"timestamp_consistency":0.2,"registration_quality":0.2}')
    values = {
        'metadata_completeness': (int(components.get('baseline_has_exif', False)) + int(components.get('current_has_exif', False))) / 2,
        'gps_consistency': float(components.get('gps_status') == 'matched'),
        'timestamp_consistency': float(components.get('timestamp_status') == 'valid'),
        'registration_quality': {'good': 1, 'moderate': .5}.get(components.get('registration_quality'), 0),
    }
    if set(weights) != set(values) or any(not isinstance(w, (int, float)) or not np.isfinite(w) or w < 0 for w in weights.values()) or abs(sum(weights.values()) - 1) > 1e-6:
        raise ValueError('Evidence weights must cover supported components and sum to one.')
    warnings = [f'{name}: incomplete or inconsistent evidence; manual review required.' for name, value in values.items() if value < 1]
    warnings += ['SSIM is structural similarity only; it contributes no authenticity score.',
                 'ELA, vegetation color and satellite retrieval do not establish carbon or authenticity.']
    return dict(total_score=round(sum(values[k] * weights[k] for k in values) * 100, 1), max_possible=100,
                component_scores={k: v * 100 for k, v in values.items()}, weights=weights,
                warnings=warnings, score_version='evidence-2.0', note='Evidence completeness and consistency rubric; not AI confidence or formal verification.')

class CarbonEstimator:
    def estimate(self, vegetation_change, timestamp_data, project_area_hectares=None):
        return {'status': 'insufficient_data', 'carbon_status': 'insufficient_data', 'estimate_type': None,
                'estimated_tco2': None, 'eligible_for_credit_issuance': False,
                'limitations': ['RGB color coverage does not measure biomass or carbon.',
                               'Validated methodology, field inventory, uncertainty, leakage and permanence evidence are required.']}
