"""Optional NIR and field-mask handling for submitted, co-registered evidence."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
from services.image_evidence import rgb_array, rgb_metrics, ndvi_metrics


def single_band(path):
    if Path(path).suffix.lower() in ('.tif','.tiff'):
        import rasterio
        with rasterio.open(path) as src:
            if src.count!=1: raise ValueError('Separate NIR and boundary uploads must contain one band.')
            return src.read(1,masked=True).astype(float).filled(np.nan)
    with Image.open(path) as image:
        values=np.asarray(ImageOps.exif_transpose(image))
        if values.ndim!=2: raise ValueError('Separate NIR and boundary uploads must contain one band.')
        return values.astype(float)


def analyze(path, nir_path=None, mask_path=None, red_band=None, nir_band=None, co_registered=False):
    rgb=rgb_array(path)
    mask=single_band(mask_path) if mask_path else None
    if not nir_path and nir_band is None:
        return rgb_metrics(rgb,mask)
    if not co_registered:
        raise ValueError('Confirm source band identity, common radiometric units and within-date co-registration before NDVI analysis.')
    if nir_band is not None:
        if Path(path).suffix.lower() not in ('.tif','.tiff') or red_band is None or red_band==nir_band:
            raise ValueError('Distinct explicit red/NIR band indices require TIFF evidence.')
        import rasterio
        with rasterio.open(path) as src:
            if not 1<=red_band<=src.count or not 1<=nir_band<=src.count: raise ValueError('Band index outside source raster.')
            red=src.read(red_band,masked=True).astype(float).filled(np.nan)
            nir=src.read(nir_band,masked=True).astype(float).filled(np.nan)
            # Scaling/offsets from the source are applied independently; never guessed.
            red=red*src.scales[red_band-1]+src.offsets[red_band-1]
            nir=nir*src.scales[nir_band-1]+src.offsets[nir_band-1]
    else:
        # Separate Agriculture-Vision style 8-bit RGB/NIR imagery with common units.
        red=rgb[:,:,0].astype(float)
        nir=single_band(nir_path)
        if np.any(nir[np.isfinite(nir)]>255): raise ValueError('Separate NIR must use the same 8-bit units as RGB; provide calibrated multiband TIFF instead.')
    return dict(ndvi_metrics(red,nir,mask), band_identity_source='USER_PROVIDED',
                co_registration_source='USER_PROVIDED', red_band=red_band, nir_band=nir_band)
