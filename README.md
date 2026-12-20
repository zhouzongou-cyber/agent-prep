# AI 招聘助手后端（FastAPI + DeepSeek + SQLite + Function Calling）

一个基于 FastAPI 和 DeepSeek API 的轻量级 AI Agent 后端服务，支持非结构化招聘 JD 提取、SQLite 持久化存储，以及基于 Function Calling 的自然语言查库问答。

## 核心功能
- **结构化信息提取（`POST /extract-jd`）**：调用 DeepSeek JSON Mode 提取招聘文案中的公司、岗位与技能列表，通过 Pydantic 进行严格数据校验后写入 SQLite。
- **岗位列表查询（`GET /jobs`）**：按最新优先顺序返回本地数据库中的全部岗位记录。
- **Agent 智能问答（`POST /ask`）**：基于 Function Calling 自动判断是否调用本地数据库查询工具（`search_jobs_by_skill` / `get_all_jobs`），并返回 `tool_used` 提升调用过程的可观测性。
- **健康检查（`GET /health`）**：用于确认后端服务运行状态。

## 技术栈
- **后端框架**：FastAPI、Uvicorn、Pydantic
- **大模型与 Agent**：OpenAI SDK（兼容 DeepSeek API）、Function Calling
- **数据存储**：SQLite3（参数化查询防 SQL 注入）
- **工程规范**：`python-dotenv` 密钥隔离、`.gitignore` 敏感文件与缓存排除

## 本地启动
1. 克隆仓库并创建虚拟环境：
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt