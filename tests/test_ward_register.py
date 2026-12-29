import pytest
from changan_engine.ward_register import parse_register

def doc(heads):
    return {"url":"https://example.com/book","sha256":"a"*64,"headings":[{"tag":"h4","id":str(i),"text":h} for i,h in enumerate(heads)]}

def test_source_sequence_and_uncertainty():
    r=parse_register([doc(["萬年縣所領朱雀門街之東，從北第一甲坊。","其西乙坊。","次南東市。","朱雀門街東第二街，〈注〉街東從北第一坊。","次南丙坊。","次南曲江。","長安縣所領，朱雀門街之西，從北第一丁坊。","次南□□坊。"])])
    assert [x["group"] for x in r]==["E1"]*3+["E2"]*3+["W1"]*2
    assert [x["kind"] for x in r]==["ward","ward","market","unnamed","ward","landscape","ward","unnamed"]
    assert r[1]["relation"]=="west_of_previous"
    assert r[3]["name"] is None and r[7]["name"] is None
    assert all(x["coordinate"] is None and x["status_750"] is None for x in r)
    assert r[0]["source_url"].endswith("#0")

def test_no_order_before_column():
    with pytest.raises(ValueError):parse_register([doc(["次南甲坊。"])])

def test_reject_repeated_column():
    with pytest.raises(ValueError):parse_register([doc(["長安縣所領，朱雀門街之西，從北第一甲坊。","長安縣所領，朱雀門街之西，從北第一乙坊。"])])

def test_reject_unrecognized_heading():
    with pytest.raises(ValueError):parse_register([doc(["長安縣所領，朱雀門街之西，從北第一甲坊。","陌生标题。"])])

def test_mixed_heading_levels_and_waterway_boundary():
    d=doc(["長安縣所領，朱雀門街之西，從北第一甲坊。","次南乙坊。","朱雀門西第四街，街西從北第一丙坊。","次南西市。","△龍首渠"])
    d["headings"][1]["tag"]="h3"
    d["headings"][2]["tag"]="h3"
    d["headings"][3]["tag"]="h3"
    d["headings"][4]["tag"]="h3"
    r=parse_register([d])
    assert [x["group"] for x in r]==["W1","W1","W4","W4"]
    assert r[-1]["kind"]=="market"
