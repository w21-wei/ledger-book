# 💰 记账本（ledger-book）需求文档 v1

> 目标：做一个能长期自己用的记账工具，同时补齐知识图谱的三个薄弱区：
> Composition API、Vue Router、JWT 认证。

## 一、功能需求（按用户故事描述）

### F1 登录/注册（本项目的认证升级战场）
- 注册：用户名 + 密码（bcrypt 哈希存储，绝不明文）
- 登录：成功后服务端签发 **JWT 令牌**（有效期 2 小时）
- 前端：令牌存 localStorage，之后每个 API 请求在 `Authorization: Bearer <token>` 头里携带
- 退出：前端丢弃令牌即可（无状态认证，服务端不存会话）
- 登录守卫：未登录访问任何页面 → 自动跳转登录页（Vue Router 的 beforeEach）

### F2 记一笔账（核心 CRUD）
- 字段：金额（必填，>0，两位小数）、类型（收入/支出）、分类（餐饮/交通/购物/工资/…）、备注（选填，≤100 字）、日期（默认今天，可选过去日期）
- 列表页：按日期倒序，分页（沿用成绩系统的服务端分页信封格式）
- 修改：点条目进入编辑（行内或弹窗）
- 删除：软删除进回收站（沿用已掌握的模式）

### F3 分类管理
- 预置 8 个默认分类（用户注册时自动创建）
- 支持自定义增删分类（删分类不删历史账目，账目标记"已删分类"）

### F4 统计与图表（新知识：ECharts + 日期查询）
- 月度总览：本月收入合计 / 支出合计 / 结余
- 分类占比饼图：本月支出按分类汇总（SQL GROUP BY + 前端饼图）
- 30 天趋势折线图：每日支出总额（SQL 按日聚合 GROUP BY DATE）
- 月份切换：上一月/下一月按钮（SQL BETWEEN 月初和月末）

## 二、数据模型（三张表）

```sql
users      (id, username UNIQUE, password_hash, created_at)
categories (id, user_id→users, name, kind: 'income'|'expense')
records    (id, user_id→users, category_id→categories, amount DECIMAL,
            kind, note, spent_on DATE, is_deleted, created_at)
```

关键设计点（和成绩系统的差异）：
- **多用户数据隔离**：所有查询必须带 `WHERE user_id = 当前登录人`——成绩系统是单用户的，这是新挑战
- **DECIMAL 而非 REAL**：钱的计算不能用浮点数（0.1+0.2≠0.3 问题）

## 三、技术栈

| 层 | 选型 | 相对成绩系统的变化 |
|---|---|---|
| 前端 | Vue 3.5 + Vite | **Composition API（`<script setup>`）** 全面替代 Options API |
| 路由 | **Vue Router 4** | 新增：多页面 + 登录守卫 |
| 图表 | **ECharts 5** | 新增 |
| 后端 | Flask + Blueprint | 按资源拆模块（auth/records/categories/stats） |
| 认证 | **PyJWT + bcrypt** | 替代 Basic Auth |
| 数据库 | PostgreSQL（Neon） | 沿用 db.py 双后端抽象层（直接复制改造） |
| 测试 | pytest + vitest | 沿用方法论 |

## 四、里程碑（每期都是可运行的完整增量）

- **✅ M1 骨架**：前后端脚手架 + 注册/登录 + JWT 全链路跑通 + 路由守卫
- **✅ M2 记账 CRUD**：记一笔/列表/改/删 + 分页 + 多用户隔离测试
- **✅ M3 统计图表**：月度总览 + 饼图 + 折线图 + 月份切换 + 记账后自动刷新
- **✅ M4 上线**：GitHub 推送 + 公网部署（PythonAnywhere）+ Flask 托管前端

## 五、验收标准

- [x] 注册新用户 → 记 5 笔账 → 图表正确汇总
- [x] 第二个用户登录 → 看不到第一个用户的任何账目（隔离，测试覆盖）
- [x] JWT 过期后操作 → 自动跳回登录页而不是报错白屏（current_user_id 统一 401 → api.js 踢回）
- [x] 手机访问可用（响应式）
- [x] 28 个后端测试 + 全部接口隔离校验
