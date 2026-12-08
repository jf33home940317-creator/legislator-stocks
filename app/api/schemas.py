import datetime as dt
from decimal import Decimal

from pydantic import BaseModel


def to_float(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None


class Meta(BaseModel):
    latest_price_date: dt.date | None
    latest_declared_date: dt.date | None
    last_crawled_at: dt.datetime | None
    politician_count: int


class HoldingOut(BaseModel):
    stock_code: str
    stock_name: str
    owner: str
    shares: int
    close: float | None
    market_value: float | None


class PoliticianSummary(BaseModel):
    id: int
    name: str
    name_alt: str | None
    photo_url: str | None
    party: str | None
    session: str | None
    declared_date: dt.date | None
    market_value: float | None
    missing_price: bool


class PoliticianDetail(PoliticianSummary):
    district: str | None
    price_date: dt.date | None
    holdings: list[HoldingOut]


class ChangeOut(BaseModel):
    stock_code: str
    stock_name: str
    owner: str
    status: str                 # 新增、增加、減少、出清
    previous_shares: int
    current_shares: int
    diff: int
    note: str | None            # 需要提醒使用者的說明，例如合併換股


class PoliticianChanges(BaseModel):
    id: int
    name: str
    current_date: dt.date | None
    previous_date: dt.date | None       # null = 沒有前一次申報可以比較
    changes: list[ChangeOut]


class PoliticianPage(BaseModel):
    items: list[PoliticianSummary]
    total: int
    page: int
    limit: int


class StockSummary(BaseModel):
    code: str
    name: str
    market: str
    holders: int
    close: float | None
    price_date: dt.date | None


class StockPage(BaseModel):
    items: list[StockSummary]
    total: int
    page: int
    limit: int


class StockHolder(BaseModel):
    politician_id: int
    name: str
    party: str | None
    owner: str
    shares: int
    market_value: float | None


class StockDetail(BaseModel):
    code: str
    name: str
    market: str
    close: float | None
    price_date: dt.date | None
    holders: list[StockHolder]
