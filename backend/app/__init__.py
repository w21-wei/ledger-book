# -*- coding: utf-8 -*-
"""应用工厂（application factory）：
不直接在模块顶层建 Flask app，而是提供 create_app() 函数。
好处：测试可以为每个用例造一个干净的 app 实例（成绩系统踩过全局状态的坑）。"""

import os

from flask import Flask, jsonify
from dotenv import load_dotenv

load_dotenv()  # 读取 backend/.env（JWT_SECRET 等）

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import db


def create_app(testing=False):
    app = Flask(__name__)
    app.config["TESTING"] = testing
    # JWT 签名密钥：从环境读，绝不写死（测试时可用固定值）
    app.config["JWT_SECRET"] = os.environ.get("JWT_SECRET", "dev-only-secret")

    with app.app_context():
        db.ensure_schema()

    # ---- 健康检查：部署监控的标准做法 ----
    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    # ---- 蓝图注册处（M1 逐步加入：auth → records → categories → stats） ----
    from app import auth
    app.register_blueprint(auth.bp)

    from app import records
    app.register_blueprint(records.bp)

    from app import record_ops
    app.register_blueprint(record_ops.bp)

    from app import categories
    app.register_blueprint(categories.bp)

    from app import stats
    app.register_blueprint(stats.bp)

    return app
