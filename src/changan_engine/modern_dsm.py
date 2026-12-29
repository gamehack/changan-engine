"""Modern DSM smoothing diagnostic. Never export historic elevations from this module."""
import numpy as np
from scipy.ndimage import gaussian_filter,percentile_filter
from scipy.signal import find_peaks

def diagnose(dsm,spacing=30):
    if not isinstance(dsm,np.ndarray) or dsm.ndim!=2 or not np.isfinite(dsm).all() or min(dsm.shape)<30:raise ValueError('Valid complete DSM needed')
    # Two alternative smooth low envelopes; building and vegetation bias remains unknown.
    lo=gaussian_filter(percentile_filter(dsm,25,size=7,mode='nearest'),3,mode='nearest')
    med=gaussian_filter(percentile_filter(dsm,50,size=7,mode='nearest'),3,mode='nearest')
    profile=np.median(lo,axis=1);peaks,prop=find_peaks(profile,prominence=1.25,distance=20)
    delta=med-lo;residual=dsm-lo
    def stats(a):return {k:float(v) for k,v in zip(('minimum','p05','median','p95','maximum'),np.percentile(a,(0,5,50,95,100)))}
    diffx=np.diff(lo,axis=1)/spacing;diffz=np.diff(lo,axis=0)/spacing
    return {'classification':'PRIVATE_MODERN_DSM_DIAGNOSTIC','historical_ready':False,'origin':None,'publishable_geometry':False,
      'spacing_m':spacing,'raw_dsm':stats(dsm),'low_envelope':stats(lo),'median_envelope':stats(med),'filter_sensitivity':stats(delta),'raw_minus_low':stats(residual),
      'north_band_median':float(np.median(lo[:40])),'south_band_median':float(np.median(lo[-40:])),
      'west_band_median':float(np.median(lo[:,:40])),'east_band_median':float(np.median(lo[:,-40:])),
      'neighbor_grade_p99':float(np.percentile(np.abs(np.concatenate([diffx.ravel(),diffz.ravel()])),99)),
      'diagnostic_peaks':[{'row':int(i),'prominence_m':float(v)} for i,v in zip(peaks,prop['prominences'])],
      'warning':'Modern surface includes buildings and vegetation, filters are not verified DTM; no historical ridge identity or calibrated origin.'},lo,med,profile
