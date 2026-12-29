"""Diagnostic two-point map similarity, never an approved georegistration."""
import math

def _pair(p,raster=False):
    if len(p)!=2 or any(type(v) not in (float,int) or not math.isfinite(v) for v in p):
        raise ValueError("finite point required")
    return complex(p[0],-p[1] if raster else p[1])

def fit_reference_pair(pixels,references):
    if len(pixels)!=2 or len(references)!=2:raise ValueError("two diagnostic anchors required")
    a,b=(_pair(x,True) for x in pixels);u,v=(_pair(x) for x in references)
    if a==b or u==v:raise ValueError("distinct control pair required")
    m=(v-u)/(b-a);offset=u-m*a
    return {"scale_m_per_px":abs(m),"rotation_deg":math.degrees(math.atan2(m.imag,m.real)),
            "multiplier":[m.real,m.imag],"offset":[offset.real,offset.imag],
            "qualified":False,"independent_holdout_count":0,"classification":"reference_diagnostic_only"}

def project_reference(f,pixel):
    z=complex(*f["multiplier"])*_pair(pixel,True)+complex(*f["offset"])
    return [z.real,z.imag]

def compare_reference(f,checks):
    out=[]
    for r in checks:
        projected=project_reference(f,r["pixel"]);ref=_pair(r["reference_utm"])
        dx=projected[0]-ref.real;dy=projected[1]-ref.imag
        out.append({**r,"diagnostic_utm":projected,"delta_e_m":dx,"delta_n_m":dy,
                    "distance_m":math.hypot(dx,dy),"qualified":False})
    return out
