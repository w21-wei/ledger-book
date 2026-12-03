# -*- coding: utf-8 -*-
"""分类管理测试：增删规则 + 越权防线 + 删除时的引用清理。"""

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


def _add_record(client, token, cat_id, amount=10):
    return client.post(
        "/api/records",
        json={"amount": amount, "kind": "expense", "note": "t",
              "spent_on": "2026-12-03", "category_id": cat_id},
        headers=_auth(token),
    )


# ---- 新增 ----
def test_create_category_success(client):
    token = _token(client, "alice")
    res = client.post("/api/categories",
                      json={"name": "宠物", "kind": "expense"},
                      headers=_auth(token))
    assert res.status_code == 201
    assert res.get_json()["id"] > 0

    # 列表里能看见（预置 8 + 新 1 = 9）
    cats = client.get("/api/categories", headers=_auth(token)).get_json()
    assert len(cats) == 9
    assert any(c["name"] == "宠物" for c in cats)


def test_create_category_duplicate_409(client):
    token = _token(client, "alice")
    res = client.post("/api/categories",
                      json={"name": "餐饮", "kind": "expense"},
                      headers=_auth(token))
    assert res.status_code == 409


def test_create_category_rejects_bad_input(client):
    token = _token(client, "alice")
    assert client.post("/api/categories", json={"name": "", "kind": "expense"},
                       headers=_auth(token)).status_code == 400
    assert client.post("/api/categories", json={"name": "a" * 21, "kind": "expense"},
                       headers=_auth(token)).status_code == 400
    assert client.post("/api/categories", json={"name": "Test", "kind": "other"},
                       headers=_auth(token)).status_code == 400


def test_create_category_requires_auth(client):
    assert client.post("/api/categories", json={"name": "x", "kind": "expense"}).status_code == 401


# ---- 删除 ----
def test_delete_category_keeps_records(client):
    """核心用例：删分类后账目保留，引用置空（列表显示'已删分类'）"""
    token = _token(client, "alice")
    cats = client.get("/api/categories", headers=_auth(token)).get_json()
    cat_id = next(c["id"] for c in cats if c["name"] == "餐饮")
    _add_record(client, token, cat_id, amount=88)

    res = client.delete(f"/api/categories/{cat_id}", headers=_auth(token))
    assert res.status_code == 200

    # 分类没了
    cats = client.get("/api/categories", headers=_auth(token)).get_json()
    assert not any(c["name"] == "餐饮" for c in cats)

    # 账目还在，category 变成"已删分类"
    body = client.get("/api/records", headers=_auth(token)).get_json()
    assert body["total"] == 1
    assert body["records"][0]["category"] == "已删分类"
    assert body["records"][0]["amount"] == 88.0     # 历史金额无损


def test_delete_other_users_category_404(client):
    token_a = _token(client, "alice")
    token_b = _token(client, "bob")
    cats_a = client.get("/api/categories", headers=_auth(token_a)).get_json()

    res = client.delete(f"/api/categories/{cats_a[0]['id']}", headers=_auth(token_b))
    assert res.status_code == 404
    # A 的分类毫发无损
    assert len(client.get("/api/categories", headers=_auth(token_a)).get_json()) == 8
