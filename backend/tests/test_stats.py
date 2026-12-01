# -*- coding: utf-8 -*-
"""统计接口测试：月度总览 / 分类占比 / 每日趋势，全部围绕隔离与软删除。"""

import os
import sys
import tempfile

import pytest

os.environ.pop("DATABASE_URL", None)
_tmp = tempfile.mktemp(suffix=".db")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import db, create_app  # noqa: E402


@pytest.fixture()
def client():
    db.SQLITE_PATH = _tmp
    if os.path.exists(_tmp):
        os.remove(_tmp)
    db.reset_cache()
    app = create_app(testing=True)
    with app.test_client() as c:
        yield c
    db.reset_cache()
    if os.path.exists(_tmp):
        os.remove(_tmp)


def _token(client, username):
    return client.post(
        "/api/auth/register", json={"username": username, "password": "pw123456"}
    ).get_json()["token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _cat(client, token, name):
    res = client.get("/api/categories", headers=_auth(token))
    return next(c["id"] for c in res.get_json() if c["name"] == name)


def _add(client, token, amount, kind, cat_name, spent_on):
    return client.post(
        "/api/records",
        json={"amount": amount, "kind": kind, "note": "t",
              "spent_on": spent_on, "category_id": _cat(client, token, cat_name)},
        headers=_auth(token),
    )


def test_monthly_summary(client):
    token = _token(client, "alice")
    _add(client, token, 5000, "income", "工资", "2026-12-05")
    _add(client, token, 23.5, "expense", "餐饮", "2026-12-06")
    _add(client, token, 100, "expense", "交通", "2026-12-07")
    _add(client, token, 999, "expense", "购物", "2026-11-30")   # 上月，不计入

    body = client.get("/api/stats?month=2026-12", headers=_auth(token)).get_json()
    assert body["income"] == 5000.0
    assert body["expense"] == 123.5
    assert body["balance"] == 4876.5
    assert body["month"] == "2026-12"


def test_soft_deleted_excluded_from_stats(client):
    token = _token(client, "alice")
    rid = _add(client, token, 100, "expense", "餐饮", "2026-12-10").get_json()["id"]
    client.delete(f"/api/records/{rid}", headers=_auth(token))

    body = client.get("/api/stats?month=2026-12", headers=_auth(token)).get_json()
    assert body["expense"] == 0.0                    # 软删除的不算
    assert client.get("/api/stats/categories?month=2026-12",
                      headers=_auth(token)).get_json() == []


def test_category_breakdown_isolation(client):
    """隔离：A 的统计只含 A 的账"""
    ta, tb = _token(client, "alice"), _token(client, "bob")
    _add(client, ta, 66, "expense", "餐饮", "2026-12-01")
    _add(client, tb, 77, "expense", "餐饮", "2026-12-02")

    body = client.get("/api/stats/categories?month=2026-12", headers=_auth(ta)).get_json()
    assert len(body) == 1
    assert body[0]["total"] == 66.0


def test_daily_trend_groups_by_date(client):
    token = _token(client, "alice")
    _add(client, token, 10, "expense", "餐饮", "2026-12-01")
    _add(client, token, 20, "expense", "交通", "2026-12-01")   # 同日两笔合并
    _add(client, token, 30, "expense", "购物", "2026-12-03")

    body = client.get("/api/stats/daily?month=2026-12", headers=_auth(token)).get_json()
    assert body == [{"date": "2026-12-01", "total": 30.0},
                    {"date": "2026-12-03", "total": 30.0}]


def test_stats_require_auth(client):
    assert client.get("/api/stats").status_code == 401
    assert client.get("/api/stats/categories").status_code == 401
    assert client.get("/api/stats/daily").status_code == 401
