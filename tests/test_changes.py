import datetime as dt

from app.models import Declaration, Holding
from app.services.changes import change_status, compare, merger_note, total_shares


def test_total_shares_adds_same_stock():
    """① 同一檔、同一人拆成兩列要加起來；不同人要分開。"""
    holdings = [Holding(stock_code="2330", owner="本人", shares=1000),
                Holding(stock_code="2330", owner="本人", shares=500),
                Holding(stock_code="2330", owner="配偶", shares=200)]
    assert total_shares(holdings) == {("2330", "本人"): 1500, ("2330", "配偶"): 200}


def test_change_status():
    """② ③"""
    assert change_status(0, 1000) == "新增"
    assert change_status(1000, 0) == "出清"
    assert change_status(1000, 3000) == "增加"
    assert change_status(3000, 1000) == "減少"
    assert change_status(1000, 1000) is None


def test_compare():
    """④ ⑤"""
    old = {("2330", "本人"): 1000, ("2317", "本人"): 500, ("2881", "本人"): 10}
    new = {("2330", "本人"): 3000, ("2454", "配偶"): 200, ("2881", "本人"): 10}
    assert compare(old, new) == [
        (("2317", "本人"), 500, 0, "出清"),
        (("2330", "本人"), 1000, 3000, "增加"),
        (("2454", "配偶"), 0, 200, "新增"),
    ]                                          # 2881 沒變，不列出


def test_api_changes(client, sample_data):
    """全部填完才會過"""
    body = client.get(f"/api/v1/politicians/{sample_data['wang'].id}/changes").json()
    assert (body["previous_date"], body["current_date"]) == ("2025-11-01", "2026-06-29")
    assert body["changes"] == [
        {"stock_code": "2330", "stock_name": "台積電", "owner": "本人", "status": "增加",
         "previous_shares": 5000, "current_shares": 10000, "diff": 5000, "note": None},
        {"stock_code": "2317", "stock_name": "鴻海", "owner": "配偶", "status": "新增",
         "previous_shares": 0, "current_shares": 1000, "diff": 1000, "note": None},
    ]


def test_api_changes_previous_without_stocks(client, session, sample_data):
    """上次申報沒有股票 → 現在的持股全部是「新增」"""
    chen = sample_data["chen"]
    chen.declarations = [
        Declaration(declared_date=dt.date(2024, 11, 1), source_url="x", parse_status="verified"),
        Declaration(declared_date=dt.date(2025, 11, 1), source_url="y", parse_status="verified",
                    holdings=[Holding(stock_code="2330", owner="本人", shares=100)])]
    session.commit()
    body = client.get(f"/api/v1/politicians/{chen.id}/changes").json()
    assert [(c["stock_code"], c["status"]) for c in body["changes"]] == [("2330", "新增")]


def test_api_changes_without_previous(client, sample_data):
    """李小華只有一份可用申報（pending 不算），陳大同完全沒有"""
    lee = client.get(f"/api/v1/politicians/{sample_data['lee'].id}/changes").json()
    assert (lee["current_date"], lee["previous_date"], lee["changes"]) == ("2026-06-29", None, [])
    chen = client.get(f"/api/v1/politicians/{sample_data['chen'].id}/changes").json()
    assert (chen["current_date"], chen["changes"]) == (None, [])


def test_api_changes_not_found(client):
    assert client.get("/api/v1/politicians/999/changes").status_code == 404


def test_merger_note():
    before, after = dt.date(2024, 11, 1), dt.date(2025, 11, 1)
    assert "新光金" in merger_note("2887", 144, before, after)
    assert merger_note("2887", -144, before, after) is None                 # 變少跟換股無關
    assert merger_note("2330", 144, before, after) is None
    assert merger_note("2887", 144, after, dt.date(2026, 11, 1)) is None    # 沒有跨過合併日
