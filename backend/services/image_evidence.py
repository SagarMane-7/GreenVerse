"""Measured image quality, integrity signals and optional spectral analysis.

Band identities and dataset labels supplied by users retain USER_PROVIDED provenance.
No classifier, radiometric calibration, crop identification or geolocation is inferred.
"""
import os
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps


def rgb_array(path):
    with Image.open(path) as image:
        return np.asarray(ImageOps.exif_transpose(image).convert('RGB'))


def statistics(values):
    values = np.asarray(values, dtype=np.float64)
    values = values[np.isfinite(values)]
    if not values.size:
        return dict(mean=None, median=None, std=None, min=None, max=None, count=0)
    return dict(mean=float(values.mean()), median=float(np.median(values)), std=float(values.std()),
                min=float(values.min()), max=float(values.max()), count=int(values.size))


def quality(path):
    rgb = rgb_array(path)
    grey = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    brightness, contrast = float(grey.mean()), float(grey.std())
    sharpness = float(cv2.Laplacian(grey, cv2.CV_64F).var())
    dark = float(os.getenv('QUALITY_DARK_MAX') or '25')
    bright = float(os.getenv('QUALITY_BRIGHT_MIN') or '235')
    blur = float(os.getenv('QUALITY_BLUR_MIN') or '40')
    min_contrast = float(os.getenv('QUALITY_CONTRAST_MIN') or '15')
    issues = []
    if brightness < dark: issues.append('DARK_IMAGE')
    if brightness > bright: issues.append('BRIGHT_IMAGE')
    if sharpness < blur: issues.append('LOW_SHARPNESS')
    if contrast < min_contrast: issues.append('LOW_CONTRAST')
    valid = np.any(rgb != 0, axis=2)
    return dict(source='COMPUTED', brightness=brightness, contrast=contrast, sharpness=sharpness,
                resolution={'width':rgb.shape[1],'height':rgb.shape[0]},
                valid_pixel_percentage=float(valid.mean()*100),
                nodata_percentage=None, black_pixel_percentage=float((~valid).mean()*100),
                classification='POOR' if len(issues)>1 else 'ACCEPTABLE' if issues else 'GOOD', warnings=issues,
                thresholds={'dark_max':dark,'bright_min':bright,'blur_min':blur,'contrast_min':min_contrast},
                note='Sharpness and contrast are image measurements, not authenticity. Black pixels are excluded by the RGB valid-region rule; nodata is unknown without source metadata.')


def perceptual_hash(path):
    grey = cv2.cvtColor(rgb_array(path), cv2.COLOR_RGB2GRAY)
    small = cv2.resize(grey,(32,32),interpolation=cv2.INTER_AREA).astype(np.float32)
    low = cv2.dct(small)[:8,:8].flatten()[1:]
    bits = low > np.median(low)
    return f'{sum(int(v)<<i for i,v in enumerate(bits)):016x}'


def duplicates(before, after, before_sha, after_sha):
    b,c=perceptual_hash(before),perceptual_hash(after)
    distance=(int(b,16)^int(c,16)).bit_count()
    threshold=int(os.getenv('PERCEPTUAL_DUPLICATE_MAX_DISTANCE') or '6')
    status='EXACT_DUPLICATE' if before_sha==after_sha else 'POSSIBLE_DUPLICATE' if distance<=threshold else 'DISTINCT'
    return dict(status=status, before_phash=b, after_phash=c, hamming_distance=distance,
                threshold=threshold, source='COMPUTED',
                note='Near-duplicate similarity is a review signal, not fraud proof; uniform images can collide.')


def region_mask(rgb, boundary=None):
    valid=np.isfinite(rgb).all(axis=2)&np.any(rgb!=0,axis=2)
    if boundary is not None:
        if boundary.shape != rgb.shape[:2]: raise ValueError('Boundary dimensions must match evidence.')
        valid &= np.isfinite(boundary)&(boundary>0)
    return valid


def rgb_metrics(rgb, boundary=None):
    valid=region_mask(rgb,boundary)
    # ExG and VARI operate on normalized RGB. These indices are not NDVI.
    values=rgb.astype(np.float64)/255
    r,g,b=values[:,:,0],values[:,:,1],values[:,:,2]
    exg=2*g-r-b
    denominator=g+r-b
    vari=np.full(r.shape,np.nan)
    np.divide(g-r,denominator,out=vari,where=valid&(np.abs(denominator)>1e-8))
    hsv=cv2.cvtColor(rgb.astype(np.uint8),cv2.COLOR_RGB2HSV)
    from services.audit_core import HSV_HEALTHY_GREEN
    vegetation=valid&np.all(hsv>=HSV_HEALTHY_GREEN['lower'],axis=2)&np.all(hsv<=HSV_HEALTHY_GREEN['upper'],axis=2)
    return dict(analysis_type='RGB_BASED_ANALYSIS', source='COMPUTED', exg=statistics(exg[valid]),
                vari=statistics(vari[valid]), vegetation_coverage=float(vegetation.sum()/valid.sum()*100) if valid.any() else None,
                valid_pixel_percentage=float(valid.mean()*100), analysis_scope='FIELD_MASK' if boundary is not None else 'VALID_IMAGE_REGION',
                boundary_verified=False, boundary_source='USER_PROVIDED' if boundary is not None else 'UNAVAILABLE',
                engine='HSV_EXG_VARI', engine_version='1.0', note='RGB color proxies only. NIR was not synthesized.')


def ndvi_metrics(red, nir, boundary=None, nodata=None):
    red,nir=np.asarray(red,dtype=np.float64),np.asarray(nir,dtype=np.float64)
    if red.ndim!=2 or red.shape!=nir.shape: raise ValueError('Red and NIR must be co-registered with matching dimensions.')
    valid=np.isfinite(red)&np.isfinite(nir)&(red>=0)&(nir>=0)&((red+nir)>1e-8)
    if nodata is not None: valid &= (red!=nodata)&(nir!=nodata)
    if boundary is not None:
        if boundary.shape!=red.shape: raise ValueError('Boundary dimensions must match bands.')
        valid &= np.isfinite(boundary)&(boundary>0)
    values=np.full(red.shape,np.nan)
    np.divide(nir-red,nir+red,out=values,where=valid)
    threshold=float(os.getenv('NDVI_VEGETATION_THRESHOLD') or '0.3')
    return dict(analysis_type='NDVI_ANALYSIS',source='COMPUTED',ndvi=statistics(values[valid]),
                vegetation_coverage=float((values[valid]>threshold).mean()*100) if valid.any() else None,
                valid_pixel_percentage=float(valid.mean()*100), threshold=threshold,
                analysis_scope='FIELD_MASK' if boundary is not None else 'VALID_IMAGE_REGION', boundary_verified=False,
                boundary_source='USER_PROVIDED' if boundary is not None else 'UNAVAILABLE',
                engine='NDVI',engine_version='1.0', note='NDVI from declared red/NIR inputs; radiometric calibration and band identity require source evidence.')


def geotiff_metadata(path):
    if Path(path).suffix.lower() not in ('.tif','.tiff'): return {'status':'UNAVAILABLE','source':'UNAVAILABLE'}
    try:
        import rasterio
        with rasterio.open(path) as src:
            return dict(status='SUCCESS',source='SOURCE_METADATA',crs=str(src.crs) if src.crs else None,
                        transform=list(src.transform),bounds=list(src.bounds),pixel_resolution=list(src.res),
                        dtype=list(src.dtypes),nodata=src.nodata if src.nodata is not None and np.isfinite(src.nodata) else None,
                        bands=src.count,driver=src.driver,width=src.width,height=src.height,
                        nodata_percentage=float((src.dataset_mask()==0).mean()*100),
                        acquisition_date=src.tags().get('TIFFTAG_DATETIME'), band_descriptions=list(src.descriptions))
    except ImportError:
        return {'status':'NOT_CONFIGURED','source':'UNAVAILABLE','message':'GeoTIFF reader is not installed.'}
    except Exception:
        return {'status':'UNAVAILABLE','source':'UNAVAILABLE','message':'Raster metadata could not be read.'}


def quality_evidence(result):
    b,c=result['baseline_metadata'],result['current_metadata']
    checks={
      'capture_dates':bool(b['timestamp'].get('best_timestamp') and c['timestamp'].get('best_timestamp')),
      'gps':bool(b['gps'].get('has_gps') and c['gps'].get('has_gps')),
      'alignment':bool(result['registration'].get('success')),
      'image_quality':True,
      'integrity_hashes':bool(result['baseline_hash'] and result['current_hash']),
    }
    import json
    weights=json.loads(os.getenv('QUALITY_SCORE_WEIGHTS') or '{"image_quality":0.4,"alignment":0.2,"time":0.2,"location":0.2}')
    values={'image_quality':sum({'GOOD':1,'ACCEPTABLE':0.5,'POOR':0}[result['image_quality'][side]['classification']] for side in ('baseline','current'))/2,
            'alignment':float(checks['alignment']), 'time':float(result['timestamp_validation'].get('temporal_order_valid') is True),
            'location':float(result['gps_validation']['status']=='matched')}
    if set(weights)!=set(values) or any(not np.isfinite(v) or v<0 for v in weights.values()) or abs(sum(weights.values())-1)>1e-6:
        raise ValueError('Quality weights must be nonnegative and sum to one.')
    return dict(quality_score=round(sum(weights[k]*values[k] for k in weights)*100,2),
                completeness_percent=sum(checks.values())/len(checks)*100, completeness_checks=checks,
                components=values, weights=weights, version='quality-1.0',source='COMPUTED',
                note='Missing evidence reduces completeness. This rubric is not AI confidence, fraud probability or formal verification.')
