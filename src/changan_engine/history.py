"""Private M1 evidence registry; intentionally not an historical geometry compiler.

A recorded source statement is not an accepted 750 CE claim. No source is
downloaded or executed by this module and no geometry can be emitted.
"""
from __future__ import annotations
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import tempfile
from urllib.parse import urlsplit
from .incremental import canonical, digest

CLASSIFICATION="PRIVATE_RESEARCH_CANDIDATES"
ACCESS={"citation_only","abstract","public_fulltext","private_archive","public_metadata"}
LICENSE={"unverified","public_domain_original_text","research_reference_only","cc_by_sa_4_0","license_terms_review"}
KINDS={"primary_text","archaeology_report","research","gis","terrain_reference","reference_map"}
STATUSES={"candidate","source_verified","conflict","unknown","accepted"}
FULL={"public_fulltext","private_archive"}
MAX_BYTES=2*1024*1024
SOURCE_KEYS="id title kind publication_year url locator access license sha256 archive_ref related_source_ids note".split()
CLAIM_KEYS="id subject parameter value unit grade status valid_from valid_to scope uncertainty evidence note".split()
CONFLICT_KEYS="id claim_ids status decision note".split()

def check(condition,message):
    if not condition: raise ValueError(message)

def keys(value,expected):
    check(type(value) is dict and set(value)==set(expected),"Unexpected fields")

def text_field(value):
    check(type(value) is str and 0<len(value.strip())<=4096,"Missing/invalid text")
    return value

def identifier(value):
    check(type(value) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,96}",value),"Invalid identifier")
    return value

def refs(value,minimum=0):
    check(type(value) is list and minimum<=len(value)<=10000,"Invalid reference list")
    ids=[identifier(x) for x in value]
    check(len(ids)==len(set(ids)),"Duplicate reference")
    return ids

def year(value):
    check(value is None or type(value) is int and -5000<=value<=3000,"Invalid year")

def http_url(value):
    if value is None:return
    text_field(value)
    parsed=urlsplit(value)
    check(parsed.scheme=="https" and parsed.hostname and not parsed.username and not parsed.password,"Invalid public source URL")

def number(value):
    return type(value) is int and value.bit_length()<=53 or type(value) is float and math.isfinite(value)

def enum(value,choices):
    return type(value) is str and value in choices

def strict_load(path):
    check(path.stat().st_size<=MAX_BYTES,"Ledger input too large")
    def pairs(items):
        d={}
        for k,v in items:
            check(k not in d,"Duplicate JSON key")
            d[k]=v
        return d
    def bad(value):
        raise ValueError("Invalid JSON constant "+value)
    try:return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=pairs,parse_constant=bad)
    except (RecursionError,UnicodeError) as exc:raise ValueError("Invalid input nesting or encoding") from exc

def validate_ledger(data):
    keys(data,["schema","classification","epoch","epoch_label","sources","claims","conflicts"])
    check(data["schema"]=="changan-historical-ledger-v1" and data["classification"]==CLASSIFICATION,"Private research ledger only")
    year(data["epoch"]);check(type(data["epoch"]) is int,"Epoch required")
    text_field(data["epoch_label"])
    for field in ("sources","claims","conflicts"):
        check(type(data[field]) is list and len(data[field])<=10000,"Invalid collection")
    sources={}
    for s in data["sources"]:
        keys(s,SOURCE_KEYS)
        sid=identifier(s["id"]);check(sid not in sources,"Duplicate source")
        for k in ("title","locator","note"):text_field(s[k])
        year(s["publication_year"]);http_url(s["url"]);http_url(s["archive_ref"])
        check(enum(s["kind"],KINDS) and enum(s["access"],ACCESS) and enum(s["license"],LICENSE),"Invalid source kind/access/license")
        if s["sha256"] is not None:check(type(s["sha256"]) is str and re.fullmatch("[a-f0-9]{64}",s["sha256"]),"Invalid SHA256")
        if s["access"]=="private_archive":
            check(s["sha256"] is not None and s["archive_ref"] is not None,"Archived source needs hash and reference")
        refs(s["related_source_ids"])
        sources[sid]=s
    visiting=set();done=set()
    def visit(sid):
        check(sid in sources,"Unknown source dependency")
        check(sid not in visiting,"Cyclic source lineage")
        if sid in done:return
        visiting.add(sid)
        for ref in sources[sid]["related_source_ids"]:visit(ref)
        visiting.remove(sid);done.add(sid)
    try:
        for sid in sources:visit(sid)
    except RecursionError as exc:raise ValueError("Source lineage too deep") from exc
    claims={}
    for c in data["claims"]:
        keys(c,CLAIM_KEYS)
        cid=identifier(c["id"]);check(cid not in claims,"Duplicate claim")
        for k in ("subject","parameter","unit","scope","note"):text_field(c[k])
        year(c["valid_from"]);year(c["valid_to"])
        a,b=c["valid_from"],c["valid_to"]
        check(a is None or b is None or a<=b,"Reversed validity interval")
        check(enum(c["status"],STATUSES),"Invalid claim status")
        if c["status"]=="unknown":
            check(c["value"] is None and c["grade"] is None,"Unknown is not a made-up value or grade")
        else:
            check(enum(c["grade"],{"A","B","C","D"}) and (number(c["value"]) or type(c["value"]) is str and c["value"].strip()),"Missing fact candidate or grade")
        if c["unit"]=="count" and c["value"] is not None:check(type(c["value"]) is int and c["value"]>=0,"Invalid count")
        if c["uncertainty"] is not None:check(number(c["uncertainty"]) and c["uncertainty"]>=0,"Invalid uncertainty")
        check(type(c["evidence"]) is list and len(c["evidence"])<=1000,"Invalid evidence list")
        if c["status"]!="unknown":check(bool(c["evidence"]),"Missing evidence")
        direct=[]
        seen=set()
        for e in c["evidence"]:
            keys(e,["source_id","locator","basis"])
            sid=identifier(e["source_id"])
            check(sid in sources,"Unknown source")
            text_field(e["locator"])
            check(enum(e["basis"],{"direct","cited","metadata"}),"Invalid evidence basis")
            ek=(sid,e["locator"],e["basis"]);check(ek not in seen,"Duplicate evidence");seen.add(ek)
            s=sources[sid]
            if e["basis"]=="direct":
                check(s["access"] in FULL or s["access"]=="abstract","Direct claim requires inspected text")
                if s["access"] in FULL:direct.append(s)
        if c["grade"]=="A":
            check(any(s["kind"]=="archaeology_report" for s in direct)
                  and c["uncertainty"] is not None and a is not None and b is not None,
                  "A needs direct original measurement, validity and uncertainty")
        if c["status"]=="accepted":
            check(c["grade"] in {"A","B"} and direct and a is not None and b is not None and a<=data["epoch"]<=b,
                  "Accepted claim must be direct, dated and A/B")
            if number(c["value"]):check(c["uncertainty"] is not None,"Accepted numeric claim needs uncertainty")
        claims[cid]=c
    conflicts={}
    open_members=set()
    for group in data["conflicts"]:
        keys(group,CONFLICT_KEYS)
        gid=identifier(group["id"]);check(gid not in conflicts,"Duplicate conflict group")
        ids=refs(group["claim_ids"],2)
        check(all(cid in claims for cid in ids),"Dangling conflict claim")
        members=[claims[cid] for cid in ids]
        check(len({(c["subject"],c["parameter"]) for c in members})==1,"Unrelated conflict claims")
        text_field(group["note"])
        if group["status"]=="open":
            check(group["decision"] is None,"Open conflicts cannot have a chosen value")
            check(all(c["status"]=="conflict" for c in members),"Open conflict may not accept any member")
            open_members.update(ids)
        elif group["status"]=="resolved":
            text_field(group["decision"])
            check(all(c["status"]!="conflict" for c in members),"Resolved conflict still open")
        else:raise ValueError("Invalid conflict status")
        conflicts[gid]=group
    check(open_members=={cid for cid,c in claims.items() if c["status"]=="conflict"},"Conflict claim missing group")
    return {"schema":"changan-historical-audit-v1","classification":CLASSIFICATION,"epoch":data["epoch"],
            "ledger_sha256":digest(canonical(data)),"sources":len(sources),"claims":len(claims),
            "source_access":dict(sorted(Counter(s["access"] for s in sources.values()).items())),
            "source_license":dict(sorted(Counter(s["license"] for s in sources.values()).items())),
            "claim_status":dict(sorted(Counter(c["status"] for c in claims.values()).items())),
            "open_conflicts":sum(g["status"]=="open" for g in conflicts.values()),
            "accepted_claim_ids":sorted(cid for cid,c in claims.items() if c["status"]=="accepted"),
            "publishable_geometry":False,"notice":"No geometry or historical publication is authorized by this ledger"}

DDL="""
CREATE TABLE sources(id TEXT PRIMARY KEY, title TEXT NOT NULL, kind TEXT NOT NULL, access TEXT NOT NULL, license TEXT NOT NULL, data TEXT NOT NULL);
CREATE TABLE source_lineage(child TEXT REFERENCES sources(id), parent TEXT REFERENCES sources(id), PRIMARY KEY(child,parent));
CREATE TABLE claims(id TEXT PRIMARY KEY, subject TEXT NOT NULL, parameter TEXT NOT NULL, grade TEXT, status TEXT NOT NULL, valid_from INTEGER, valid_to INTEGER, data TEXT NOT NULL);
CREATE TABLE claim_evidence(claim_id TEXT REFERENCES claims(id), source_id TEXT REFERENCES sources(id), locator TEXT NOT NULL, basis TEXT NOT NULL, PRIMARY KEY(claim_id,source_id,locator,basis));
CREATE TABLE conflicts(id TEXT PRIMARY KEY, status TEXT NOT NULL, data TEXT NOT NULL);
CREATE TABLE conflict_members(conflict_id TEXT REFERENCES conflicts(id), claim_id TEXT REFERENCES claims(id), PRIMARY KEY(conflict_id,claim_id));
CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
"""

def build_ledger(data,output):
    report=validate_ledger(data)
    output=Path(output).resolve()
    check(not output.exists(),"Choose new output")
    output.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix="."+output.name+".incomplete-",dir=output.parent))
    (stage/"ledger.json").write_bytes(canonical(data)+b"\n")
    (stage/"audit.json").write_bytes(canonical(report)+b"\n")
    db=sqlite3.connect(stage/"ledger.sqlite")
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(DDL)
        dump=lambda v:canonical(v).decode("utf-8")
        for s in data["sources"]:
            db.execute("INSERT INTO sources VALUES(?,?,?,?,?,?)",(s["id"],s["title"],s["kind"],s["access"],s["license"],dump(s)))
        for s in data["sources"]:
            db.executemany("INSERT INTO source_lineage VALUES(?,?)",[(s["id"],ref) for ref in s["related_source_ids"]])
        for c in data["claims"]:
            db.execute("INSERT INTO claims VALUES(?,?,?,?,?,?,?,?)",(c["id"],c["subject"],c["parameter"],c["grade"],c["status"],c["valid_from"],c["valid_to"],dump(c)))
            db.executemany("INSERT INTO claim_evidence VALUES(?,?,?,?)",[(c["id"],e["source_id"],e["locator"],e["basis"]) for e in c["evidence"]])
        for g in data["conflicts"]:
            db.execute("INSERT INTO conflicts VALUES(?,?,?)",(g["id"],g["status"],dump(g)))
            db.executemany("INSERT INTO conflict_members VALUES(?,?)",[(g["id"],cid) for cid in g["claim_ids"]])
        db.executemany("INSERT INTO metadata VALUES(?,?)",[(k,dump(v)) for k,v in report.items()])
        db.commit()
        check(db.execute("PRAGMA integrity_check").fetchone()==("ok",) and not db.execute("PRAGMA foreign_key_check").fetchall(),"DB integrity failure")
    finally:db.close()
    check(not output.exists(),"Output appeared")
    os.rename(stage,output)
    return report

def main():
    p=argparse.ArgumentParser(description="Validate private source/evidence registry; never generate geometry")
    p.add_argument("--input",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(build_ledger(strict_load(a.input),a.output),ensure_ascii=False,indent=2))

if __name__=="__main__":main()
