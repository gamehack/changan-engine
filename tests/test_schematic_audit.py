import pytest
from PIL import Image,ImageDraw
from changan_engine.schematic_audit import rectangular_components, longest_dark_run, iou, central_slots

def test_detect_closed_rectangle_not_open_shape():
    im=Image.new("L",(100,60),255);d=ImageDraw.Draw(im)
    d.rectangle((10,10,39,49),outline=0,width=2)
    d.line([(60,10),(89,10),(89,49),(60,49)],fill=0,width=2)
    b=rectangular_components(im,160,(2,2,98,58),10,10,30,.7)
    assert len(b)==1 and b[0]["bbox_px"]==[12,12,38,48]

def test_scale_longest_contiguous_run():
    im=Image.new("L",(50,20),255);d=ImageDraw.Draw(im)
    d.line((5,12,24,12),fill=0,width=1)
    d.line((30,12,35,12),fill=0,width=1)
    assert longest_dark_run(im,(0,10,50,15),160)=={"pixels":20,"start_x":5,"end_x_exclusive":25,"y":12}

def test_iou_and_empty():
    assert iou([0,0,10,10],[0,0,10,10])==1
    assert iou([0,0,10,10],[10,0,20,10])==0

def test_missing_and_fragments_not_merged():
    frames={160:[dict(bbox_px=[0,0,10,10]),dict(bbox_px=[12,0,18,10])],
            190:[dict(bbox_px=[0,0,10,10]),dict(bbox_px=[12,0,18,10]),dict(bbox_px=[0,20,18,30])],
            220:[dict(bbox_px=[0,0,10,10]),dict(bbox_px=[0,20,18,30])]}
    out=central_slots(frames,{"W1":(0,20)},[0,15,35])
    assert out[0]["status"]=="fragmented" and out[0]["rectangle_px"] is None
    assert out[1]["status"]=="missing_threshold" and out[1]["rectangle_px"] is None
    assert all(x["official_geometry"] is False for x in out)

def test_stable_slot_uses_middle_threshold_and_no_name_claim():
    frames={160:[dict(bbox_px=[2,2,20,20])],190:[dict(bbox_px=[2,2,20,20])],220:[dict(bbox_px=[3,2,20,20])]}
    r=central_slots(frames,{"E1":(0,22)},[0,22])[0]
    assert r["status"]=="stable_reference_interior" and r["rectangle_px"]==[2,2,20,20]
    assert r["name"] is None and r["official_geometry"] is False
