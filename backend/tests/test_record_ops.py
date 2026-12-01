# -*- coding: utf-8 -*-
"""改账/软删/分类列表测试。延续 M2 主线：越权与隔离。"""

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


def _first_category_id(client, token, kind="expense"):
    from app.auth import current_user_id
    with client.application.test_request_context(headers=_auth(token)):
        uid = current_user_id()
    conn = db.get_conn()
    return conn.execute(
        "SELECT id FROM categories WHERE user_id = %s AND kind = %s ORDER BY id LIMIT 1",
        (uid, kind),
    ).fetchone()[0]


def _add(client, token, amount=25.5, cat_id=None, note="午餐"):
    return client.post(
        "/api/records",
        json={"amount": amount, "kind": "expense", "note": note,
              "spent_on": "2026-12-01", "category_id": cat_id},
        headers=_auth(token),
    )


# ---- 修改 ----
def test_update_record_success(client):
    token = _token(client, "alice")
    cat_id = _first_category_id(client, token)
    rid = _add(client, token, cat_id=cat_id).get_json()["id"]

    res = client.put(f"/api/records/{rid}",
                     json={"amount": 99.99, "note": "改了", "category_id": cat_id},
                     headers=_auth(token))
    assert res.status_code == 200

    body = client.get("/api/records", headers=_auth(token)).get_json()
    assert body["records"][0]["amount"] == 99.99
    assert body["records"][0]["note"] == "改了"


def test_update_other_users_record_404(client):
    """B 尝试改 A 的账：404（不确认存在性，防 id 探测）"""
    token_a = _token(client, "alice")
    token_b = _token(client, "bob")
    cat_a = _first_category_id(client, token_a)
    cat_b = _first_category_id(client, token_b)
    rid = _add(client, token_a, cat_id=cat_a).get_json()["id"]

    res = client.put(f"/api/records/{rid}",
                     json={"amount": 1, "note": "x", "category_id": cat_b},
                     headers=_auth(token_b))
    assert res.status_code == 404


def test_update_rejects_other_users_category(client):
    token_a = _token(client, "alice")
    token_b = _token(client, "bob")
    cat_a = _first_category_id(client, token_a)
    rid = _add(client, token_a, cat_id=cat_a).get_json()["id"]

    cat_b = _first_category_id(client, token_b)
    res = client.put(f"/api/records/{rid}",
                     json={"amount": 1, "note": "x", "category_id": cat_b},
                     headers=_auth(token_a))  # 账是 A 的，但分类填了 B 的
    assert res.status_code == 400


# ---- 软删除 ----
def test_soft_delete_removes_from_list(client):
    token = _token(client, "alice")
    cat_id = _first_category_id(client, token)
    rid = _add(client, token, cat_id=cat_id).get_json()["id"]

    res = client.delete(f"/api/records/{rid}", headers=_auth(token))
    assert res.status_code == 200

    body = client.get("/api/records", headers=_auth(token)).get_json()
    assert body["total"] == 0                       # 列表看不见了

    # 库里还在（软删除本质）
    conn = db.get_conn()
    flag = conn.execute("SELECT is_deleted FROM records WHERE id = %s", (rid,)).fetchone()[0]
    assert flag == 1


def test_delete_other_users_record_404(client):
    token_a = _token(client, "alice")
    token_b = _token(client, "bob")
    cat_a = _first_category_id(client, token_a)
    rid = _add(client, token_a, cat_id=cat_a).get_json()["id"]

    assert client.delete(f"/api/records/{rid}", headers=_auth(token_b)).status_code == 404
    # A 的账毫发无损
    assert client.get("/api/records", headers=_auth(token_a)).get_json()["total"] == 1


# ---- 分类列表 ----
def test_categories_list_only_own(client):
    """分类列表同样隔离：B 看不到 A 的自定义分类（这里用预置分类验证数量一致即可）"""
    _token(client, "alice")
    token_b = _token(client, "bob")
    res = client.get("/api/categories", headers=_auth(token_b))
    assert res.status_code == 200
    cats = res.get_json()
    assert len(cats) == 8                           # 预置 8 个
    assert all(c["kind"] in ("income", "expense") for c in cats)


def test_categories_require_auth(client):
    assert client.get("/api/categories").status_code == 401
