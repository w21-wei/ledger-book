# -*- coding: utf-8 -*-
"""分类蓝图：列表 + 自定义增删。
列表排序：支出类在前（字母序 e < i），同类内按创建时间正序。
删除策略（需求 F3）：删分类不删历史账目 —— 先把该分类下的账目置空引用，
账目列表里会显示"已删分类"，历史金额统计不受影响。
注意每个接口都带 user_id 隔离——M2 的主线纪律。"""

from flask import Blueprint, jsonify, request

from app import db
from app.auth import current_user_id

bp = Blueprint("categories", __name__, url_prefix="/api/categories")


@bp.get("")
def list_categories():
    uid = current_user_id()
    if uid is None:
        return jsonify({"error": "请先登录"}), 401
    conn = db.get_conn()
    rows = conn.execute(
        "SELECT id, name, kind FROM categories WHERE user_id = %s ORDER BY kind, id",
        (uid,),
    ).fetchall()  # ORDER BY kind: expense 在前（字母序 e < i），支出高频排前
    return jsonify([
        {"id": r[0], "name": r[1], "kind": r[2]} for r in rows
    ])


@bp.post("")
def create_category():
    """新增自定义分类。UNIQUE(user_id, name) 保证同一用户内不重名。"""
    uid = current_user_id()
    if uid is None:
        return jsonify({"error": "请先登录"}), 401

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    kind = data.get("kind")
    if not 1 <= len(name) <= 20:
        return jsonify({"error": "分类名长度须在 1~20 个字符之间"}), 400
    if kind not in ("income", "expense"):
        return jsonify({"error": "类型必须是 income 或 expense"}), 400

    conn = db.get_conn()
    if conn.execute(
        "SELECT id FROM categories WHERE user_id = %s AND name = %s", (uid, name)
    ).fetchone():
        return jsonify({"error": "已有同名分类"}), 409

    conn.execute(
        "INSERT INTO categories (user_id, name, kind) VALUES (%s, %s, %s)",
        (uid, name, kind),
    )
    new_id = conn.execute(
        "SELECT id FROM categories WHERE user_id = %s AND name = %s", (uid, name)
    ).fetchone()[0]
    conn.commit()
    return jsonify({"message": "分类已创建", "id": new_id}), 201


@bp.delete("/<int:category_id>")
def delete_category(category_id):
    """删除自定义分类：账目引用先置空（历史保留，显示为'已删分类'）。"""
    uid = current_user_id()
    if uid is None:
        return jsonify({"error": "请先登录"}), 401

    conn = db.get_conn()
    row = conn.execute(
        "SELECT id FROM categories WHERE id = %s AND user_id = %s",
        (category_id, uid),
    ).fetchone()
    if row is None:
        return jsonify({"error": "分类不存在"}), 404   # 404 而非 403：防 id 探测

    # 清理引用：账目保留，category_id 置空（应用层的 ON DELETE SET NULL）
    conn.execute(
        "UPDATE records SET category_id = NULL WHERE category_id = %s AND user_id = %s",
        (category_id, uid),
    )
    conn.execute("DELETE FROM categories WHERE id = %s", (category_id,))
    conn.commit()
    return jsonify({"message": "分类已删除，相关账目保留并标记为'已删分类'"})
