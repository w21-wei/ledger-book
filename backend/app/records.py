# -*- coding: utf-8 -*-
"""账目蓝图：记一笔 / 列表查询。
安全核心：**多用户数据隔离** —— 每条 SQL 都带 user_id 条件，
且外键资源（分类）必须校验属于当前用户，否则就是越权漏洞。"""

from flask import Blueprint, jsonify, request

from app import db
from app.auth import current_user_id

bp = Blueprint("records", __name__, url_prefix="/api/records")


def _require_uid():
    """受保护接口的统一入口：令牌无效直接 401。返回 (uid, 错误响应)。"""
    uid = current_user_id()
    if uid is None:
        return None, (jsonify({"error": "请先登录"}), 401)
    return uid, None


@bp.post("")
def create_record():
    uid, err = _require_uid()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    # --- 逐项校验（钱相关的校验永不嫌多） ---
    try:
        amount = round(float(data.get("amount")), 2)
    except (TypeError, ValueError):
        return jsonify({"error": "金额必须是数字"}), 400
    if amount <= 0 or amount > 99999999:
        return jsonify({"error": "金额必须在 0 ~ 99999999 之间"}), 400

    kind = data.get("kind")
    if kind not in ("income", "expense"):
        return jsonify({"error": "类型必须是 income 或 expense"}), 400

    category_id = data.get("category_id")
    if not isinstance(category_id, int):
        return jsonify({"error": "必须选择分类"}), 400

    spent_on = (data.get("spent_on") or "").strip()
    if not spent_on:
        return jsonify({"error": "必须选择日期"}), 400

    note = (data.get("note") or "").strip()[:100]  # 备注超长直接截断

    conn = db.get_conn()
    # --- 越权防线：分类必须属于当前用户 ---
    cat = conn.execute(
        "SELECT kind FROM categories WHERE id = %s AND user_id = %s",
        (category_id, uid),
    ).fetchone()
    if cat is None:
        return jsonify({"error": "分类不存在或不属于你"}), 400
    if cat[0] != kind:
        return jsonify({"error": "分类类型与账目类型不一致（收入账不能挂支出分类）"}), 400

    conn.execute(
        "INSERT INTO records (user_id, category_id, amount, kind, note, spent_on)"
        " VALUES (%s, %s, %s, %s, %s, %s)",
        (uid, category_id, amount, kind, note, spent_on),
    )
    record_id = conn.execute("SELECT MAX(id) FROM records WHERE user_id = %s", (uid,)).fetchone()[0]
    conn.commit()
    return jsonify({"message": "记账成功", "id": record_id}), 201


@bp.get("")
def list_records():
    uid, err = _require_uid()
    if err:
        return err

    # 分页参数（沿用成绩系统的信封格式，前端组件可以无缝迁移经验）
    try:
        page = max(1, int(request.args.get("page", 1)))
        per_page = min(50, max(1, int(request.args.get("per_page", 10))))
    except ValueError:
        return jsonify({"error": "分页参数必须是数字"}), 400

    conn = db.get_conn()
    total = conn.execute(
        "SELECT COUNT(*) FROM records WHERE user_id = %s AND is_deleted = 0", (uid,)
    ).fetchone()[0]
    total_pages = max(1, -(-total // per_page))  # 向上取整

    # 页码越界自动纠正（删除最后一页内容后，当前页可能超出总页数）
    if page > total_pages:
        page = total_pages

    offset = (page - 1) * per_page
    rows = conn.execute(
        """
        SELECT r.id, r.amount, r.kind, r.note, r.spent_on,
               r.category_id,
               COALESCE(c.name, '已删分类') AS category
        FROM records r
        LEFT JOIN categories c ON c.id = r.category_id
        WHERE r.user_id = %s AND r.is_deleted = 0
        ORDER BY r.spent_on DESC, r.id DESC
        LIMIT %s OFFSET %s
        """,
        (uid, per_page, offset),
    ).fetchall()

    records = [
        {"id": r[0], "amount": float(r[1]), "kind": r[2], "note": r[3],
         "spent_on": r[4], "category_id": r[5], "category": r[6]}
        for r in rows
    ]
    return jsonify({"records": records, "total": total,
                    "page": page, "per_page": per_page, "total_pages": total_pages})
