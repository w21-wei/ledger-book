# -*- coding: utf-8 -*-
"""认证蓝图：注册 / 登录 / JWT 签发与校验。
安全三原则（本项目实战）：
1. 密码只存 bcrypt 哈希（自带盐，慢速哈希专防暴力破解）
2. JWT 载荷只放非敏感信息（user_id、用户名），签名防篡改，2 小时过期
3. 错误信息模糊化（登录失败统一说"用户名或密码错误"，不泄露哪个错了）"""

import datetime

import bcrypt
import jwt
from flask import Blueprint, current_app, jsonify, request

from app import db

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

# 注册时给新用户预置的分类（F3 需求）
DEFAULT_CATEGORIES = [
    ("餐饮", "expense"), ("交通", "expense"), ("购物", "expense"),
    ("居住", "expense"), ("娱乐", "expense"),
    ("工资", "income"), ("理财", "income"), ("其他", "expense"),
]


def make_token(user_id, username):
    """签发 JWT：payload + 签名 + 过期时间，2 小时后失效。
    注意：JWT 规范要求 sub 必须是字符串（PyJWT 2.10+ 强制校验），存 str(user_id)。"""
    payload = {
        "sub": str(user_id),
        "username": username,
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=2),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm="HS256")


def current_user_id():
    """从请求头的 Bearer 令牌解出当前用户 id；无效/过期返回 None。
    后续所有受保护接口的第一行都是：uid = current_user_id()，None 就 401。"""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    try:
        payload = jwt.decode(
            header[7:], current_app.config["JWT_SECRET"], algorithms=["HS256"]
        )
        return int(payload["sub"])
    except (jwt.PyJWTError, ValueError, KeyError):
        return None  # 过期、签名不对、格式错，统一按未登录处理


@bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    if len(username) < 2 or len(password) < 6:
        return jsonify({"error": "用户名至少 2 个字符，密码至少 6 位"}), 400

    pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    conn = db.get_conn()
    # 先查后插：用户名重复直接 409（教学项目量级下够用；
    # 高并发场景应靠 UNIQUE 约束 + 捕获唯一冲突异常）
    if conn.execute("SELECT id FROM users WHERE username = %s", (username,)).fetchone():
        return jsonify({"error": "用户名已被占用"}), 409
    conn.execute(
        "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
        (username, pw_hash),
    )
    user_id = conn.execute(
        "SELECT id FROM users WHERE username = %s", (username,)
    ).fetchone()[0]
    # 预置默认分类
    for name, kind in DEFAULT_CATEGORIES:
        conn.execute(
            "INSERT INTO categories (user_id, name, kind) VALUES (%s, %s, %s)",
            (user_id, name, kind),
        )
    conn.commit()
    return jsonify({"message": "注册成功", "token": make_token(user_id, username),
                    "username": username}), 201


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    conn = db.get_conn()
    row = conn.execute(
        "SELECT id, password_hash FROM users WHERE username = %s", (username,)
    ).fetchone()

    # 不存在和密码错都返回同一句话（不给撞库者提供线索）
    if row is None or not bcrypt.checkpw(password.encode("utf-8"), row[1].encode("utf-8")):
        return jsonify({"error": "用户名或密码错误"}), 401

    return jsonify({"message": "登录成功", "token": make_token(row[0], username),
                    "username": username})


@bp.put("/password")
def change_password():
    """修改密码：登录态 + 旧密码验证 + 新密码强度校验。
    安全要点：不验证旧密码的话，任何拿到已解锁设备的人都能直接霸占账号。"""
    uid = current_user_id()
    if uid is None:
        return jsonify({"error": "请先登录"}), 401

    data = request.get_json(silent=True) or {}
    old_password = data.get("old_password") or ""
    new_password = data.get("new_password") or ""
    if len(new_password) < 6:
        return jsonify({"error": "新密码至少 6 位"}), 400

    conn = db.get_conn()
    row = conn.execute(
        "SELECT password_hash FROM users WHERE id = %s", (uid,)
    ).fetchone()
    if row is None or not bcrypt.checkpw(old_password.encode("utf-8"), row[0].encode("utf-8")):
        return jsonify({"error": "旧密码不正确"}), 400
    if bcrypt.checkpw(new_password.encode("utf-8"), row[0].encode("utf-8")):
        return jsonify({"error": "新密码不能与旧密码相同"}), 400

    new_hash = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    conn.execute("UPDATE users SET password_hash = %s WHERE id = %s", (new_hash, uid))
    conn.commit()
    return jsonify({"message": "密码修改成功，下次登录请使用新密码"})
