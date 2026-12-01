# -*- coding: utf-8 -*-
"""认证接口测试。关键点：
1. 测试隔离：DATABASE_URL 指向临时 SQLite 文件，跑完删除，永不碰真数据
2. 用 create_app(testing=True) 造干净的 app 实例（应用工厂的价值）
3. JWT 断言：拿到令牌后解开验内容，而不只看状态码"""

import base64
import datetime
import os
import sys
import tempfile

import jwt
import pytest

# 测试环境准备：必须在 import app 之前指向临时 SQLite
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
    app.config["JWT_SECRET"] = "test-secret"
    with app.test_client() as c:
        yield c
    db.reset_cache()
    if os.path.exists(_tmp):
        os.remove(_tmp)


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def register(client, username="alice", password="secret123"):
    return client.post("/api/auth/register", json={"username": username, "password": password})


# ---- 注册 ----
def test_register_success_creates_user_and_default_categories(client):
    res = register(client)
    assert res.status_code == 201
    body = res.get_json()
    assert body["username"] == "alice"
    assert "token" in body

    # 预置 8 个默认分类
    conn = db.get_conn()
    count = conn.execute(
        "SELECT COUNT(*) FROM categories c JOIN users u ON u.id = c.user_id WHERE u.username = %s",
        ("alice",),
    ).fetchone()[0]
    assert count == 8


def test_register_rejects_weak_input(client):
    assert register(client, username="a").status_code == 400          # 用户名太短
    assert register(client, password="123").status_code == 400        # 密码太短


def test_register_duplicate_username_409(client):
    register(client, username="bob")
    res = register(client, username="bob")
    assert res.status_code == 409


def test_password_stored_as_hash_not_plaintext(client):
    register(client, username="carol", password="plaintext-pw")
    row = db.get_conn().execute(
        "SELECT password_hash FROM users WHERE username = %s", ("carol",)
    ).fetchone()
    assert row[0] != "plaintext-pw"           # 绝不明文
    assert row[0].startswith("$2")            # bcrypt 哈希的特征前缀


# ---- 登录 ----
def test_login_success_returns_valid_jwt(client):
    register(client, username="dave", password="secret123")
    res = client.post("/api/auth/login", json={"username": "dave", "password": "secret123"})
    assert res.status_code == 200
    token = res.get_json()["token"]

    # 令牌能解开、内容正确、2 小时过期
    payload = jwt.decode(token, "test-secret", algorithms=["HS256"])
    assert payload["username"] == "dave"
    exp = datetime.datetime.fromtimestamp(payload["exp"], datetime.timezone.utc)
    assert (exp - datetime.datetime.now(datetime.timezone.utc)).total_seconds() <= 2 * 3600


def test_login_wrong_password_generic_message(client):
    register(client, username="erin")
    res = client.post("/api/auth/login", json={"username": "erin", "password": "wrong-pass"})
    assert res.status_code == 401
    assert res.get_json()["error"] == "用户名或密码错误"   # 模糊话术，不泄露哪个错


def test_login_nonexistent_user_same_message(client):
    res = client.post("/api/auth/login", json={"username": "ghost", "password": "whatever"})
    assert res.status_code == 401
    assert res.get_json()["error"] == "用户名或密码错误"   # 与密码错误同一句话


# ---- JWT 校验器 ----
def test_current_user_id_rejects_bad_tokens(client):
    register(client)
    from app.auth import current_user_id

    with client.application.test_request_context(headers={}):
        assert current_user_id() is None                     # 没带头
    with client.application.test_request_context(headers={"Authorization": "Bearer garbage"}):
        assert current_user_id() is None                     # 假令牌
    expired = jwt.encode(
        {"sub": 1, "exp": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=1)},
        "test-secret", algorithm="HS256",
    )
    with client.application.test_request_context(headers={"Authorization": f"Bearer {expired}"}):
        assert current_user_id() is None                     # 过期令牌
