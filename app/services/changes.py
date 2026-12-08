"""持股變化：比較同一位立委最新兩次申報。

只說「增加／減少」，不說「買進／賣出」：配股、股票分割、贈與也會讓股數改變。
"""
import datetime as dt

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Declaration, Holding
from app.services.valuation import USABLE_STATUSES

# 一檔股票用（股票代號, 所有人）當 key，例如 ("2330", "本人")；value 是股數
Shares = dict[tuple[str, str], int]

# 2025-07-24 新光金併入台新金：1 股新光金自動換成 0.672 股台新新光金＋0.175 股辛特。
# 新光金已下市、資料庫沒有它，不加說明的話換來的股票會像是「買進」
MERGER_DATE = dt.date(2025, 7, 24)
MERGER_CODES = ("2887", "2887I")
MERGER_NOTE = "可能來自 2025-07-24 新光金合併換股，不一定是買進"


def total_shares(holdings: list[Holding]) -> Shares:
    """把持股清單變成 dict。同一檔可能拆成好幾列（一般＋信託），股數要加起來。"""
    result: Shares = {}
    for h in holdings:
        key = (h.stock_code, h.owner)
        result[key] = result.get(key, 0) + h.shares    # 還沒有這個 key 就當 0
    return result


def change_status(before: int, after: int) -> str | None:
    """比較前後股數，回傳 新增／增加／減少／出清；沒變回傳 None。"""
    if before == after:
        return None
    if before == 0:
        return "新增"
    if after == 0:
        return "出清"
    return "增加" if after > before else "減少"


def compare(old: Shares, new: Shares) -> list[tuple[tuple[str, str], int, int, str]]:
    """比較兩個 dict，回傳有變化的 (key, 前股數, 後股數, 狀態)。"""
    result = []
    for key in sorted(set(old) | set(new)):    # 聯集：只看舊的會漏掉「新增」，只看新的會漏掉「出清」
        before = old.get(key, 0)
        after = new.get(key, 0)
        status = change_status(before, after)
        if status is not None:
            result.append((key, before, after, status))
    return result


def latest_two_declarations(session: Session,
                            politician_id: int) -> tuple[Declaration | None, Declaration | None]:
    """回傳（最新一次, 前一次）可用的申報，沒有的是 None。"""
    found = session.scalars(
        select(Declaration)
        .where(Declaration.politician_id == politician_id,
               Declaration.parse_status.in_(USABLE_STATUSES))
        .options(selectinload(Declaration.holdings).selectinload(Holding.stock))
        .order_by(Declaration.declared_date.desc(), Declaration.id.desc())
        .limit(2)
    ).all()
    current, previous = (*found, None, None)[:2]
    return current, previous


def merger_note(code: str, diff: int, previous: dt.date, current: dt.date) -> str | None:
    """兩次申報剛好跨過合併日，而且台新新光金變多 → 加上說明。"""
    if code in MERGER_CODES and diff > 0 and previous < MERGER_DATE <= current:
        return MERGER_NOTE
    return None


def changes_between(previous: Declaration, current: Declaration) -> list[dict]:
    """兩份申報的差異，變動股數大的排前面。"""
    names = {h.stock_code: h.stock.name for d in (previous, current) for h in d.holdings}
    changes = [
        {"stock_code": code, "stock_name": names[code], "owner": owner, "status": status,
         "previous_shares": before, "current_shares": after, "diff": after - before,
         "note": merger_note(code, after - before, previous.declared_date, current.declared_date)}
        for (code, owner), before, after, status
        in compare(total_shares(previous.holdings), total_shares(current.holdings))
    ]
    changes.sort(key=lambda c: abs(c["diff"]), reverse=True)
    return changes
