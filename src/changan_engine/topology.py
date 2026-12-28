"""M1.4: planar topology audit, coverage and counting — no historical promotion."""
from __future__ import annotations
import argparse,json,math,os,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from .history import check, number, strict_load
from .spatial import prepare_city
from .incremental import canonical,digest

EPS=1e-6
PEERS={'ward','market','palace'}
AREA_SAMPLE={'city','ward','market','palace'}


def _parts(geom,types):
    if geom.is_empty:return []
    if geom.geom_type in types:return [geom]
    if hasattr(geom,'geoms'):return [p for g in geom.geoms for p in _parts(g,types)]
    return []


def _graph(lines):
    from shapely import union_all
    # GEOS nodes real intersections; no proximity snapping or gap healing.
    pieces=_parts(union_all(lines),{'LineString','LinearRing'}) if lines else []
    adj=defaultdict(set); edges=set()
    for segment in pieces:
        for a,b in zip(segment.coords,list(segment.coords)[1:]):
            a,b=tuple(a),tuple(b)
            if a==b:continue
            edge=tuple(sorted((a,b))); edges.add(edge);adj[a].add(b);adj[b].add(a)
    seen=set();components=[]
    for v in sorted(adj):
        if v in seen:continue
        todo=[v];seen.add(v);group=[]
        while todo:
            n=todo.pop();group.append(n)
            for x in adj[n]:
                if x not in seen:seen.add(x);todo.append(x)
        components.append(len(group))
    return {'centerline_parts':len(lines),'nodes':len(adj),'edges':len(edges),'components':len(components),'component_node_counts':sorted(components,reverse=True),'network_length_m':sum(math.dist(*e) for e in edges)}


def audit_topology(ledger,city,extent,registration=None,gate_tolerance_m=1.0):
    from shapely.geometry import shape,box,mapping
    from shapely import union_all,line_merge,STRtree
    rows,spatial=prepare_city(ledger,city); real=city['dataset_role']=='historical_candidate'
    check(type(extent) in (tuple,list) and len(extent)==4 and all(number(x) for x in extent),'Explicit projected research extent required')
    x0,y0,x1,y1=extent;check(x0<x1 and y0<y1,'Invalid research extent')
    check(number(gate_tolerance_m) and 0<=gate_tolerance_m<=20,'Invalid explicit gate tolerance')
    if real:
        check(type(registration) is dict and digest(canonical(registration))==city['registration_sha256'],'Registration audit digest mismatch')
        check(registration.get('classification')=='PRIVATE_RESEARCH_UNQUALIFIED' and registration.get('origin_approved') is False and registration.get('publishable_geometry') is False and registration.get('historical_epoch_target')==city['epoch'],'Private unqualified registration audit required')
        check(list(extent)==registration.get('utm_raster',{}).get('extent_m'),'Research coverage must use registered candidate window')
    else:check(registration is None,'Synthetic audit cannot use real registration')
    window=box(*extent); byid={f['id']:f for f in rows}; placed={f['id']:shape(f['geometry']) for f in rows if f['geometry'] is not None}; ids=sorted(placed); bykind=defaultdict(list)
    for fid in ids:bykind[byid[fid]['kind']].append(fid)
    issues=[]; diagnostics=[]
    def issue(rule,ids=(),**detail):issues.append({'rule':rule,'feature_ids':sorted(ids),'severity':'reference_diagnostic' if real else 'synthetic_error','detail':detail})
    for fid,g in placed.items():
        if not window.buffer(EPS).covers(g):issue('geometry_outside_window',[fid],outside_area_m2=g.difference(window).area,outside_length_m=g.difference(window).length)
    # Duplicate layout geometry is a diagnostic; coincident modern landmarks may be intentional source comparisons.
    for kind,group in sorted(bykind.items()):
        if kind not in ('city_wall','gate','road','ward','palace','market'):continue
        geoms=[placed[f] for f in group]; stree=STRtree(geoms)
        for i,fid in enumerate(group):
            for j in sorted(int(x) for x in stree.query(geoms[i],predicate='intersects') if x>i):
                if geoms[i].equals(geoms[j]):issue('duplicate_positioned_geometry',[fid,group[j]])
    # Explicit candidate parent+child rules. No inferred hierarchy.
    parents=defaultdict(set)
    for r in city['relations']:
        if r['kind']=='part_of_candidate':parents[r['from_id']].add(r['to_id'])
    for a, ps in sorted(parents.items()):
        for b in sorted(ps):
            if not placed[b].buffer(EPS).covers(placed[a]):issue('candidate_parent_not_containing_child',[a,b])
    for a in sorted(parents):
        todo=list(parents[a]);seen=set()
        while todo:
            b=todo.pop()
            if b==a:issue('candidate_parent_cycle',[a]);break
            if b in seen:continue
            seen.add(b);todo.extend(parents.get(b,()))
    def explicit_contained(a,b):
        # Only direct, geometry-verified declared containment exempts peer overlap.
        return b in parents.get(a,set()) and placed[b].covers(placed[a]) or a in parents.get(b,set()) and placed[a].covers(placed[b])
    peers=sorted(fid for fid in ids if byid[fid]['kind'] in PEERS); peer_g=[placed[f] for f in peers]; tree=STRtree(peer_g) if peers else None
    overlap_area=0.;overlap_pairs=0
    if tree:
        for i,a in enumerate(peers):
            for j in sorted(int(x) for x in tree.query(peer_g[i],predicate='intersects') if x>i):
                b=peers[j];area=peer_g[i].intersection(peer_g[j]).area
                if area>EPS and not explicit_contained(a,b):issue('peer_area_overlap',[a,b],area_m2=area);overlap_area+=area;overlap_pairs+=1
    roads=bykind['road']; lines=[]; polygon_roads=[]
    for fid in roads:
        r=placed[fid]
        if r.geom_type in ('Polygon','MultiPolygon'):polygon_roads.append(fid)
        else:lines.extend(_parts(r,{'LineString','LinearRing'}))
        # Touching a ward boundary is allowed; a road inside a footprint is not.
        if tree:
            for j in sorted(int(x) for x in tree.query(r,predicate='intersects')):
                p=peer_g[j]; inter=r.intersection(p)
                if r.geom_type in ('Polygon','MultiPolygon'):
                    if inter.area>EPS:issue('road_inside_area',[fid,peers[j]],overlap_area_m2=inter.area)
                else:
                    inside=inter.difference(p.boundary).length
                    if inside>EPS:issue('road_inside_area',[fid,peers[j]],inside_length_m=inside)
    graph=_graph(lines);graph['polygon_only_road_count']=len(polygon_roads);graph['all_positioned_roads_have_centerlines']=bool(lines) and not polygon_roads;graph['historical_network_coverage_complete']=False
    if not roads:issue('road_layer_missing')
    elif not lines:issue('road_centerline_missing',roads)
    elif polygon_roads:issue('road_centerline_partial',polygon_roads)
    if graph['components']>1:issue('road_network_disconnected',roads,components=graph['components'])
    walls=bykind['city_wall'];wall_lines=[];wall_polys=[]
    for fid in walls:
        if placed[fid].geom_type in ('Polygon','MultiPolygon'):wall_polys.append(fid)
        else:wall_lines.extend(_parts(placed[fid],{'LineString','LinearRing'}))
    ring_parts=[]
    if wall_lines:
        ring_parts=_parts(line_merge(union_all(wall_lines)),{'LineString','LinearRing'})
        if any(not r.is_ring for r in ring_parts):issue('wall_not_closed',walls,closed_parts=sum(r.is_ring for r in ring_parts),parts=len(ring_parts))
    if not walls:issue('wall_layer_missing')
    if wall_polys:issue('wall_footprint_crossing_unproven',wall_polys,reason='Wall thickness/portal geometry needed; do not treat footprint as centerline ring')
    gates=bykind['gate'];gate_checks=[]
    if not gates:issue('gate_layer_missing')
    wall_union=union_all([placed[f] for f in walls]);road_union=union_all([placed[f] for f in roads]);gate_union=union_all([placed[f] for f in gates])
    for fid in gates:
        g=placed[fid];dw=g.distance(wall_union) if walls else None;dr=g.distance(road_union) if roads else None
        gate_checks.append({'id':fid,'wall_distance_m':dw,'road_distance_m':dr,'wall_attached':dw is not None and dw<=gate_tolerance_m,'road_attached':dr is not None and dr<=gate_tolerance_m})
        if dw is not None and dw>gate_tolerance_m:issue('gate_off_wall',[fid],distance_m=dw)
        if dr is not None and dr>gate_tolerance_m:issue('gate_off_road',[fid],distance_m=dr)
    if wall_lines:
        wall_center=union_all(wall_lines)
        for fid in roads:
            if placed[fid].geom_type not in ('LineString','MultiLineString'):continue
            inter=placed[fid].intersection(wall_center)
            for pt in _parts(inter,{'Point'}):
                if gate_union.is_empty or pt.distance(gate_union)>gate_tolerance_m:issue('road_wall_without_gate',[fid],crossing=list(pt.coords[0]))
            overlap=sum(p.length for p in _parts(inter,{'LineString','LinearRing'}))
            if overlap>EPS:issue('road_along_wall',[fid],overlap_length_m=overlap)
    # Candidate adjacency is a diagnostic only, not a historical connectivity claim.
    for r in city['relations']:
        if r['kind']=='adjacent_candidate':
            a,b=r['from_id'],r['to_id'];diagnostics.append({'kind':'candidate_adjacency_distance','from_id':a,'to_id':b,'distance_m':placed[a].distance(placed[b]),'confirmed':False})
    areas=[placed[f] for f in ids if byid[f]['kind'] in AREA_SAMPLE];sample=union_all(areas).intersection(window) if areas else union_all([]);unsampled=window.difference(sample)
    def as_json(g):return json.loads(json.dumps(mapping(g))) if not g.is_empty else None
    unlocated=[{'id':f['id'],'kind':f['kind'],'status':f['geometry_status'],'claim_ids':f['claim_ids']} for f in rows if f['geometry'] is None]
    if not real and unlocated:issue('synthetic_unlocated_features',[f['id'] for f in unlocated])
    claims=[{'id':c['id'],'value':c['value'],'grade':c['grade'],'status':c['status'],'source_ids':sorted({e['source_id'] for e in c['evidence']})} for c in ledger['claims'] if c['subject']=='changan' and c['parameter']=='ward_count']
    report={'schema':'changan-topology-audit-v1','classification':'PRIVATE_RESEARCH_ONLY','dataset_role':city['dataset_role'],'epoch':city['epoch'],'input_sha256':spatial['input_sha256'],'ledger_sha256':spatial['ledger_sha256'],'registration_sha256':spatial['registration_sha256'],'origin_approved':False,'publishable_geometry':False,'historical_topology_passed':False,
      'synthetic_topology_passed':not real and not issues,'gate_tolerance_m':gate_tolerance_m,'issues':issues,'diagnostics':diagnostics,'unlocated':unlocated,'geometry_status':spatial['geometry_status'],'road_graph':graph,'gate_checks':gate_checks,'wall':{'closed_centerline_parts':sum(r.is_ring for r in ring_parts),'centerline_parts':len(ring_parts),'footprint_parts_not_evaluable':len(wall_polys)},'peer_overlap':{'pairs':overlap_pairs,'sum_pairwise_overlap_m2':overlap_area},'coverage':{'window_extent_utm':list(extent),'window_area_m2':window.area,'area_m2':sample.area,'unsampled_area_m2':unsampled.area,'sampled_fraction':sample.area/window.area,'sampled_area_features':len(areas),'covered_geometry_utm':as_json(sample),'unsampled_geometry_utm':as_json(unsampled),'meaning':'Positioned source-reference/synthetic polygons within research window; unsampled is not historically empty.'},'counts':{'positioned_wards':len(bykind['ward']),'positioned_markets':len(bykind['market']),'positioned_palaces':len(bykind['palace']),'ward_inventory_rows':sum(f['kind']=='ward' for f in rows),'ward_unlocated_rows':sum(f['kind']=='ward' for f in unlocated),'accepted_historical_wards':0,'ward_count_claims':claims,'chosen_historical_count':None}}
    return report


def build_topology(ledger,city,extent,output,registration=None):
    from .spatial import convert_geometry
    r=audit_topology(ledger,city,extent,registration);output=Path(output).resolve();check(not output.exists(),'Choose new output');output.parent.mkdir(parents=True,exist_ok=True);stage=Path(tempfile.mkdtemp(prefix='.'+output.name+'.incomplete-',dir=output.parent))
    (stage/'topology-audit.json').write_bytes(canonical(r)+b'\n')
    features=[]
    for label,key in [('sampled_reference_coverage','covered_geometry_utm'),('unsampled_window','unsampled_geometry_utm')]:
        raw=r['coverage'][key]
        if raw:features.append({'type':'Feature','id':label,'geometry':convert_geometry(raw,32649,4326),'properties':{'classification':'PRIVATE_RESEARCH_ONLY','kind':label,'publishable':False,'meaning':r['coverage']['meaning']}})
    (stage/'coverage.geojson').write_bytes(canonical({'type':'FeatureCollection','features':features})+b'\n');check(not output.exists(),'Output appeared');os.rename(stage,output);return r


def main():
    p=argparse.ArgumentParser(description='Private topology diagnostics only');p.add_argument('--ledger',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--registration',type=Path);p.add_argument('--extent',nargs=4,type=float,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=build_topology(strict_load(a.ledger),strict_load(a.input),a.extent,a.output,strict_load(a.registration) if a.registration else None);print(json.dumps({k:v for k,v in r.items() if k!='coverage'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
