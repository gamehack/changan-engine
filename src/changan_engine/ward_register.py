"""Textual ward index, deliberately distinct from geospatial geometry."""
import re
from urllib.parse import quote

NUM={"一":1,"二":2,"三":3,"四":4,"五":5}
SIDES={"東":"E","西":"W"}

def parse_register(documents):
    result=[]
    groups=set()
    current=None
    seen_sources=set()
    for doc in documents:
        for h in doc["headings"]:
            if h["tag"] not in {"h3","h4"} or h["text"].startswith("△"):
                continue
            raw=h["text"]
            clean=re.sub(r"〈[^〉]*〉","",raw)
            clean=re.sub(r"\s+","",clean)
            src=doc["url"]+"#"+quote(h["id"],safe="")
            if src in seen_sources:raise ValueError("Repeated source locator")
            seen_sources.add(src)
            first=re.search(r"朱雀門街之([東西])，從北第一(.+?)。$",clean)
            numbered=re.search(r"朱雀門(?:街)?([東西])第([一二三四五])街.*?從北第一(.+?)。$",clean)
            if first or numbered:
                side,n,name=(first[1],1,first[2]) if first else (numbered[1],NUM[numbered[2]],numbered[3])
                current=SIDES[side]+str(n)
                if current in groups:raise ValueError("Repeated column")
                groups.add(current)
                seq=0
                relation="first_from_north"
            elif clean.startswith(("次南","其西")) and clean.endswith("。"):
                if current is None:raise ValueError("Missing column")
                relation="west_of_previous" if clean.startswith("其西") else "next_south_text_order"
                name=clean[2:-1]
            else:
                raise ValueError("Unrecognized heading: "+raw)
            seq+=1
            kind="ward"
            if name in {"坊","□□坊"}:kind="unnamed"
            elif name in {"東市","西市"}:kind="market"
            elif name in {"曲江","芙蓉園"}:kind="landscape"
            elif not name.endswith(("坊","妨")):raise ValueError("Unrecognized feature: "+name)
            result.append({"id":f"{current}-{seq:02}","group":current,"sequence":seq,
                           "name":None if kind=="unnamed" else name,"raw_name":name,
                           "kind":kind,"relation":relation,"heading":raw,"source_url":src,
                           "document_sha256":doc["sha256"],"coordinate":None,
                           "dimensions_m":None,"status_750":None})
    if not result:raise ValueError("Empty register")
    return result

