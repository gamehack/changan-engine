from changan_engine.east_resection import audit
def test_grid_incompatibility():
    def p(i,r):return {'id':i,'reservation':r}
    d={'plots':[p('E5-04',[3775,2522,4888,3316]),p('E5-03',[3775,1688,4888,2482]),p('E4-04',[2623,2522,3735,3316]),p('E4-03',[2623,1688,3735,2482]),p('E4-05',[2623,3356,3735,4497]),p('E5-05',[3775,3356,4888,3906])]}
    a,*_=audit(d)
    assert a['origins_tested']>0 and a['zero_diagonal_overlap']==0
    assert a['area_excess']>0 and not a['historical_ready']
