"""Independent procedural reservation grid, not a historical survey or imported map."""
from collections import defaultdict

GROUPS=("W5","W4","W3","W2","W1","E1","E2","E3","E4","E5")
COUNTS=dict(E1=9,E2=9,W1=9,W2=9,E3=15,W3=13,E4=12,W4=12,E5=13,W5=13)
# Source B-table2 outer/imperial positions and NS-table1 lengths rounded to cells.
# Internal subdivisions are deliberately synthetic, not measurements.
X=(-4793,-3646,-2498,-1351,-676,0,725,1450,2603,3755,4908)
Z=tuple(round(i*3335.7/4) for i in range(5))+tuple(round(3335.7+i*5316/9) for i in range(1,10))
HYPOTHESIS="candidate_synthetic_subdivision_of_separate_source_transects"

def draft_layout(records,blocked=()):
    by=defaultdict(list)
    for r in records:
        g=r["group"]
        if g not in COUNTS:raise ValueError("Unknown text group")
        by[g].append(r)
    if set(by)!=set(GROUPS) or any(len(by[g])!=COUNTS[g] for g in GROUPS):
        raise ValueError("Incomplete textual register")
    ids={r["id"] for r in records}
    if len(ids)!=len(records) or not set(blocked)<=ids:raise ValueError("Invalid record ids")
    plots=[]
    blocked=set(blocked)|{"E3-01","E3-02","E3-03","E3-04"}
    for j,g in enumerate(GROUPS):
        rows=sorted(by[g],key=lambda r:r["sequence"])
        if any(r["sequence"]!=i or r["id"]!=f"{g}-{i:02}" for i,r in enumerate(rows,1)):
            raise ValueError("Noncontinuous group")
        row=4 if g in ("E1","E2","W1","W2") else 0
        x,X2=X[j],X[j+1]
        left=x+(75 if x==0 else 20);right=X2-(75 if X2==0 else 20)
        k=0
        while k<len(rows):
            r=rows[k]
            pair=g=="E3" and k in (0,2)
            span=2 if r["kind"]=="market" else 1
            if row+span>13:raise ValueError("Row overflow")
            z,Z2=Z[row]+20,Z[row+span]-20
            members=[(r,left,right)]
            if pair:
                mid=(left+right)//2
                members=[(r,mid+10,right),(rows[k+1],left,mid-10)]
            for rr,a,b in members:
                bounds=[a,z,b,Z2]
                # An explicit reservation is display-only; uncertain feature footprints stay null.
                withheld=rr["id"] in blocked or rr["kind"] in ("unnamed","landscape")
                plots.append({"id":rr["id"],"register_name":rr["name"],"kind":rr["kind"],
                    "group":g,"row":row,"row_span":span,"reservation":bounds,
                    "footprint":None if withheld else bounds.copy(),"withheld":withheld,
                    "name_accepted":False,"historical_boundary":None,"basis":HYPOTHESIS})
            row+=span;k+=2 if pair else 1
        if row!=13:raise ValueError("Incomplete procedural row bands")
    return {"classification":"PRIVATE_PROCEDURAL_LAYOUT_CANDIDATE","historical_ready":False,
            "publishable_geometry":False,"origin":None,"crs":None,"bounds":[X[0],Z[0],X[-1],Z[-1]],
            "columns":list(X),"rows":list(Z),"plots":plots,
            "source_profiles":["B-table2","NS-table1"],
            "unverified_assumptions":["combine two independent 1-D profiles in a fictional local frame",
            "uniform subdivisions inside each measured macro-band","40m minor road, 150m axial road",
            "E3 paired slots are not accepted geography","north palace zones reserved, no modeled historical footprint"],
            "north_reservation":[-1351,0,1450,Z[4]]}
