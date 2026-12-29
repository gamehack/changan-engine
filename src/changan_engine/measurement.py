"""Evidence-bound metric quantization diagnostics, never architectural geometry.

Keep reported dimensions exactly in integer millimetres at the data layer.
Floor/ceil/nearest are numerical alternatives, NOT a measurement uncertainty
interval, an approved historical dimension, a wall thickness or a doorway.
"""
from decimal import Decimal, InvalidOperation
from .history import validate_ledger,check,refs,number

def dimension_report(ledger,claim_ids,cell_mm=1000):
    audit=validate_ledger(ledger)
    check(type(cell_mm) is int and 1<=cell_mm<=10000,"Invalid cell resolution")
    ids=sorted(refs(claim_ids,1))
    byid={c["id"]:c for c in ledger["claims"]}
    result=[]
    for cid in ids:
        check(cid in byid,"Unknown measurement claim")
        c=byid[cid]
        check(c["status"] in ("candidate","source_verified") and c["unit"]=="m" and number(c["value"]) and c["value"]>0
              and any(e["basis"]=="direct" for e in c["evidence"]),"Only directly inspected non-conflicting metre candidates")
        try: exact=Decimal(str(c["value"]))*1000
        except InvalidOperation as exc:raise ValueError("Invalid metric dimension") from exc
        check(exact==exact.to_integral_value() and 0<exact<=50_000_000,"Dimension must be positive and representable in integer millimetres")
        mm=int(exact);lo,rem=divmod(mm,cell_mm);hi=lo+int(rem>0)
        nearest=lo+int(rem*2>=cell_mm)
        result.append({"claim_id":cid,"subject":c["subject"],"parameter":c["parameter"],"reported_value_m":c["value"],
                       "observed_mm":mm,"floor_cells":lo,"ceil_cells":hi,"nearest_cells":nearest,
                       "signed_error_mm":nearest*cell_mm-mm,"zero_cell_warning":nearest==0,
                       "scope":c["scope"],"grade":c["grade"],"status":c["status"],
                       "reported_uncertainty_m":c["uncertainty"],"geometry_allowed":False})
    return {"schema":"changan-measurement-diagnostic-v1","classification":"PRIVATE_CANDIDATE_QUANTIZATION_ONLY",
            "ledger_sha256":audit["ledger_sha256"],"epoch":audit["epoch"],"cell_mm":cell_mm,"dimensions":result,
            "rounding":"nearest integer half-up; floor/ceil are numeric alternatives, not uncertainty bounds",
            "historical_ready":False,"publishable_geometry":False,"geometry":None,"entrance":None,
            "notice":"No conversion to accepted architecture parameters; no origin, wall, roof, date, or entrance inferred."}
