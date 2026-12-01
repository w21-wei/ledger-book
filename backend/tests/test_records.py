# -*- coding: utf-8 -*-
"""账目接口测试。本期主角：
1. 多用户隔离：A 记的账 B 绝对看不到
2. 越权防线：不能用别人的分类记账
3. 分页信封 + 页码越界纠正（成绩系统的经验迁移）"""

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


def _register_and_token(client, username):
    res = client.post("/api/auth/register", json={"username": username, "password": "pw123456"})
    return res.get_json()["token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _first_category_id(client, token, kind="expense"):
    """拿当前用户的第一个指定类型分类 id（查询接口在 M3；这里直接查库）"""
    from app.auth import current_user_id
    with client.application.test_request_context(headers=_auth(token)):
        uid = current_user_id()
    conn = db.get_conn()
    # 铁律：没有 ORDER BY 行序未定义（WHERE 可能改变扫描顺序），必须显式排序
    return conn.execute(
        "SELECT id FROM categories WHERE user_id = %s AND kind = %s ORDER BY id LIMIT 1",
        (uid, kind),
    ).fetchone()[0]


def _add_record(client, token, amount=25.5, kind="expense", category_id=None,
                note="午餐", spent_on="2026-12-01"):
    payload = {"amount": amount, "kind": kind, "note": note, "spent_on": spent_on}
    if category_id is not None:
        payload["category_id"] = category_id
    return client.post("/api/records", json=payload, headers=_auth(token))


# ---- 认证门槛 ----
def test_records_require_token(client):
    assert client.get("/api/records").status_code == 401
    assert client.post("/api/records", json={}).status_code == 401
    assert client.get("/api/records", headers={"Authorization": "Bearer fake"}).status_code == 401


# ---- 记账校验 ----
def test_create_record_success(client):
    token = _register_and_token(client, "alice")
    cat_id = _first_category_id(client, token)
    res = _add_record(client, token, category_id=cat_id)
    assert res.status_code == 201
    assert "id" in res.get_json()


def test_create_record_rejects_bad_amounts(client):
    token = _register_and_token(client, "alice")
    cat_id = _first_category_id(client, token)
    for bad in [0, -5, "abc", None]:
        assert _add_record(client, token, amount=bad, category_id=cat_id).status_code == 400


def test_create_record_rejects_kind_mismatch(client):
    """收入账不能挂支出分类（数据一致性）"""
    token = _register_and_token(client, "alice")
    expense_cat = _first_category_id(client, token, kind="expense")
    res = _add_record(client, token, amount=5000, kind="income", category_id=expense_cat)
    assert res.status_code == 400


def test_cannot_use_other_users_category(client):
    """越权防线：B 拿 A 的分类 id 记账 → 必须拒绝"""
    token_a = _register_and_token(client, "alice")
    token_b = _register_and_token(client, "bob")
    cat_of_a = _first_category_id(client, token_a)
    res = _add_record(client, token_b, category_id=cat_of_a)
    assert res.status_code == 400
    assert "不属于你" in res.get_json()["error"]


# ---- 列表与隔离 ----
def test_list_isolated_between_users(client):
    """隔离核心用例：A 记 3 笔，B 列表必须为空"""
    token_a = _register_and_token(client, "alice")
    token_b = _register_and_token(client, "bob")
    cat_a = _first_category_id(client, token_a)
    for i in range(3):
        _add_record(client, token_a, amount=10 + i, category_id=cat_a,
                    spent_on=f"2026-12-0{i + 1}")

    res_a = client.get("/api/records", headers=_auth(token_a))
    assert res_a.status_code == 200
    assert res_a.get_json()["total"] == 3

    res_b = client.get("/api/records", headers=_auth(token_b))
    assert res_b.get_json()["total"] == 0          # B 什么都看不到
    assert res_b.get_json()["records"] == []


def test_list_envelope_and_order(client):
    token = _register_and_token(client, "alice")
    cat_id = _first_category_id(client, token)
    for i in range(12):
        _add_record(client, token, amount=1 + i, category_id=cat_id,
                    spent_on=f"2026-11-{(i % 28) + 1:02d}")

    res = client.get("/api/records?per_page=5", headers=_auth(token))
    body = res.get_json()
    assert body["total"] == 12
    assert body["per_page"] == 5
    assert body["total_pages"] == 3
    assert len(body["records"]) == 5
    # 同日期按 id 倒序：第 12 笔(金额12)在最前
    assert body["records"][0]["amount"] == 12.0
    assert body["records"][0]["category"] == "餐饮"   # JOIN 出分类名


def test_page_overflow_auto_corrects(client):
    token = _register_and_token(client, "alice")
    cat_id = _first_category_id(client, token)
    _add_record(client, token, category_id=cat_id)
    res = client.get("/api/records?page=99", headers=_auth(token))
    body = res.get_json()
    assert body["page"] == 1                       # 掰回最后一页（也是第 1 页）
    assert len(body["records"]) == 1
