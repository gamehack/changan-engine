import sys,json
from pathlib import Path
sys.path.insert(0,'src')
from changan_engine.history import build_ledger
from changan_engine.ximing_study import SOURCES
p=Path('build/m10-2-20261229');d=json.loads(Path('build/m10-1-20261229/ledger/ledger.json').read_text(encoding='utf8'))
for key,title,year,access in [
 ('article','Li Siyang: metrology reconstruction of east courtyard of Ximing Temple (Wenwu 2025 no.3 pp.64-73)',2025,'public_fulltext'),
 ('publisher','Wenwu Press issue 2025 no.3 contents',2025,'public_metadata'),
 ('researcher','Nanjing University Li Siyang research profile and publication list',None,'public_fulltext'),
 ('excavation_abstract','CASS 1990 excavation report abstract, Ximing Temple',1990,'abstract')]:
 d['sources'].append(dict(id='S-M102-'+key.upper(),title=title,kind='research',publication_year=year,url=SOURCES[key],locator='Publication or research section',access=access,license='unverified',sha256=None,archive_ref=None,related_source_ids=[],note='Facts and numerical measurements only; source images and text excluded from assets.'))
for id,param,value,unit,note in [
 ('WARDW','reported_yankang_ward_ew_span',1020,'m','Prior archaeological surveys cited by Li'),
 ('WARDD','reported_yankang_ward_ns_span',540,'m','Prior archaeological surveys cited by Li'),
 ('QUARTER','reported_ward_location','southwestern quarter of Yankang ward','text','Relative extent, no absolute accepted registration'),
 ('EXC','reported_excavation_areas','7500; 7000; 696','m2','Three excavations 1985, 1992, 1993; areas only'),
 ('C1','reported_corridor_foundation_common_width',6.74,'m','Four categories, five segments including brick facing'),
 ('CW','reported_west_corridor_foundation_width',10.44,'m','Inclusive of brick facing'),
 ('CE','reported_east_north_corridor_foundation_width',12.5,'m','Inclusive brick facing'),
 ('AXES','reported_first_second_hall_axis_spacing',60.28,'m','Based on platform centers and same-period analogues'),
 ('CHI','inferred_construction_chi',294,'mm','Author inference, not a discovered measuring ruler'),
 ('HALLS','reported_eastern_hall_count',3,'count','Relics of three successive halls'),
 ('COURTS','reported_eastern_court_count',3,'count','Archaeological evidence for three entries'),
 ('PILLARS','column_positions','not preserved/insufficient','text','Above-ground column grid not recoverable from reported remains'),
 ('HALL2','width_of_hall_2','undetermined; combined with corridor platforms','text','Do not invent measured dimensions'),
 ('HALL3','depth_of_hall_3','undetermined; shares northern platform','text','Do not invent measured dimensions'),
]:
 d['claims'].append(dict(id='M102-'+id,subject='ximing_eastern_courtyard',parameter=param,value=value,unit=unit,grade='C',status='candidate',valid_from=None,valid_to=None,scope='reported_relative_or_qualitative_not_registered',uncertainty=None,evidence=[dict(source_id='S-M102-ARTICLE',locator='Section 2 or 5',basis='cited')],note=note))
print(build_ledger(d,p/'ledger'))
