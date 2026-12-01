# 记账本部署手册（PythonAnywhere 免费 + SQLite）

> 线上地址：https://gl123.pythonanywhere.com （2026-12-01 上线）
> 架构：Flask create_app() 工厂 + JWT + SQLite（db.py 双后端，无 DATABASE_URL 即 SQLite）

## 部署结构

```
/home/gl123/ledger-book/
├── backend/
│   ├── app/            # Flask 包（蓝图：auth/records/record_ops/categories/stats）
│   ├── ledger.db       # 云端数据库（首次启动自动创建）
│   └── requirements.txt
└── frontend/dist/      # Vite 打包产物（由 Flask 托管 + SPA 回退）
```

## WSGI 配置（与成绩系统的两处关键差异）

```python
import os
os.environ["JWT_SECRET"] = "..."            # 差异1：必须设，否则用开发默认密钥
import sys
path = '/home/gl123/ledger-book/backend'    # app 包所在的父目录
if path not in sys.path:
    sys.path.insert(0, path)
from app import create_app
application = create_app()                  # 差异2：调用工厂函数，而非 import app
```

注意：**不设 DATABASE_URL**（免费版连不了外部数据库，走 SQLite）。

## 平台限制与切换

- 免费版只有 1 个 Web 应用位。当前指向 ledger-book；
  成绩系统代码完整保留在 `~/score-system`，切回只需恢复其 WSGI 内容
  （备份在 `~/wsgi_backup_score.py`）并把 Source code 改回 `/home/gl123/score-system`

## 升级部署流程

1. 本地 `npm run build` + 重打 `deploy-ledger.zip`（backend/app + requirements.txt + frontend/dist）
2. 上传 → `unzip -o ~/deploy-ledger.zip -d ~/ledger-book`
3. Reload → 浏览器 Ctrl+F5

## 踩坑记录

1. Flask `static_url_path=""` 自动注册 `/<path:filename>` 静态路由，
   与 SPA 回退路由撞车 → /login 被劫持 404。解法：static_folder=None 禁用，
   精确声明 /assets/ 一条静态路由（app/__init__.py 有注释）
2. WSGI 入口必须调用 `create_app()` 而不是 import 现成 app 对象
3. SQLite 跨线程：check_same_thread=False（Flask 每请求一线程）
