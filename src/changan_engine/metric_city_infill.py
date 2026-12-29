"""Region-wise union of independent private residential infill reservations."""
from collections import defaultdict
import numpy as np
from .metric_surface import surface_region,_validated
from .metric_ward import ward_plan,ward_regions,render_ward_region

def city_plans(d):
    _validated(d);result=[]
    for p in d["plots"]:
        if p["kind"]!="ward" or p["withheld"] or not p["footprint"]:continue
        result.append({**ward_plan(d,p["id"]),"kind":"ward"})
    return result

def region_index(plans):
    m=defaultdict(list)
    if len({p["id"] for p in plans})!=len(plans):raise ValueError("Duplicate ward")
    for p in plans:
        for r in ward_regions(p):m[r].append(p)
    return dict(m)

def render_city_region(d,plans,rx,rz):
    ox,oz=rx*512,rz*512
    a=np.zeros((32,512,512),dtype=np.uint8);a[0]=surface_region(d,rx,rz)
    occupied=np.zeros((512,512),bool)
    for p in plans:
        x,z,X,Z=p["bounds"];u,v,U,V=max(0,x-ox),max(0,z-oz),min(512,X-ox),min(512,Z-oz)
        if u>=U or v>=V:raise ValueError("Nonintersecting plan")
        if occupied[v:V,u:U].any():raise ValueError("Overlapping reservations")
        occupied[v:V,u:U]=True
        patch=render_ward_region(d,p,rx,rz)
        a[:,v:V,u:U]=patch[:,v:V,u:U]
    return a
