"""Explicit CRS and private-research registration gates; never certify historical truth."""
from dataclasses import dataclass
from functools import lru_cache
import math

CRS = {4326, 3857, 32649}


def _finite(*values):
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in values):
        raise ValueError('finite numeric coordinates required')


@lru_cache(maxsize=9)
def _transformer(src, dst):
    from pyproj import Transformer
    return Transformer.from_crs(src, dst, always_xy=True)


def transform(x, y, src, dst):
    """Longitude first; explicit WGS84 chain only; UTM zone 49N bounds."""
    _finite(x, y)
    if type(src) is not int or type(dst) is not int or src not in CRS or dst not in CRS:
        raise ValueError('explicit supported EPSG code required')
    if src == 4326 and not (-180 <= x <= 180 and -90 <= y <= 90):
        raise ValueError('invalid longitude/latitude')
    if src == 3857 and (abs(x) > 20037508.343 or abs(y) > 20037508.343):
        raise ValueError('invalid Web Mercator coordinate')
    if src == 32649 and not (100000 <= x <= 900000 and 0 <= y <= 9400000):
        raise ValueError('invalid north-zone UTM coordinate')
    if 32649 in (src, dst):
        lon, lat = (x,y) if src == 4326 else _transformer(src,4326).transform(x,y,errcheck=True)
        if not (108-1e-8 <= lon <= 114+1e-8 and -1e-8 <= lat <= 84+1e-8):
            raise ValueError('outside UTM zone 49N')
    if dst == 3857 and src == 4326 and abs(y)>85.05112878:
        raise ValueError('outside Web Mercator domain')
    a,b = _transformer(src,dst).transform(x,y,errcheck=True)
    _finite(a,b)
    return a,b


@dataclass(frozen=True)
class RasterBounds:
    west: float
    south: float
    east: float
    north: float
    width: int
    height: int
    crs: int

    def __post_init__(self):
        _finite(self.west,self.south,self.east,self.north)
        if (not 108 <= self.west < self.east <= 114 or not 0 <= self.south < self.north <= 84
            or type(self.width) is not int or type(self.height) is not int or min(self.width,self.height)<=0
            or self.crs not in (4326,3857)):
            raise ValueError('invalid oriented raster bounds/size/CRS')

    @property
    def geotransform(self):
        l,t=transform(self.west,self.north,4326,self.crs)
        r,b=transform(self.east,self.south,4326,self.crs)
        return l,(r-l)/self.width,0.,t,0.,(b-t)/self.height

    def pixel_to_xy(self,col,row):
        _finite(col,row)
        if not 0<=col<=self.width or not 0<=row<=self.height:
            raise ValueError('outside raster')
        l,dx,_,t,_,dy=self.geotransform
        return l+col*dx,t+row*dy

    def xy_to_pixel(self,x,y):
        _finite(x,y)
        l,dx,_,t,_,dy=self.geotransform
        return (x-l)/dx,(y-t)/dy


@dataclass(frozen=True)
class Frame:
    """A candidate integer horizontal origin; does not assert registration acceptance."""
    e0: int
    n0: int

    def __post_init__(self):
        if type(self.e0) is not int or type(self.n0) is not int:
            raise ValueError('integer UTM origin required')
        transform(self.e0,self.n0,32649,4326)

    def to_block(self,e,n):
        _finite(e,n)
        def quantize(v): return math.floor(v+.5) if v>=0 else math.ceil(v-.5)
        return quantize(e-self.e0),quantize(self.n0-n)

    def to_utm(self,x,z):
        if type(x) is not int or type(z) is not int:
            raise ValueError('integer block coordinates required')
        return self.e0+x,self.n0-z


def chunk_region(block):
    if type(block) is not int: raise ValueError('integer block required')
    return block//16,block//512


@dataclass(frozen=True)
class Control:
    name: str
    role: str
    family: str
    e: float
    n: float
    ref_e: float
    ref_n: float
    qualified: bool

    def __post_init__(self):
        if not self.name or not self.family or self.role not in ('fit','holdout') or type(self.qualified) is not bool:
            raise ValueError('named control, source lineage and role required')
        _finite(self.e,self.n,self.ref_e,self.ref_n)

    @property
    def error_m(self): return math.hypot(self.e-self.ref_e,self.n-self.ref_n)


def evaluate(controls, bounds):
    """Gate physically distributed independent, qualified points (not pixel-fit residuals alone)."""
    w,s,e,n=bounds
    _finite(w,s,e,n)
    if not w<e or not s<n: raise ValueError('invalid projected bounds')
    if len({c.name for c in controls}) != len(controls): raise ValueError('duplicate control')
    fit=[c for c in controls if c.role=='fit' and c.qualified]
    all_fit_families={c.family for c in controls if c.role=='fit'}
    hold=[c for c in controls if c.role=='holdout' and c.qualified and c.family not in all_fit_families]
    def metrics(group):
        errors=[c.error_m for c in group]
        return (math.sqrt(sum(x*x for x in errors)/len(errors)),max(errors)) if errors else (None,None)
    def spread(group):
        if not group: return (0.,0.)
        return ((max(c.e for c in group)-min(c.e for c in group))/(e-w),
                (max(c.n for c in group)-min(c.n for c in group))/(n-s))
    def distributed_2d(group):
        if len(group)<3: return False
        points=[((c.e-w)/(e-w),(c.n-s)/(n-s)) for c in group]
        x,y=points[0]
        a,b=max(points,key=lambda p: math.dist(p,(x,y)))
        # Normalized twice-triangle area; reject collinear or nearly collinear evidence.
        return max(abs((a-x)*(q-y)-(b-y)*(p-x)) for p,q in points)>=.02
    fit_rmse,fit_max=metrics(fit); hold_rmse,hold_max=metrics(hold)
    spread_fit=spread(fit); spread_hold=spread(hold)
    reasons=[]
    if len(fit)<6: reasons.append('fewer_than_six_qualified_fit')
    if len(hold)<3: reasons.append('fewer_than_three_independent_holdout')
    if min(spread_fit)<.5: reasons.append('fit_insufficient_spread')
    if min(spread_hold)<.5: reasons.append('holdout_insufficient_spread')
    if not distributed_2d(fit): reasons.append('fit_degenerate_geometry')
    if not distributed_2d(hold): reasons.append('holdout_degenerate_geometry')
    if len({(c.ref_e,c.ref_n) for c in fit+hold}) != len(fit+hold): reasons.append('duplicate_reference_coordinate')
    if any(c.e<w or c.e>e or c.n<s or c.n>n for c in fit+hold): reasons.append('control_outside_extent')
    if len({(c.e,c.n) for c in fit+hold}) != len(fit+hold): reasons.append('duplicate_spatial_control')
    if fit_rmse is None or fit_rmse>20 or fit_max>40: reasons.append('fit_error_unqualified')
    if hold_rmse is None or hold_rmse>20 or hold_max>40: reasons.append('holdout_error_unqualified')
    return dict(eligible=not reasons, reasons=reasons, fit_count=len(fit), holdout_count=len(hold), fit_rmse_m=fit_rmse,fit_max_m=fit_max,holdout_rmse_m=hold_rmse,holdout_max_m=hold_max,fit_spread=spread_fit,holdout_spread=spread_hold)
