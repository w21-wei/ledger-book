# -*- coding: utf-8 -*-
"""修改密码接口测试：登录态、旧密码验证、强度校验、新旧相同拦截。"""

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


def _register_and_token(client, username="alice", password="oldpass123"):
    res = client.post(
        "/api/auth/register", json={"username": username, "password": password}
    )
    return res.get_json()["token"], password


def _change(client, token, old, new):
    return client.put(
        "/api/auth/password",
        json={"old_password": old, "new_password": new},
        headers={"Authorization": f"Bearer {token}"},
    )


def test_change_password_success_and_login_with_new(client):
    token, old = _register_and_token(client)

    res = _change(client, token, old, "newpass456")
    assert res.status_code == 200

    # 旧密码登录失败，新密码登录成功
    assert client.post("/api/auth/login",
                       json={"username": "alice", "password": old}).status_code == 401
    assert client.post("/api/auth/login",
                       json={"username": "alice", "password": "newpass456"}).status_code == 200


def test_change_password_requires_token(client):
    assert client.put("/api/auth/password",
                      json={"old_password": "x", "new_password": "yyy123"}).status_code == 401


def test_change_password_wrong_old(client):
    token, _ = _register_and_token(client)
    res = _change(client, token, "wrong-old!", "newpass456")
    assert res.status_code == 400
    assert res.get_json()["error"] == "旧密码不正确"


def test_change_password_rejects_weak_new(client):
    token, old = _register_and_token(client)
    assert _change(client, token, old, "123").status_code == 400


def test_change_password_rejects_same_as_old(client):
    token, old = _register_and_token(client)
    res = _change(client, token, old, old)
    assert res.status_code == 400
    assert "相同" in res.get_json()["error"]
