from changan_engine.pagoda_study import plan,region,tower_metadata
from changan_engine.composition import PALETTE
def test_distinct_phases_and_model_counts():
 p=plan();assert p['great']['epoch_storeys'] is None and p['small']['historic_height'] is None
 assert [len(tower_metadata(m)['bands']) for m in p['models']]==[7,10,15]
 a=region(p,0,0)
 for m in p['models']:
  x,z=m['center'];met=tower_metadata(m)
  assert a[met['top_y'],z,x]!=0 and not a[met['top_y']+1:,z,x].any()
  assert a[m['plinth']+1,z+m['base']//2,x]==PALETTE.index('minecraft:air')
