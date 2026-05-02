# Cloud Security Checker v1.1.0 — 云平台安全检查工具

云平台自动化安全基线检查工具。采用双模式分析引擎：本地规则引擎（快速匹配）+ DeepSeek LLM 深度语义分析，并通过对比分析持续优化规则库。

> Cloud platform automated security baseline checking tool. Dual-mode analysis: local rule engine (fast) + DeepSeek LLM deep semantic analysis (slow), with comparison-driven rule optimization.

## 项目结构 / Architecture

```
cloud-security-checker/
├── backend/                    # Django REST API (端口 8000)
│   ├── checker/
│   │   ├── engine/             # 规则引擎 + 对比分析 + 优化建议
│   │   ├── parsers/            # 设备类型检测器
│   │   └── rules/              # YAML 安全规则库（15 种设备类型）
│   ├── tests/                  # pytest 自动化测试
│   └── manage.py
├── frontend/                   # Vue 3 + Vite (端口 3000)
│   └── src/views/              # 仪表盘 / 新建检查 / 检查结果 / 历史记录
├── start.bat                   # 一键启动
├── stop.bat                    # 一键关闭
└── VERSION                     # 1.0.0
```

## 快速开始 / Quick Start

### 1. 安装依赖 / Install Dependencies

```bash
# 后端 Backend
cd backend
pip install -r requirements.txt
python manage.py migrate

# 前端 Frontend
cd frontend
npm install
```

### 2. 环境配置 / Configure Environment

复制 `backend/.env.example` 为 `backend/.env`，填写以下配置：

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DEEPSEEK_API_KEY` | DeepSeek API 密钥 | - |
| `DEEPSEEK_MODEL` | DeepSeek 模型名称 | `deepseek-chat` |
| `RULE_UPDATE_PASSWORD` | 规则库更新密码 | `XP19` |
| `DJANGO_SECRET_KEY` | Django 密钥 | 自动生成 |
| `DJANGO_DEBUG` | 调试模式 | `True` |

### 3. 启动 / Launch

双击 `start.bat` 一键启动，或分别运行：

```bash
# 终端 1 — 后端
cd backend && python manage.py runserver 0.0.0.0:8000

# 终端 2 — 前端
cd frontend && npx vite --host
```

### 4. 访问 / Open

浏览器打开 **http://localhost:3000**

### 5. 关闭 / Stop

双击 `stop.bat` 一键关闭。

## 核心功能 / Features

| 功能 | 说明 |
|---------|-------------|
| 设备类型检测 | 加权正则签名 + LLM 兜底识别，支持 15 种设备类型 |
| 双模式检查 | 规则引擎（快速匹配）+ LLM 深度语义分析 |
| 对比分析 | 左右双面板展示，识别漏报（LLM 发现规则未覆盖）和误报（规则过于严格） |
| 规则持续优化 | 基于 LLM 差异分析生成优化建议，密码鉴权后更新规则库 |
| 风险聚合 | 按分析类型、严重等级筛选查看风险项 |
| 报告导出 | 生成 Markdown 格式报告，支持按分析类型筛选 |
| 历史管理 | 查看、删除历史检查任务 |

## API 接口 / API Endpoints

| 方法 | 端点 | 说明 |
|--------|----------|-------------|
| GET | `/api/tasks/` | 任务列表 |
| POST | `/api/tasks/create-check/` | 创建安全检查（双模式） |
| GET | `/api/tasks/{id}/` | 任务详情（含双结果集） |
| DELETE | `/api/tasks/{id}/` | 删除任务 |
| POST | `/api/tasks/detect/` | 检测设备类型 |
| GET | `/api/tasks/device-types/` | 获取 15 种设备类型 |
| GET | `/api/tasks/{id}/compare/` | 对比规则引擎 vs LLM 结果 |
| GET | `/api/tasks/risks/` | 聚合风险查询 |
| GET | `/api/tasks/{id}/report/` | 导出 Markdown 报告 |
| POST | `/api/tasks/update-rule/` | 更新规则库（需密码） |

## 测试 / Testing

```bash
cd backend
pytest tests/test_v1_api.py -v --tb=short
```

共 24 条测试用例，覆盖：设备类型、检测、检查创建、任务 CRUD、对比分析、风险聚合、报告导出、删除、规则更新认证。

测试报告：`backend/test_report.md` | JUnit XML：`backend/test_report.xml`

## 技术栈 / Tech Stack

| 层级 | 技术 |
|------|------|
| 后端框架 | Django 5.2 + Django REST Framework 3.15 |
| 规则引擎 | PyYAML 解析 + 条件树匹配 |
| LLM 集成 | OpenAI SDK（兼容 DeepSeek API） |
| 前端框架 | Vue 3 Composition API + Vite 5 |
| 路由/请求 | Vue Router 4 + Axios |
| 测试框架 | pytest 8 + pytest-django |
