"""Private, versioned spatial IR and GeoPackage. No historical publication route."""
from __future__ import annotations
import argparse, json, math, os, re, shutil, sqlite3, struct, tempfile
from collections import Counter
from pathlib import Path
from .history import (validate_ledger, build_ledger, strict_load, check, keys, identifier,
                      refs, text_field, year, enum, number)
from .geo import transform
from .incremental import canonical,digest

SCHEMA='changan-spatial-v1'
KINDS={'city','city_wall','gate','road','ward','market','palace','landmark','water','terrain','reference_extent'}
TYPES={'Point','LineString','Polygon','MultiPolygon','MultiLineString'}
FEATURE_KEYS='id kind name aliases valid_from valid_to geometry_status grade method source_crs geometry evidence claim_ids uncertainty_m note'.split()
CITY_KEYS='schema classification dataset_role epoch ledger_sha256 registration_sha256 origin_approved features relations'.split()

def _sha(s): return type(s) is str and re.fullmatch('[0-9a-f]{64}',s) is not None

def _point(value,src,dst):
    check(type(value) is list and len(value)==2 and all(number(x) for x in value),'Two finite XY coordinates required')
    return list(transform(*value,src,dst))

def _line(value,src,dst,ring=False):
    check(type(value) is list and len(value)>=(4 if ring else 2) and len(value)<=100000,'Invalid line length')
    if ring:check(value[0]==value[-1],'Polygon rings must be explicitly closed')
    return [_point(p,src,dst) for p in value]

def _poly(value,src,dst):
    check(type(value) is list and 1<=len(value)<=10000,'Invalid polygon rings')
    return [_line(r,src,dst,ring=True) for r in value]

def convert_geometry(geometry,src,dst):
    from shapely.geometry import shape,mapping
    from shapely import orient_polygons
    keys(geometry,['type','coordinates']); typ=geometry['type']; co=geometry['coordinates']
    check(enum(typ,TYPES),'Invalid geometry type')
    if typ=='Point': out=_point(co,src,dst)
    elif typ=='LineString':out=_line(co,src,dst)
    elif typ=='Polygon':out=_poly(co,src,dst)
    else:
        check(type(co) is list and 1<=len(co)<=10000,'Invalid multigeometry')
        fn=_poly if typ=='MultiPolygon' else _line
        out=[fn(p,src,dst) for p in co]
    g=shape({'type':typ,'coordinates':out})
    check(not g.is_empty and g.is_valid and g.is_simple,'Empty, invalid or self-intersecting geometry')
    if typ in ('Polygon','MultiPolygon'):check(g.area>0,'Zero area');g=orient_polygons(g,exterior_cw=False)
    if typ in ('LineString','MultiLineString'):check(g.length>0,'Zero length')
    # JSON lists, stable orientation, no CRS embedded in exchange geometry.
    return json.loads(json.dumps(mapping(g),allow_nan=False))

def detect_reference_rectangle(mask, roi):
    """Private reference QA: detect high-coverage axis-aligned strokes in a broad ROI.

    Returns pixel-center indices, not a surveyed boundary. Never infers a road width.
    """
    import numpy as np
    check(isinstance(mask,np.ndarray) and mask.ndim==2 and mask.dtype==np.bool_,'Boolean image mask required')
    check(type(roi) in (tuple,list) and len(roi)==4 and all(type(v) is int for v in roi),'Integer crop required')
    x0,y0,x1,y1=roi
    check(0<=x0<x1<=mask.shape[1] and 0<=y0<y1<=mask.shape[0] and min(x1-x0,y1-y0)>=20,'Invalid crop')
    m=mask[y0:y1,x0:x1];h,w=m.shape
    def edge(proj,side,denom):
        band=max(2,int(len(proj)*.20))
        lo,hi=(0,band) if side=='low' else (len(proj)-band,len(proj))
        peak=lo+int(np.argmax(proj[lo:hi]));val=float(proj[peak]);check(val/denom>=.55,'Missing high-coverage reference stroke')
        a=b=peak
        while a>lo and proj[a-1]>=.90*val:a-=1
        while b+1<hi and proj[b+1]>=.90*val:b+=1
        return (a+b)/2
    x1p=edge(m.sum(0),'low',h);x2p=edge(m.sum(0),'high',h);y1p=edge(m.sum(1),'low',w);y2p=edge(m.sum(1),'high',w)
    check(x2p-x1p>=10 and y2p-y1p>=10,'Collapsed rectangle')
    xa,xb,ya,yb=map(round,(x1p,x2p,y1p,y2p))
    cov=[float(m[ya:yb+1,max(0,x-2):min(w,x+3)].any(1).mean()) for x in (xa,xb)]
    cov.extend(float(m[max(0,y-2):min(h,y+3),xa:xb+1].any(0).mean()) for y in (ya,yb))
    check(min(cov)>=.75,'Discontinuous reference stroke')
    return {'pixel_edge_centers':[x0+x1p,y0+y1p,x0+x2p,y0+y2p],'edge_coverage':cov}

def _kind_ok(kind,typ):
    if kind in ('ward','market','palace','city','terrain','reference_extent'): return typ in ('Polygon','MultiPolygon')
    if kind in ('gate','landmark'):return typ=='Point' or kind=='gate' and typ in ('Polygon','MultiPolygon')
    return typ in ('LineString','MultiLineString','Polygon','MultiPolygon')

def prepare_city(ledger,city):
    audit=validate_ledger(ledger); keys(city,CITY_KEYS)
    check(city['schema']==SCHEMA and city['classification']=='PRIVATE_RESEARCH_ONLY','Private spatial schema only')
    check(enum(city['dataset_role'],{'historical_candidate','synthetic_only'}),'Invalid dataset role')
    check(type(city['epoch']) is int and city['epoch']==ledger['epoch'],'Epoch mismatch')
    check(city['ledger_sha256']==audit['ledger_sha256'],'Ledger digest mismatch')
    real=city['dataset_role']=='historical_candidate'
    check(_sha(city['registration_sha256']) if real else city['registration_sha256'] is None,'Registration reference required for historical candidates')
    check(city['origin_approved'] is False,'No approved world origin in M1.3')
    check(type(city['features']) is list and 0<len(city['features'])<=10000,'Invalid features')
    sources={s['id']:s for s in ledger['sources']}; claims={c['id']:c for c in ledger['claims']}
    normalized=[]; seen=set()
    for f in city['features']:
        keys(f,FEATURE_KEYS); fid=identifier(f['id']);check(fid not in seen,'Duplicate stable ID');seen.add(fid)
        check(enum(f['kind'],KINDS),'Invalid feature kind');text_field(f['name']);text_field(f['note'])
        aliases=f['aliases'];check(type(aliases) is list and len(aliases)<=200,'Invalid aliases');[text_field(x) for x in aliases];check(len(set(aliases))==len(aliases) and f['name'] not in aliases,'Duplicate alias')
        year(f['valid_from']);year(f['valid_to']);a,b=f['valid_from'],f['valid_to'];check(a is None or b is None or a<=b,'Invalid feature interval')
        check(a is None or a<=city['epoch'],'Feature begins after target epoch');check(b is None or b>=city['epoch'],'Feature ends before target epoch')
        st=f['geometry_status'];check(enum(st,{'reference','candidate','synthetic','unknown','conflict'}),'Unsupported geometry status')
        cids=refs(f['claim_ids']);check(all(c in claims for c in cids),'Unknown claim')
        evidence=f['evidence'];check(type(evidence) is list and 0<len(evidence)<=1000,'Missing evidence');eks=set()
        for v in evidence:
            keys(v,['source_id','locator']); sid=identifier(v['source_id']);check(sid in sources,'Unknown evidence source');text_field(v['locator']);ek=(sid,v['locator']);check(ek not in eks,'Duplicate source reference');eks.add(ek)
        for cid in cids:
            check(any(v['source_id'] in {x['source_id'] for x in evidence} for v in claims[cid]['evidence']),'Claim not linked to feature source')
        if f['uncertainty_m'] is not None:check(number(f['uncertainty_m']) and f['uncertainty_m']>=0,'Invalid uncertainty')
        g=None; exchange=None
        if st in ('unknown','conflict'):
            check(f['geometry'] is None and f['source_crs'] is None and f['grade'] is None and f['method']=='unlocated' and f['uncertainty_m'] is None,'Unlocated status must be null')
            if st=='conflict':check(any(claims[c]['status']=='conflict' for c in cids),'Conflict requires linked open claim')
        else:
            check(not any(claims[c]['status']=='conflict' for c in cids),'Conflicting facts cannot define positioned geometry')
            check((real and st in ('reference','candidate') and f['grade']=='C' and f['method'] in ('source_reference','derived_candidate')) or (not real and st=='synthetic' and f['grade']=='D' and f['method']=='synthetic'),'Geometry status, grade, method or dataset mismatch')
            check(type(f['source_crs']) is int and f['source_crs'] in (4326,3857,32649),'Explicit source CRS required')
            g=convert_geometry(f['geometry'],f['source_crs'],32649);check(_kind_ok(f['kind'],g['type']),'Geometry type incompatible with kind')
            exchange=convert_geometry(g,32649,4326)
        normalized.append({**f,'source_geometry':f['geometry'],'geometry':g,'exchange_geometry':exchange,'geometry_sha256':digest(canonical(g)) if g else None,'publishable':False})
    relations=city['relations'];check(type(relations) is list and len(relations)<=50000,'Invalid relation list'); rel_keys=set(); byid={f['id']:f for f in normalized}
    for r in relations:
        keys(r,['from_id','to_id','kind','source_id','locator']);a=identifier(r['from_id']);b=identifier(r['to_id']);sid=identifier(r['source_id']);text_field(r['locator'])
        check(a in byid and b in byid and a!=b and sid in sources,'Invalid relation endpoints/source')
        check(enum(r['kind'],{'reference_for','adjacent_candidate','part_of_candidate'}),'Invalid relation kind')
        check(sid in {x['source_id'] for x in byid[a]['evidence']} | {x['source_id'] for x in byid[b]['evidence']},'Relation source not linked')
        if r['kind']=='reference_for':check(byid[a]['geometry_status'] in ('reference','candidate') and byid[b]['geometry_status'] in ('unknown','conflict'),'Reference links cannot confirm history')
        else:check(byid[a]['geometry_status'] in ('reference','candidate') and byid[b]['geometry_status'] in ('reference','candidate'),'Candidate relation requires positioned references')
        rk=(a,b,r['kind'],sid,r['locator']);check(rk not in rel_keys,'Duplicate relation');rel_keys.add(rk)
    report={'schema':'changan-spatial-audit-v1','classification':'PRIVATE_RESEARCH_ONLY','dataset_role':city['dataset_role'],'epoch':city['epoch'],'ledger_sha256':audit['ledger_sha256'],'registration_sha256':city['registration_sha256'],'input_sha256':digest(canonical(city)),'feature_count':len(normalized),'geometry_count':sum(x['geometry'] is not None for x in normalized),'geometry_status':dict(sorted(Counter(x['geometry_status'] for x in normalized).items())),'kinds':dict(sorted(Counter(x['kind'] for x in normalized).items())),'relation_count':len(relations),'source_links':sum(len(x['evidence']) for x in normalized),'claim_links':sum(len(x['claim_ids']) for x in normalized),'origin_approved':False,'publishable_geometry':False}
    return normalized,report

def validate_city(ledger,city):return prepare_city(ledger,city)[1]

GPKG_DDL='''
PRAGMA application_id=1196444487;
PRAGMA user_version=10300;
CREATE TABLE gpkg_spatial_ref_sys(srs_name TEXT NOT NULL,srs_id INTEGER NOT NULL PRIMARY KEY,organization TEXT NOT NULL,organization_coordsys_id INTEGER NOT NULL,definition TEXT NOT NULL,description TEXT);
CREATE TABLE gpkg_contents(table_name TEXT NOT NULL PRIMARY KEY,data_type TEXT NOT NULL,identifier TEXT UNIQUE,description TEXT DEFAULT '',last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),min_x DOUBLE,min_y DOUBLE,max_x DOUBLE,max_y DOUBLE,srs_id INTEGER REFERENCES gpkg_spatial_ref_sys(srs_id));
CREATE TABLE gpkg_geometry_columns(table_name TEXT NOT NULL,column_name TEXT NOT NULL,geometry_type_name TEXT NOT NULL,srs_id INTEGER NOT NULL,z TINYINT NOT NULL,m TINYINT NOT NULL,PRIMARY KEY(table_name,column_name),UNIQUE(table_name),FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name),FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id));
CREATE TABLE city_features(fid INTEGER PRIMARY KEY AUTOINCREMENT,feature_id TEXT NOT NULL UNIQUE,kind TEXT NOT NULL,name TEXT NOT NULL,geometry_status TEXT NOT NULL,grade TEXT,method TEXT NOT NULL,valid_from INTEGER,valid_to INTEGER,uncertainty_m REAL,geometry_sha256 TEXT,geom GEOMETRY,data TEXT NOT NULL);
CREATE TABLE feature_sources(feature_id TEXT REFERENCES city_features(feature_id),source_id TEXT REFERENCES sources(id),locator TEXT NOT NULL,PRIMARY KEY(feature_id,source_id,locator));
CREATE TABLE feature_claims(feature_id TEXT REFERENCES city_features(feature_id),claim_id TEXT REFERENCES claims(id),PRIMARY KEY(feature_id,claim_id));
CREATE TABLE feature_aliases(feature_id TEXT REFERENCES city_features(feature_id),alias TEXT NOT NULL,PRIMARY KEY(feature_id,alias));
CREATE TABLE feature_relations(from_id TEXT REFERENCES city_features(feature_id),to_id TEXT REFERENCES city_features(feature_id),kind TEXT NOT NULL,source_id TEXT REFERENCES sources(id),locator TEXT NOT NULL,PRIMARY KEY(from_id,to_id,kind,source_id,locator));
CREATE TABLE spatial_metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE INDEX city_kind_status ON city_features(kind,geometry_status);
'''

def build_city(ledger,city,output,registration=None):
    from shapely.geometry import shape
    from shapely import to_wkb
    from pyproj import CRS
    rows,report=prepare_city(ledger,city)
    if city['dataset_role']=='historical_candidate':
        check(type(registration) is dict and digest(canonical(registration))==city['registration_sha256'],'Registration audit content missing or does not match digest')
        check(registration.get('historical_epoch_target')==city['epoch'] and registration.get('origin_approved') is False and registration.get('publishable_geometry') is False and registration.get('classification')=='PRIVATE_RESEARCH_UNQUALIFIED','Unqualified registration audit required')
    else:check(registration is None,'Synthetic fixture must not include actual registration')
    output=Path(output).resolve();check(not output.exists(),'Choose new output');output.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix='.'+output.name+'.incomplete-',dir=output.parent))
    build_ledger(ledger,stage/'evidence'); shutil.copyfile(stage/'evidence'/'ledger.sqlite',stage/'city.gpkg')
    ir={'schema':'changan-city-ir-v1','classification':'PRIVATE_RESEARCH_ONLY','epoch':city['epoch'],'crs':32649,'origin_approved':False,'dataset_role':city['dataset_role'],'relations':city['relations'],'features':[dict((k,v) for k,v in f.items() if k!='exchange_geometry') for f in rows]}
    exchange={'type':'FeatureCollection','features':[{'type':'Feature','id':f['id'],'geometry':f['exchange_geometry'],'properties':{'feature_id':f['id'],'name':f['name'],'kind':f['kind'],'geometry_status':f['geometry_status'],'grade':f['grade'],'publishable':False,'uncertainty_m':f['uncertainty_m'],'claim_ids':f['claim_ids'],'source_ids':sorted({v['source_id'] for v in f['evidence']})}} for f in rows]}
    for name,data in [('city-input.json',city),('city-ir.json',ir),('city.geojson',exchange),('audit.json',report)]: (stage/name).write_bytes(canonical(data)+b'\n')
    if registration is not None:(stage/'registration-audit.json').write_bytes(canonical(registration)+b'\n')
    db=sqlite3.connect(stage/'city.gpkg')
    try:
        db.execute('PRAGMA foreign_keys=ON');db.executescript(GPKG_DDL)
        db.executemany('INSERT INTO gpkg_spatial_ref_sys VALUES(?,?,?,?,?,?)', [('Undefined Cartesian',-1,'NONE',-1,'undefined','undefined'),('Undefined Geographic',0,'NONE',0,'undefined','undefined'),('WGS 84',4326,'EPSG',4326,CRS.from_epsg(4326).to_wkt('WKT1_GDAL'),'longitude latitude'),('WGS 84 / UTM zone 49N',32649,'EPSG',32649,CRS.from_epsg(32649).to_wkt('WKT1_GDAL'),'metres')])
        gs=[shape(f['geometry']) for f in rows if f['geometry'] is not None]; bounds=[min(g.bounds[0] for g in gs),min(g.bounds[1] for g in gs),max(g.bounds[2] for g in gs),max(g.bounds[3] for g in gs)] if gs else [None]*4
        db.execute('INSERT INTO gpkg_contents(table_name,data_type,identifier,description,min_x,min_y,max_x,max_y,srs_id) VALUES(?,?,?,?,?,?,?,?,?)',('city_features','features','Private city candidate inventory','Unqualified private research, no publication',*bounds,32649));db.execute('INSERT INTO gpkg_geometry_columns VALUES(?,?,?,?,?,?)',('city_features','geom','GEOMETRY',32649,0,0))
        for f in rows:
            geom=b'GP\x00\x01'+struct.pack('<i',32649)+to_wkb(shape(f['geometry']),byte_order=1,output_dimension=2) if f['geometry'] is not None else None
            db.execute('INSERT INTO city_features(feature_id,kind,name,geometry_status,grade,method,valid_from,valid_to,uncertainty_m,geometry_sha256,geom,data) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(f['id'],f['kind'],f['name'],f['geometry_status'],f['grade'],f['method'],f['valid_from'],f['valid_to'],f['uncertainty_m'],f['geometry_sha256'],geom,canonical(f).decode('utf8')))
            db.executemany('INSERT INTO feature_sources VALUES(?,?,?)',[(f['id'],x['source_id'],x['locator']) for x in f['evidence']]);db.executemany('INSERT INTO feature_claims VALUES(?,?)',[(f['id'],c) for c in f['claim_ids']]);db.executemany('INSERT INTO feature_aliases VALUES(?,?)',[(f['id'],x) for x in f['aliases']])
        db.executemany('INSERT INTO feature_relations VALUES(?,?,?,?,?)',[(r['from_id'],r['to_id'],r['kind'],r['source_id'],r['locator']) for r in city['relations']])
        db.executemany('INSERT INTO spatial_metadata VALUES(?,?)', [(k,canonical(v).decode('utf8')) for k,v in report.items()]);db.commit()
        check(db.execute('PRAGMA integrity_check').fetchone()==('ok',) and not db.execute('PRAGMA foreign_key_check').fetchall(),'Spatial DB integrity failure')
    finally:db.close()
    check(not output.exists(),'Output appeared');os.rename(stage,output);return report

def main():
    p=argparse.ArgumentParser(description='Private city candidate database only');p.add_argument('--ledger',required=True,type=Path);p.add_argument('--input',required=True,type=Path);p.add_argument('--registration',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    print(json.dumps(build_city(strict_load(a.ledger),strict_load(a.input),a.output,strict_load(a.registration) if a.registration else None),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
