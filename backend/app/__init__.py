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

# 前端打包产物目录（npm run build 的输出）；不存在时仍可纯 API 运行
DIST_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "frontend", "dist",
)


def create_app(testing=False):
    # static_folder=None：禁用 Flask 自动静态路由。它默认注册 /<path:filename>
    # 会与 SPA 回退路由撞车（/login 被它接走去找名为 login 的文件 → 404）。
    # 改为自己精确声明：/assets/ 走静态，其余回退 index.html
    static_ok = os.path.isdir(DIST_DIR)
    app = Flask(__name__, static_folder=None)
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

    # ---- 前端托管（生产模式）----
    if static_ok:
        from flask import send_from_directory

        @app.get("/assets/<path:filename>")
        def assets(filename):
            return send_from_directory(os.path.join(DIST_DIR, "assets"), filename)

        @app.get("/")
        def index():
            return send_from_directory(DIST_DIR, "index.html")

        # SPA 回退：/login 等前端路由在服务器上没有对应文件，统一交给 Vue Router
        @app.get("/<path:path>")
        def spa_fallback(path):
            return send_from_directory(DIST_DIR, "index.html")

    return app
