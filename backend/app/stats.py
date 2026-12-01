# -*- coding: utf-8 -*-
"""统计蓝图：月度总览 / 分类占比（饼图）/ 每日趋势（折线图）。
日期过滤的方言差异在此吸收：
  SQLite: spent_on 是 TEXT，用 substr(spent_on, 1, 7) 取 'YYYY-MM'
  PG:     spent_on 是 DATE，用 to_char(spent_on, 'YYYY-MM')
所有统计都排除软删除，且严格限定当前用户。"""

import re

from flask import Blueprint, jsonify, request

from app import db
from app.auth import current_user_id

bp = Blueprint("stats", __name__, url_prefix="/api/stats")


def _month_filter():
    """解析 ?month=YYYY-MM 参数（缺省当月），返回 (月份串, SQL片段)。"""
    month = (request.args.get("month") or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}", month or ""):
        month = __import__("datetime").date.today().strftime("%Y-%m")
    if db.BACKEND == "sqlite":
        return month, "substr(spent_on, 1, 7)"
    return month, "to_char(spent_on, 'YYYY-MM')"


def _require_uid():
    uid = current_user_id()
    if uid is None:
        return None, (jsonify({"error": "请先登录"}), 401)
    return uid, None


@bp.get("")
def monthly_summary():
    """月度总览：收入合计 / 支出合计 / 结余。"""
    uid, err = _require_uid()
    if err:
        return err
    month, col = _month_filter()
    conn = db.get_conn()
    row = conn.execute(
        f"""
        SELECT
            COALESCE(SUM(CASE WHEN kind = 'income'  THEN amount END), 0),
            COALESCE(SUM(CASE WHEN kind = 'expense' THEN amount END), 0)
        FROM records
        WHERE user_id = %s AND is_deleted = 0 AND {col} = %s
        """,
        (uid, month),
    ).fetchone()
    income, expense = float(row[0]), float(row[1])
    return jsonify({"month": month, "income": round(income, 2),
                    "expense": round(expense, 2),
                    "balance": round(income - expense, 2)})


@bp.get("/categories")
def category_breakdown():
    """本月支出按分类汇总（饼图数据）。"""
    uid, err = _require_uid()
    if err:
        return err
    month, col = _month_filter()
    conn = db.get_conn()
    rows = conn.execute(
        f"""
        SELECT COALESCE(c.name, '已删分类') AS name, SUM(r.amount) AS total
        FROM records r
        LEFT JOIN categories c ON c.id = r.category_id
        WHERE r.user_id = %s AND r.is_deleted = 0 AND r.kind = 'expense' AND {col} = %s
        GROUP BY name
        ORDER BY total DESC
        """,
        (uid, month),
    ).fetchall()
    return jsonify([{"category": r[0], "total": float(r[1])} for r in rows])


@bp.get("/daily")
def daily_trend():
    """本月每日支出合计（折线图数据）。无账目的日期由前端补零。"""
    uid, err = _require_uid()
    if err:
        return err
    month, col = _month_filter()
    conn = db.get_conn()
    rows = conn.execute(
        f"""
        SELECT spent_on, SUM(amount) AS total
        FROM records
        WHERE user_id = %s AND is_deleted = 0 AND kind = 'expense' AND {col} = %s
        GROUP BY spent_on
        ORDER BY spent_on
        """,
        (uid, month),
    ).fetchall()
    return jsonify([{"date": r[0], "total": float(r[1])} for r in rows])
