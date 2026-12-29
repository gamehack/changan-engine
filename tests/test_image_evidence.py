import pytest
from PIL import Image
from changan_engine.image_evidence import red_label_box, axis_scale_interval, relative_x_interval, equal_spacing_fit

def test_red_label_is_annotation_not_physical_footprint():
    im=Image.new("RGB",(20,10),(200,180,160))
    for x in range(4,8):
        for y in range(2,5):im.putpixel((x,y),(220,30,35))
    im.putpixel((15,4),(220,30,35))
    result=red_label_box(im,(0,0,10,10))
    assert result["bbox_px"]==[4,2,8,5]
    assert result["center_px"]==[6.0,3.5] and result["pixel_count"]==12
    assert result["physical_geometry"] is None

def test_empty_annotation_rejected():
    im=Image.new("RGB",(10,10),"white")
    with pytest.raises(ValueError):red_label_box(im,(0,0,10,10))
    with pytest.raises(ValueError):red_label_box(im,(-1,0,10,10))

def test_scale_interval_preserves_anchor_uncertainty():
    s=axis_scale_interval((290,305),(746,762),63.5)
    assert s["min_m_per_px"]==pytest.approx(63.5/472)
    assert s["max_m_per_px"]==pytest.approx(63.5/441)
    assert s["independent_scale_checks"]==0 and not s["publishable_geometry"]
    x=relative_x_interval((550,560),(290,305),s)
    assert x==pytest.approx([245*63.5/472,270*63.5/441])
    x=relative_x_interval((30,40),(290,305),s)
    assert x==pytest.approx([-275*63.5/441,-250*63.5/472])

def test_invalid_anchor_rejected():
    with pytest.raises(ValueError):axis_scale_interval((10,20),(18,30),63.5)
    with pytest.raises(ValueError):axis_scale_interval((10,20),(30,40),float("nan"))

def test_fit_is_label_spacing_not_bridge_measurement():
    f=equal_spacing_fit([10,20,31,40,50])
    assert f["spacing_px"]==pytest.approx(10)
    assert f["max_residual_px"]==pytest.approx(.8)
    assert f["physical_spacing"] is None
    with pytest.raises(ValueError):equal_spacing_fit([10,20,19,40,50])
