# -*- coding: utf-8 -*-
"""账目的修改与软删除。越权防线再次出场：
改/删之前必须先确认"这条账属于当前登录人"，否则可以拿别人账目的 id 来改。"""

from flask import Blueprint, jsonify, request

from app import db
from app.auth import current_user_id

bp = Blueprint("record_ops", __name__, url_prefix="/api/records")


@bp.put("/<int:record_id>")
def update_record(record_id):
    uid = current_user_id()
    if uid is None:
        return jsonify({"error": "请先登录"}), 401

    data = request.get_json(silent=True) or {}
    try:
        amount = round(float(data.get("amount")), 2)
    except (TypeError, ValueError):
        return jsonify({"error": "金额必须是数字"}), 400
    if amount <= 0 or amount > 99999999:
        return jsonify({"error": "金额必须在 0 ~ 99999999 之间"}), 400

    note = (data.get("note") or "").strip()[:100]
    category_id = data.get("category_id")
    if not isinstance(category_id, int):
        return jsonify({"error": "必须选择分类"}), 400

    conn = db.get_conn()
    # 越权防线一：分类必须属于当前用户
    cat = conn.execute(
        "SELECT kind FROM categories WHERE id = %s AND user_id = %s",
        (category_id, uid),
    ).fetchone()
    if cat is None:
        return jsonify({"error": "分类不存在或不属于你"}), 400

    # 越权防线二：账目必须属于当前用户（不带 user_id 条件就是全库改人）
    row = conn.execute(
        "SELECT id FROM records WHERE id = %s AND user_id = %s AND is_deleted = 0",
        (record_id, uid),
    ).fetchone()
    if row is None:
        return jsonify({"error": "账目不存在"}), 404  # 404 而非 403：不向陌生人确认"这条账存在"

    conn.execute(
        "UPDATE records SET amount = %s, note = %s, category_id = %s, kind = %s"
        " WHERE id = %s AND user_id = %s",
        (amount, note, category_id, cat[0], record_id, uid),
    )
    conn.commit()
    return jsonify({"message": "修改成功"})


@bp.delete("/<int:record_id>")
def delete_record(record_id):
    """软删除：is_deleted=1，数据还在库里（回收站/统计排除它）。"""
    uid = current_user_id()
    if uid is None:
        return jsonify({"error": "请先登录"}), 401

    conn = db.get_conn()
    row = conn.execute(
        "SELECT id FROM records WHERE id = %s AND user_id = %s AND is_deleted = 0",
        (record_id, uid),
    ).fetchone()
    if row is None:
        return jsonify({"error": "账目不存在"}), 404

    conn.execute(
        "UPDATE records SET is_deleted = 1 WHERE id = %s AND user_id = %s",
        (record_id, uid),
    )
    conn.commit()
    return jsonify({"message": "已移入回收站"})
