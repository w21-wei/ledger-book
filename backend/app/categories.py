# -*- coding: utf-8 -*-
"""分类蓝图：当前用户的分类列表（前端下拉框数据源）。
【主分支紧急修复】调整列表排序：支出类在前，同类内按创建时间正序。
注意每个接口都带 user_id 隔离——M2 的主线纪律。"""

from flask import Blueprint, jsonify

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
