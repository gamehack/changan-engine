from changan_engine.city_layout import draft_layout

def records():
    sizes={'E1':9,'E2':9,'W1':9,'W2':9,'E3':15,'W3':13,'E4':12,'W4':12,'E5':13,'W5':13}
    return [dict(id=f'{g}-{i:02}',group=g,sequence=i,kind='market' if g in ('E4','W4') and i==5 else 'ward',name=f'{g}-{i:02}',relation='west_of_previous' if g=='E3' and i==2 else ('first_from_north' if i==1 else 'next_south_text_order')) for g,n in sizes.items() for i in range(1,n+1)]

def test_all_records_once_no_overlap_and_unknown_origin():
    d=draft_layout(records())
    assert len(d['plots'])==114 and len({p['id'] for p in d['plots']})==114
    assert d['origin'] is None and d['historical_ready'] is False
    for a in d['plots']:
        x,z,X,Z=a['reservation']
        assert x<X and z<Z
        for b in d['plots']:
            if a is b:continue
            u,v,U,V=b['reservation']
            assert min(X,U)<=max(x,u) or min(Z,V)<=max(z,v)
    assert d['bounds']==[-4793,0,4908,8652]

def test_splits_markets_reservations_and_no_fabricated_footprints():
    d=draft_layout(records(),blocked={'W2-01','E1-03'})
    p={r['id']:r for r in d['plots']}
    assert p['W2-01']['footprint'] is None
    assert p['E1-03']['footprint'] is None
    assert p['E3-02']['reservation'][2] < p['E3-01']['reservation'][0]
    assert p['E3-04']['footprint'] is None
    assert p['E4-05']['row_span']==2
    assert p['E1-01']['reservation'][1]>3335
    assert p['E1-09']['reservation'][3]<8652

def test_reject_incomplete_data():
    import pytest
    with pytest.raises(ValueError):draft_layout(records()[:-1])
