"""Reports are rendered only from a stored audit snapshot."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from fpdf import FPDF
from PIL import Image, ImageOps

TITLE = 'GreenVerse: AI-based Digital Carbon Credit Verification and Validation System'

def generate_audit_pdf(audit, output_path):
    pdf = FPDF()
    pdf.set_auto_page_break(True, 16)
    pdf.add_page()
    pdf.set_font('Arial', 'B', 14)
    pdf.multi_cell(0, 7, 'AUTOMATED PRE-VERIFICATION REPORT')
    pdf.multi_cell(0, 7, TITLE)
    pdf.set_font('Arial', '', 10)
    pdf.multi_cell(0, 6, 'Pre-verification evidence report. Automated analysis and reviewer approval do not constitute accredited verification or authorize credit issuance.')
    def text(value):
        return str(value).encode('latin-1', 'replace').decode('latin-1')
    for key in ('audit_id', 'project_id', 'created_at', 'completed_at', 'algorithm_version', 'config_version',
                'baseline_hash', 'current_hash', 'status', 'reviewer_decision', 'project',
                'baseline_metadata', 'current_metadata', 'gps_validation', 'boundary_validation',
                'timestamp_validation', 'registration', 'ssim', 'baseline_vegetation', 'current_vegetation',
                'vegetation_change', 'heatmap', 'ela', 'satellite', 'carbon_estimation', 'trust_score', 'history',
                'evidence_code', 'farm', 'image_quality', 'raster_metadata', 'integrity', 'spectral_analysis', 'evidence_quality'):
        pdf.ln(3)
        pdf.set_font('Arial', 'B', 10)
        pdf.multi_cell(0, 5, key.replace('_', ' ').title())
        pdf.set_font('Arial', '', 9)
        value = audit.get(key, 'unavailable')
        if isinstance(value, dict):
            value = {k: v for k, v in value.items() if not k.endswith('path') and k != 'error'}
        content = json.dumps(value, ensure_ascii=False, indent=2) if isinstance(value, (dict, list)) else value
        pdf.multi_cell(0, 5, text(content))
    images = [('Submitted Baseline Evidence Image', audit.get('baseline_path')),
              ('Submitted Current Evidence Image', audit.get('current_path')),
              ('Baseline Vegetation Mask: HSV fallback evidence', audit.get('baseline_vegetation', {}).get('mask_path')),
              ('Current Vegetation Mask: HSV fallback evidence', audit.get('current_vegetation', {}).get('mask_path')),
              ('Baseline Vegetation Overlay: HSV fallback evidence', audit.get('baseline_vegetation', {}).get('overlay_path')),
              ('Current Vegetation Overlay: HSV fallback evidence', audit.get('current_vegetation', {}).get('overlay_path')),
              ('Change Heatmap: ' + audit.get('heatmap', {}).get('confidence', 'unavailable'), audit.get('heatmap_path')),
              ('Error Level Analysis: evidence only', audit.get('ela_path')),
              ('Satellite Reference Retrieved: latest available reference, acquisition date may be unknown', audit.get('satellite', {}).get('path'))]
    with TemporaryDirectory() as directory:
        for index, (label, path) in enumerate(images):
            if path and Path(path).is_file():
                pdf.add_page()
                pdf.set_font('Arial', 'B', 11)
                pdf.multi_cell(0, 6, text(label))
                with Image.open(path) as image:
                    image = ImageOps.exif_transpose(image).convert('RGB')
                    w, h = image.size
                    scale = min(185 / w, 225 / h)
                    target = str(Path(directory) / f'{index}.jpg')
                    image.save(target, 'JPEG', quality=90)
                    pdf.image(target, x=12, y=40, w=w * scale, h=h * scale)
        pdf.output(output_path)
    return output_path
