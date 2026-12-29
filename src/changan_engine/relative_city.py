"""Audit source-relative measurements and textual relationships, never a world map."""
from decimal import Decimal, InvalidOperation
import math

def _mm(value):
    if isinstance(value,bool) or not isinstance(value,(int,float,Decimal)):
        raise ValueError("numeric metric length required")
    try:
        scaled=Decimal(str(value))*1000
        if not scaled.is_finite() or scaled<=0 or scaled!=scaled.to_integral_value():
            raise ValueError("positive finite millimetre precision required")
        return int(scaled)
    except InvalidOperation as exc:
        raise ValueError("invalid metric length") from exc

def transect(profile_id,axis,labels,lengths_m,zero_index,reported_total_m,evidence):
    """One-dimensional separate source frame; do not force closure or link X/Y."""
    if (not isinstance(profile_id,str) or not profile_id or axis not in {"x","south"}
        or not isinstance(evidence,str) or not evidence
        or len(labels)!=len(lengths_m)+1 or len(labels)<2
        or any(not isinstance(x,str) or not x for x in labels)
        or len(set(labels))!=len(labels) or type(zero_index) is not int
        or not 0<=zero_index<len(labels)):
        raise ValueError("invalid transect")
    lengths=[_mm(v) for v in lengths_m]
    reported=_mm(reported_total_m)
    pos=[0]
    for length in lengths:pos.append(pos[-1]+length)
    offset=pos[zero_index]
    return dict(profile_id=profile_id,axis=axis,labels=list(labels),positions_mm=[x-offset for x in pos],
                segments_mm=lengths,relative_zero=labels[zero_index],segment_total_mm=pos[-1],
                reported_total_mm=reported,closure_delta_mm=pos[-1]-reported,evidence=evidence,
                origin=None,crs=None,publishable_geometry=False)

def text_edges(rows):
    """Record literal enumeration. No neighbors, no invented metric distances."""
    previous={}
    seen=set()
    edges=[]
    for r in rows:
        key=r["group"]; seq=r["sequence"]; ident=r["id"]; rel=r["relation"]; source=r["source_url"]
        if ident in seen or not source or type(seq) is not int or seq<1:
            raise ValueError("invalid indexed feature")
        seen.add(ident)
        if key not in previous:
            if seq!=1 or rel!="first_from_north":raise ValueError("invalid group start")
        else:
            last=previous[key]
            if seq!=last["sequence"]+1 or rel not in {"west_of_previous","next_south_text_order"}:
                raise ValueError("invalid group sequence")
            edges.append({"from":ident,"to":last["id"],"relation":rel,"evidence":source,
                          "geometric_adjacency":None,"distance_mm":None,"status":"text_only"})
        previous[key]=r
    return edges

def local_constraints(nodes,relations):
    """Keep explicit source-reported local relationships separate from text order."""
    if len(nodes)!=len(set(nodes)):raise ValueError("duplicate feature")
    known=set(nodes)
    result=[]
    seen=set()
    for r in relations:
        if (set(r)!={"subject","object","relation","evidence","value","unit"} or
            r["subject"] not in known or r["object"] not in known or
            r["subject"]==r["object"] or not r["evidence"] or not r["relation"]):
            raise ValueError("invalid relation")
        k=(r["subject"],r["object"],r["relation"],r["evidence"])
        if k in seen:raise ValueError("duplicate relation")
        seen.add(k)
        if (r["value"] is None)!=(r["unit"] is None):raise ValueError("value/unit mismatch")
        if r["value"] is not None and (isinstance(r["value"],bool) or not isinstance(r["value"],(int,float,str)) or (isinstance(r["value"],float) and not math.isfinite(r["value"]))):
            raise ValueError("invalid relation value")
        result.append({**r,"geometry":None,"status":"candidate","epoch_accepted":False})
    return result

