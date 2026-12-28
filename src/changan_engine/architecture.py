"""M2.1: strict, private architectural reference catalog and synthetic presets.

No historical geometry is emitted, even for ledger claims marked accepted.
Reference cards cannot enter the synthetic parameter stream. Bounds below
are conservative Minecraft engineering limits, NOT historical dimensions.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile

from .history import check, keys, identifier, text_field, enum, strict_load, validate_ledger
from .incremental import canonical, digest

SCHEMA = "changan-architecture-catalog-v1"
PRIVATE = "PRIVATE_RESEARCH_CANDIDATES"
SYNTHETIC = "D_SYNTHETIC_FIXTURE"
# Unit and permitted integer interval, or a closed list of symbolic roles.
# Horizontal/vertical dimensions in blocks; no implicit historic chi conversion.
RULES = {
    "courtyard": {
        "width": ("block", 24, 120), "depth": ("block", 24, 120),
        "wall_thickness": ("block", 1, 4), "hall_width": ("block", 7, 63),
        "hall_depth": ("block", 5, 31),
    },
    "ward_wall": {
        "length": ("block", 8, 128), "thickness": ("block", 1, 6),
        "height": ("block", 2, 16), "material": ("role", "earth", "brick"),
    },
    "ward_gate": {
        "width": ("block", 7, 31), "depth": ("block", 3, 19),
        "height": ("block", 5, 18), "opening_width": ("block", 2, 15),
        "opening_height": ("block", 3, 10),
    },
    "roof": {
        "span": ("block", 5, 31), "length": ("block", 7, 63),
        "pitch_percent": ("percent", 20, 80), "eave_overhang": ("block", 1, 8),
        "shape": ("role", "gable", "hip_gable"),
    },
    "timber_frame": {
        "bays": ("count", 1, 7), "bay_width": ("block", 3, 12),
        "depth": ("block", 5, 31), "column_height": ("block", 3, 12),
        "column_width": ("block", 1, 3),
    },
}

def _family(value):
    check(enum(value, RULES), "Unknown module family")
    return value

def _parameters(family, p):
    rules = RULES[family]
    keys(p, rules)
    for k, rule in rules.items():
        value = p[k]
        if rule[0] == "role":
            check(enum(value, rule[1:]), f"Invalid symbolic role: {k}")
        else:
            check(type(value) is int and rule[1] <= value <= rule[2],
                  f"Integer {rule[0]} outside engineering bounds: {k}")
    if family == "courtyard":
        check(p["hall_width"] + 2*p["wall_thickness"] + 4 <= p["width"] and
              p["hall_depth"] + 2*p["wall_thickness"] + 4 <= p["depth"],
              "Courtyard needs clearance around hall")
    elif family == "ward_wall":
        check(p["thickness"] < p["length"], "Invalid wall proportion")
    elif family == "ward_gate":
        check(p["opening_width"] + 2 <= p["width"] and
              p["opening_height"] + 2 <= p["height"], "Gate needs sides and lintel")
    elif family == "roof":
        check(2*p["eave_overhang"] <= p["span"], "Roof overhang too large")
    elif family == "timber_frame":
        check(p["column_width"] < p["bay_width"] and
              p["bays"]*p["bay_width"]+p["column_width"] <= 64,
              "Frame columns overlap or exceed test module width")
    return p

def validate_catalog(data, ledger):
    la = validate_ledger(ledger)
    keys(data, ["schema","classification","epoch","ledger_sha256","variants","references"])
    check(data["schema"] == SCHEMA and data["classification"] == PRIVATE,
          "Private catalog only")
    check(type(data["epoch"]) is int and data["epoch"] == la["epoch"],
          "Mismatched research epoch")
    check(data["ledger_sha256"] == la["ledger_sha256"], "Stale ledger binding")
    variants = data["variants"]
    check(type(variants) is list and 5 <= len(variants) <= 128, "Variant collection")
    seen, families = set(), set()
    for v in variants:
        keys(v, ["id","family","classification","parameters"])
        vid = identifier(v["id"])
        check(vid not in seen, "Duplicate variant ID")
        seen.add(vid)
        f = _family(v["family"])
        families.add(f)
        check(v["classification"] == SYNTHETIC, "Engineering parameters must stay synthetic")
        _parameters(f, v["parameters"])
    check(families == set(RULES), "Every family needs a test variant")
    claims = {c["id"]:c for c in ledger["claims"]}
    sources = {s["id"]:s for s in ledger["sources"]}
    refs = data["references"]
    check(type(refs) is list and len(refs) <= 1024, "Reference collection")
    seen = set()
    cards = []
    for r in refs:
        keys(r, ["family","claim_id","relation","note"])
        f, cid = _family(r["family"]), identifier(r["claim_id"])
        check(cid in claims, "Unknown claim reference")
        pair = (f,cid)
        check(pair not in seen, "Duplicate reference")
        seen.add(pair)
        check(enum(r["relation"], {"site_observation","comparative"}), "Invalid reference relation")
        text_field(r["note"])
        c = claims[cid]
        cards.append({**deepcopy(r), "claim":deepcopy(c),
                      "sources":[{k:sources[e["source_id"]][k] for k in
                                  ("id","title","url","access","license","locator")}
                                 for e in c["evidence"]],
                      "usable_for_geometry":False})
    return {"schema":"changan-architecture-audit-v1", "classification":PRIVATE,
            "epoch":data["epoch"], "ledger_sha256":la["ledger_sha256"],
            "catalog_sha256":digest(canonical(data)),
            "variant_count":len(variants),"reference_count":len(cards),
            "reference_cards":cards,
            "engineering_schema":{f:{k:list(rule) for k,rule in ps.items()} for f,ps in RULES.items()},
            "historical_parameters":{f:{k:None for k in ps} for f,ps in RULES.items()},
            "historical_ready":False,"publishable_geometry":False,
            "notice":"References are research only. No historic dimensions, coordinates, or geometry resolved."}

def resolve_variant(data, ledger, variant_id):
    a = validate_catalog(data, ledger)
    identifier(variant_id)
    for v in data["variants"]:
        if v["id"] == variant_id:
            return {"schema":"changan-architecture-parameters-v1",
                    "catalog_sha256":a["catalog_sha256"],"ledger_sha256":a["ledger_sha256"],
                    **deepcopy(v)}
    raise ValueError("Unknown engineering variant")

def build_catalog(data, ledger, output):
    a = validate_catalog(data, ledger)
    output = Path(output).resolve()
    check(not output.exists(),"Choose new output")
    output.parent.mkdir(parents=True,exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix="."+output.name+".incomplete-",dir=output.parent))
    # Validate before stage; separate variant stream never contains evidence values.
    resolved = [resolve_variant(data,ledger,v["id"]) for v in data["variants"]]
    for name, value in (("catalog.json",data),("audit.json",a),
                        ("synthetic-parameters.json",{"schema":"changan-architecture-parameters-set-v1",
                        "classification":SYNTHETIC,"variants":resolved})):
        (stage/name).write_bytes(canonical(value)+b"\n")
    check(not output.exists(),"Output appeared")
    os.rename(stage,output)
    return a

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--ledger",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    report=build_catalog(strict_load(a.input),strict_load(a.ledger),a.output)
    print(json.dumps({k:report[k] for k in ("variant_count","reference_count","catalog_sha256",
          "historical_ready","publishable_geometry")},ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
