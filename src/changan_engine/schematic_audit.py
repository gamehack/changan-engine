"""Reference schematic diagnostics. Closed white interiors are not surveyed wards."""
import itertools

def rectangular_components(image,threshold,window,min_w,min_h,min_area,min_fill):
    import numpy as np
    from scipy import ndimage
    w,h=image.size;a,b,c,d=window
    if not (0<=a<c<=w and 0<=b<d<=h and 0<threshold<255 and
            min_w>0 and min_h>0 and min_area>0 and 0<min_fill<=1):
        raise ValueError("invalid reference extraction parameters")
    dark=np.asarray(image.convert("L"))<threshold
    dark=ndimage.binary_closing(dark,structure=np.ones((3,3),bool))
    labels,_=ndimage.label(~dark)
    result=[]
    for i,sl in enumerate(ndimage.find_objects(labels),1):
        if sl is None:continue
        ys,xs=sl;x,y,X,Y=xs.start,ys.start,xs.stop,ys.stop
        width,height=X-x,Y-y
        if not(a<x<X<c and b<y<Y<d and width>=min_w and height>=min_h):continue
        area=int((labels[sl]==i).sum())
        fill=area/(width*height)
        if area>=min_area and fill>=min_fill:
            result.append(dict(bbox_px=[x,y,X,Y],pixel_area=area,fill_ratio=fill,official_geometry=False))
    return sorted(result,key=lambda r:(r["bbox_px"][1],r["bbox_px"][0]))

def longest_dark_run(image,window,threshold):
    w,h=image.size;a,b,c,d=window
    if not(0<=a<c<=w and 0<=b<d<=h and 0<threshold<255):raise ValueError("invalid scale window")
    p=image.convert("L").load();best=None
    for y in range(b,d):
        x=a
        for dark,g in itertools.groupby([p[x,y]<threshold for x in range(a,c)]):
            count=len(list(g))
            if dark and (best is None or count>best["pixels"]):
                best={"pixels":count,"start_x":x,"end_x_exclusive":x+count,"y":y}
            x+=count
    if best is None:raise ValueError("no bar in window")
    return best

def iou(a,b):
    x,y,X,Y=a;xx,yy,XX,YY=b
    if not(x<X and y<Y and xx<XX and yy<YY):raise ValueError("invalid rectangle")
    inter=max(0,min(X,XX)-max(x,xx))*max(0,min(Y,YY)-max(y,yy))
    return inter/((X-x)*(Y-y)+(XX-xx)*(YY-yy)-inter)

def central_slots(frames,columns,row_edges):
    """Reference columns and row bands are supplied, not interpreted as city grid."""
    if set(frames)!={160,190,220} or len(row_edges)<2 or any(x>=y for x,y in zip(row_edges,row_edges[1:])):raise ValueError("invalid reference bands")
    if any(lo>=hi for lo,hi in columns.values()):raise ValueError("invalid columns")
    rows=[]
    for group,(lo,hi) in columns.items():
        for i,(top,bottom) in enumerate(zip(row_edges,row_edges[1:]),1):
            found={}
            for threshold,boxes in frames.items():
                found[threshold]=[]
                for x in boxes:
                    a,b,c,d=x["bbox_px"];cx=(a+c)/2;cy=(b+d)/2
                    if lo<=cx<hi and top<=cy<bottom:found[threshold].append(x["bbox_px"])
            n=[len(found[t]) for t in (160,190,220)]
            rect=None;min_iou=None
            if max(n)>1:state="fragmented"
            elif min(n)==0:state="missing_threshold"
            else:
                mid=found[190][0];min_iou=min(iou(mid,found[t][0]) for t in (160,220))
                if min_iou>=.90:state="stable_reference_interior";rect=mid
                else:state="threshold_disagreement"
            rows.append(dict(id=f"{group}-{i:02}",name=None,group=group,sequence=i,status=state,
                             counts=n,threshold_boxes=found,min_bbox_iou=min_iou,rectangle_px=rect,
                             official_geometry=False,absolute_coordinate=None))
    return rows
