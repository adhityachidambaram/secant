"""Incidents in a running company: a Git repository, a warehouse, a run list, logs and a ledger, read by ingest/ the way any project is.

The cases of demo/shop.py, plus edits an engineer could plausibly make, each written once and never used to tune the engine."""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from demo.shop import CASES, Shop
from ingest.__main__ import check

BY_HAND = {
    "country_filter": ("Leave out test customers in GB", "shipment_charges", "JOIN raw_customers c ON c.customer_id = s.customer_id", "JOIN raw_customers c ON c.customer_id = s.customer_id AND c.country <> 'GB'"),
    "wrong_amount": ("Sum the price column in the daily total", "daily_revenue", "ROUND(SUM(charge), 2) AS revenue", "ROUND(SUM(net_price), 2) AS revenue"),
    "distinct_sum": ("Guard the daily total against repeated rows", "daily_revenue", "ROUND(SUM(charge), 2) AS revenue", "ROUND(SUM(DISTINCT CAST(charge AS INTEGER)), 2) AS revenue"),
    "day_shift": ("Use the hub's clock for the shipping day", "stg_shipments", "CAST(s.created_at AS DATE) AS ship_day", "CAST(s.created_at + INTERVAL 5 HOUR AS DATE) AS ship_day"),
    "fan_out": ("Pick the surcharge by lane order", "shipment_charges", "JOIN raw_fuel f ON f.lane = s.lane", "JOIN raw_fuel f ON f.lane >= s.lane"),
    "sign": ("Tidy the charge formula", "shipment_charges", "(1 + f.surcharge_pct / 100.0)", "(1 - f.surcharge_pct / 100.0)"),
    "letter_case": ("Match the carrier's new spelling of states", "stg_shipments", "s.status <> 'CANCELLED'", "s.status <> 'Cancelled'"),
    "lane_dropped": ("Daily total without the pilot lane", "daily_revenue", "FROM shipment_charges\n", "FROM shipment_charges\nWHERE lane <> 'air'\n"),
}
_SAME_RESULT = {
    "same_rows": ("Name the state that is billed", "stg_shipments", "s.status <> 'CANCELLED'", "s.status = 'DELIVERED'"),
    "reordered": ("Write the charge factor the other way round", "shipment_charges", "(s.base_price - s.discount) * (1 + f.surcharge_pct / 100.0)", "(1 + f.surcharge_pct / 100.0) * (s.base_price - s.discount)"),
}
FAMILIES = [*CASES, *BY_HAND, *_SAME_RESULT, "quiet"]
_BY_SUPPLIER = "job:load_shipments"


def build(out: Path, seed: int, case: str) -> dict:
    """Write one evidence folder and return its answer key."""
    with tempfile.TemporaryDirectory(prefix="company_", ignore_cleanup_errors=True) as tmp:
        shop = Shop(Path(tmp) / "shop")
        shop.create(seed)
        before = _newest(shop)
        if case in CASES:
            shop.spoil(case)
        else:
            shop.harmless(10)
            if case != "quiet":
                summary, model, old, new = {**BY_HAND, **_SAME_RESULT}[case]
                assert shop.edit(summary, f"models/{model}.sql", old, new, shop.moment(15))
        ids = [f"change:{c[:10]}" for c in shop.git("log", "--format=%H", f"{before}..HEAD").split()]
        shop.night()
        shutil.move(check(shop.folder, Path(tmp) / "out")[0], out)
    if case in ("quiet", "peak", *_SAME_RESULT):
        return dict(type="false_alarm", cause=None, innocent=ids)
    fault = [_BY_SUPPLIER] if case in ("duplicates", "cents") else ids[:1]
    also = _BY_SUPPLIER if case == "two" else None
    return dict(type=case, cause=fault[0], also=also, accept=[x for x in (*fault, also) if x], innocent=[i for i in ids if i not in fault])


def _newest(shop: Shop) -> str:
    return shop.git("rev-parse", "HEAD").strip()

