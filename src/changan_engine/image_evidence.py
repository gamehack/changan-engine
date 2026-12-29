"""Read labelled orthophoto evidence without asserting surveyed geometry."""
import math

def red_label_box(image,window):
    """Find red annotation pixels, not foundations; window is half open."""
    w,h=image.size
    if len(window)!=4 or any(type(x) is not int for x in window):
        raise ValueError("invalid window")
    a,b,c,d=window
    if not (0<=a<c<=w and 0<=b<d<=h):raise ValueError("outside image")
    rgb=image.convert("RGB"); pixels=rgb.load()
    hits=[]
    for y in range(b,d):
        for x in range(a,c):
            r,g,bl=pixels[x,y]
            if r>=115 and r-g>=35 and r-bl>=28 and g<=.79*r:
                hits.append((x,y))
    if not hits:raise ValueError("no red annotation")
    x0=min(x for x,y in hits);x1=max(x for x,y in hits)+1
    y0=min(y for x,y in hits);y1=max(y for x,y in hits)+1
    return {"bbox_px":[x0,y0,x1,y1],"center_px":[(x0+x1)/2,(y0+y1)/2],
            "pixel_count":len(hits),"window_px":list(window),"physical_geometry":None}

def _finite(v):
    return type(v) in (int,float) and math.isfinite(v)

def _band(b):
    if len(b)!=2 or not all(_finite(v) for v in b) or b[0]>b[1]:raise ValueError("invalid band")
    return b

def axis_scale_interval(axis_band,edge_band,reported_span_m):
    a,b=_band(axis_band); c,d=_band(edge_band)
    if c<=b or not _finite(reported_span_m) or reported_span_m<=0:
        raise ValueError("invalid anchor")
    return {"min_m_per_px":reported_span_m/(d-a),"max_m_per_px":reported_span_m/(c-b),
            "axis_band_px":[a,b],"edge_band_px":[c,d],"reported_span_m":reported_span_m,
            "independent_scale_checks":0,"publishable_geometry":False,
            "classification":"conditional_x_scale_only"}

def relative_x_interval(label_band,axis_band,scale):
    a,b=_band(label_band);c,d=_band(axis_band)
    s,t=_band([scale["min_m_per_px"],scale["max_m_per_px"]])
    if s<=0:raise ValueError("invalid scale")
    values=[x*y for x in (a-d,b-c) for y in (s,t)]
    return [min(values),max(values)]

def equal_spacing_fit(label_x):
    if len(label_x)!=5 or not all(_finite(v) for v in label_x) or any(a>=b for a,b in zip(label_x,label_x[1:])):
        raise ValueError("five ordered annotation centers required")
    k=(-2,-1,0,1,2)
    mean=sum(label_x)/5; spacing=sum(i*x for i,x in zip(k,label_x))/10
    residual=[x-(mean+i*spacing) for i,x in zip(k,label_x)]
    return {"spacing_px":spacing,"intercept_px":mean,"residual_px":residual,
            "max_residual_px":max(abs(x) for x in residual),"physical_spacing":None,
            "classification":"annotation_consistency_only"}
