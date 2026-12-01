# -*- coding: utf-8 -*-
"""本地开发启动入口：5001 端口（5000 留给成绩系统）。"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(port=5001, debug=True)
