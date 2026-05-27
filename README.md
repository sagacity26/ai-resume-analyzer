# 简历智析 · AI Resume Analyzer

> 基于腾讯云 SCF + DeepSeek的简历解析与岗位匹配后端服务，配套一个轻量级前端。

[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/fastapi-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![Tencent SCF](https://img.shields.io/badge/deploy-Tencent%20FC%203.0-FF6A00.svg)](https://www.aliyun.com/product/fc)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

- **线上演示**：<https://YOUR_USERNAME.github.io/ai-resume-analyzer/> *(部署后替换)*
- **API 地址**：<https://your-fc-url.fcapp.run> *(部署后替换)*
- **API 文档**：`/docs`（Swagger UI）· `/redoc`（ReDoc）

---

## 目录

- [功能特性](#功能特性)
- [架构总览](#架构总览)
- [技术选型](#技术选型)
- [项目结构](#项目结构)
- [快速开始](#快速开始)
- [API 文档](#api-文档)
- [评分算法](#评分算法)
- [缓存设计](#缓存设计)
- [部署指南](#部署指南)
- [测试](#测试)
- [可改进方向](#可改进方向)

---

## 功能特性

| 模块 | 说明 | 状态 |
|---|---|---|
| 简历上传与解析 | PDF 上传、多页文本提取、清洗与规范化 | ✅ |
| 关键信息提取 | LLM 抽取姓名/电话/邮箱/地址/求职意向/工作经历等 | ✅ |
| 岗位 JD 分析 | LLM 从 JD 抽取硬性/加分技能、最低年限、关键词 | ✅ |
| 匹配评分 | 规则四维度 + LLM 定性评分混合 | ✅ |
| Redis 缓存 | 简历级 + 匹配级两层缓存，可降级 | ✅ |
| 前端页面 | React + Tailwind，支持拖拽上传与结果可视化 | ✅ |
| 错误处理 | 自定义异常 → 统一 JSON 错误响应 | ✅ |
| JSON 结构化日志 | 兼容阿里云 SLS 索引 | ✅ |
| 自动重试 | LLM 调用 tenacity 指数退避 | ✅ |

---

## 架构总览

```
┌─────────────────┐       ┌──────────────────────────────────────┐
│   浏览器前端     │       │       腾讯云 SCF（Serverless Cloud Function）          │
│  GitHub Pages   │──HTTPS─▶  Web Function（uvicorn + FastAPI）   │
│  React + Vite   │       │                                       │
└─────────────────┘       │  ┌──────────┐   ┌────────────────┐   │
                          │  │  PDF 解析 │   │  DeepSeek DeepSeek  │   │
                          │  │ pdfplumber│   │  via DeepSeek │   │
                          │  └──────────┘   └────────────────┘   │
                          │       │                  │            │
                          │       ▼                  ▼            │
                          │  ┌──────────────────────────────┐    │
                          │  │   评分引擎（规则 + LLM 混合） │    │
                          │  └──────────────────────────────┘    │
                          │              │                        │
                          └──────────────┼────────────────────────┘
                                         ▼
                                ┌─────────────────┐
                                │  Upstash Redis │
                                │  （两层缓存）    │
                                └─────────────────┘
```

**请求流（上传简历）：**

```
Client ──▶ FC HTTP 触发器 ──▶ FastAPI
                                  │
                                  ├─ 1. 校验（PDF 头 + 大小）
                                  ├─ 2. SHA256(content) → resume_id
                                  ├─ 3. Redis GET resume:{id}  ┐
                                  │                            │ 命中 → 返回缓存
                                  ├─ 4. pdfplumber 提取文本 ◀──┘ 未命中
                                  ├─ 5. 文本清洗（NFKC + 空白合并）
                                  ├─ 6. DeepSeek JSON 模式抽取（Pydantic 校验）
                                  └─ 7. Redis SET resume:{id} TTL=24h
```

---

## 技术选型

| 层 | 选型 | 理由 |
|---|---|---|
| 后端框架 | **FastAPI 0.115** | 异步、自动 OpenAPI、Pydantic 集成、FC Web Function 友好 |
| ASGI Server | **Uvicorn** | 标准选型，FC Web Function 推荐 |
| PDF 解析 | **pdfplumber + pypdf** | 主用 pdfplumber（中文/表格友好），pypdf 兜底 |
| LLM | **DeepSeek deepseek-chat** | 阿里云原生、内网调用稳定、JSON 模式可用 |
| LLM SDK | **openai 1.51 (compat 模式)** | 一套 SDK 兼容 OpenAI / DeepSeek / OpenRouter |
| 数据校验 | **Pydantic v2** | LLM 输出强约束、自动生成 JSON Schema 给 prompt |
| 重试 | **tenacity** | 指数退避，区分可重试异常 |
| 缓存 | **Upstash Redis** | TTL 与原子操作；无配置时静默降级到 no-op |
| 部署 | **FC 3.0 Web Function** | 无需 Mangum 适配，标准 ASGI 即可 |
| IaC | **Serverless Devs (s.yaml)** | 阿里云官方 CLI，单文件描述部署 |
| 日志 | **python-json-logger** | 单行 JSON，SLS 索引友好 |
| 前端 | **Vite + React 18 + TS** | 快、类型安全、构建产物适配 Pages |
| 样式 | **Tailwind CSS 3** | 原子化、可控、避免运行时 CSS-in-JS 成本 |

---

## 项目结构

```
ai-resume-analyzer/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI 入口、中间件、错误处理
│   │   ├── config.py               # pydantic-settings 配置
│   │   ├── api/                    # 路由层
│   │   │   ├── routes_health.py
│   │   │   ├── routes_resume.py    # POST /api/v1/resume/upload
│   │   │   └── routes_match.py     # POST /api/v1/match
│   │   ├── services/               # 业务层
│   │   │   ├── pdf_parser.py       # PDF → text
│   │   │   ├── llm_client.py       # DeepSeek wrapper + 重试 + 校验
│   │   │   ├── resume_extractor.py # text → ResumeData
│   │   │   ├── jd_analyzer.py      # JD → JobRequirements
│   │   │   ├── matcher.py          # 评分核心
│   │   │   └── cache.py            # Redis + 降级
│   │   ├── schemas/                # Pydantic 模型（API + LLM 契约）
│   │   ├── core/                   # 异常、日志
│   │   └── utils/                  # hashing, text cleaning
│   ├── tests/                      # pytest smoke tests
│   ├── requirements.txt
│   └── s.yaml                      # Serverless Devs 部署描述
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/             # 4 个组件：Upload/Detail/Matcher/Result
│   │   ├── api/client.ts           # 类型化 fetch 封装
│   │   └── types.ts                # 与后端 schemas 镜像
│   └── package.json
├── .github/workflows/
│   └── deploy-frontend.yml         # GitHub Pages 自动部署
├── .env.example
└── README.md
```

---

## 快速开始

### 前置要求

- Python ≥ 3.10
- Node.js ≥ 18
- （可选）Redis 6+，用于本地缓存验证

### 后端本地运行

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp ../.env.example .env
# 编辑 .env，填入 DASHSCOPE_API_KEY

uvicorn app.main:app --reload --port 8000
```

打开 <http://localhost:8000/docs> 查看 Swagger UI。

### 前端本地运行

```bash
cd frontend
npm install
# 默认 API 指向同源，本地开发用环境变量指向后端
VITE_API_BASE=http://localhost:8000 npm run dev
```

打开 <http://localhost:5173>。

### 快速冒烟测试

```bash
# 上传简历
curl -F "file=@/path/to/resume.pdf" http://localhost:8000/api/v1/resume/upload

# 匹配岗位（用上一步返回的 resume_id）
curl -X POST http://localhost:8000/api/v1/match \
  -H "Content-Type: application/json" \
  -d '{
    "resume_id": "abc123...",
    "job_description": "高级后端工程师，要求 3 年 Python 经验，熟悉 K8s..."
  }'
```

---

## API 文档

> 所有响应均为 JSON。错误响应统一为 `{ "error": "code", "message": "...", "detail": {...} }`。

### `POST /api/v1/resume/upload`

上传 PDF 简历并返回结构化解析结果。

**请求**：`multipart/form-data`，字段 `file` 为单个 PDF。

**响应** `200`：

```json
{
  "resume_id": "8f3a2b1c9d4e...",
  "cached": false,
  "raw_text_length": 4823,
  "page_count": 2,
  "data": {
    "basic_info": {
      "name": "张三",
      "phone": "+86 138-0000-0000",
      "email": "zhangsan@example.com",
      "address": "上海"
    },
    "job_intent": {
      "target_position": "高级后端工程师",
      "expected_salary": "30-40K"
    },
    "background": {
      "years_of_experience": 5.5,
      "education": [
        { "school": "复旦大学", "degree": "硕士", "major": "计算机科学" }
      ],
      "work_experiences": [...],
      "projects": [...]
    },
    "skills": ["Python", "Kubernetes", "PostgreSQL", "Redis"],
    "summary": "5 年云原生后端经验，主导多个大型微服务架构"
  }
}
```

**错误码**：
- `400 bad_request` — 文件类型错误、超大、为空
- `422 pdf_parse_error` — PDF 损坏或为扫描件
- `502 llm_error` — LLM 服务异常或返回不符合 schema

### `POST /api/v1/match`

将简历与岗位 JD 匹配，返回评分。

**请求体**：

```json
{
  "job_description": "JD 原文，至少 10 字符",
  "resume_id": "可选；上一步返回的 ID（推荐）",
  "resume_data": { /* 可选；直接传入解析后的结构 */ }
}
```

> `resume_id` 与 `resume_data` 至少提供其一。前者会触发匹配级缓存。

**响应** `200`：

```json
{
  "resume_id": "8f3a2b1c9d4e...",
  "cached": false,
  "total_score": 82.4,
  "grade": "B",
  "breakdown": {
    "skill_match": 80.0,
    "experience_match": 100.0,
    "education_match": 100.0,
    "keyword_overlap": 75.0,
    "llm_qualitative": 78.0
  },
  "matched_skills": ["Python", "Kubernetes"],
  "missing_skills": ["Go"],
  "job_requirements": {
    "title": "高级后端工程师",
    "required_skills": ["Python", "Kubernetes", "Go"],
    "preferred_skills": ["分布式系统"],
    "min_years_experience": 3,
    "min_education": "学士",
    "keywords": ["微服务", "云原生", "PostgreSQL"]
  },
  "explanation": "综合匹配度 82.4/100。技能 80、经验 100、学历 100、关键词 75。命中技能：Python, Kubernetes。缺失技能：Go。AI 评估：候选人技术栈与岗位高度契合，缺 Go 但可短期上手。"
}
```

### `GET /healthz`、`GET /readyz`

健康检查（FC 预热与监控）。`readyz` 额外返回 Redis 与 LLM 配置状态。

---

## 评分算法

**核心思路**：规则评分提供可解释、确定性的基线；LLM 评分提供对项目契合度、领域相关性等"软"维度的判断。两者加权融合。

### 规则评分（70%）

| 维度 | 权重 | 计算方式 |
|---|---|---|
| 技能匹配 | 40% | `命中 / 总数 × 100`，preferred_skills 命中再叠加最多 +10 分（封顶 100） |
| 经验匹配 | 25% | 候选人年限 ≥ 岗位最低 → 100；否则按比例 |
| 学历匹配 | 15% | 学历排序 `博士 4 > 硕士 3 > 学士 2 > 大专 1`，达到即满分，否则按比例 |
| 关键词覆盖 | 20% | JD 关键词在简历技能/总结/项目描述中的命中率 |

### LLM 定性评分（30%，加分项）

将（简历画像、岗位要求）打包给 DeepSeek，要求返回 `{ "score": 0-100, "reason": "..." }`。
任何调用失败都会**优雅降级**——返回纯规则分，前端仍然能正常展示。

### 综合分

```
final = rule_score × 0.7 + llm_score × 0.3   （若 LLM 可用）
final = rule_score                            （若 LLM 不可用）
```

### 评级

| 分数 | 评级 |
|---|---|
| ≥ 85 | **A** |
| 70 – 84 | **B** |
| 55 – 69 | **C** |
| < 55 | **D** |

### 为什么不是"纯 LLM 评分"

1. **可解释性**：招聘者需要知道"为什么是 82 分"，规则分项一目了然
2. **稳定性**：LLM 抖动大，纯 LLM 评分跨次可能差 ±10 分
3. **成本**：规则部分零调用，仅 1 次 LLM 用于补充
4. **可降级**：LLM 限流/超时时，系统仍可用

---

## 缓存设计

**两层缓存**，都基于 SHA-256 派生稳定键：

| 缓存 | Key | Value | TTL |
|---|---|---|---|
| 简历级 | `resume:{sha256(pdf_bytes)}` | 解析后的 `ResumeData` + 元数据 | 24h |
| 匹配级 | `match:{resume_id}:{sha256(jd)[:16]}` | 完整 `MatchResponse` | 24h |

**收益**：
- 同一份简历重复上传 → 跳过 PDF 解析 + LLM 抽取（节省 ~10 秒 / ~5k tokens）
- 同一组合（简历 × JD）重复匹配 → 跳过 LLM 评分（节省 ~3 秒 / ~2k tokens）

**降级策略**：`REDIS_URL` 为空或连接失败时，`Cache` 自动变成 no-op，业务代码无感知。

---

## 部署指南

### 后端：腾讯云 SCF（Serverless Cloud Function）

1. **安装 Serverless Framework**

```bash
   npm install -g serverless
```

2. **登录腾讯云**

```bash
   cd backend
   serverless login   # 弹出网页扫码授权
```

3. **准备 DeepSeek API Key 和（可选）Upstash Redis URL**

4. **部署**

```bash
   export DASHSCOPE_API_KEY="sk-deepseek-xxx"
   export DASHSCOPE_BASE_URL="https://api.deepseek.com/v1"
   export DASHSCOPE_MODEL="deepseek-chat"
   export REDIS_URL="rediss://default:xxx@xxx.upstash.io:6379"  # 可选
   chmod +x scf_bootstrap
   serverless deploy
```

   部署完成后 CLI 输出 API Gateway URL，类似 `https://service-xxx-xxx.gz.apigw.tencentcs.com/release/`

5. **预热（可选）**：FC 冷启动约 2-5 秒。生产环境可：
   - 在控制台为函数设置 **1 个预留实例**
   - 或部署一个定时触发器每 5 分钟 ping 一次 `/healthz`

### 前端：GitHub Pages

仓库已附带 `.github/workflows/deploy-frontend.yml`，推送到 `main` 自动构建并发布。

**首次配置：**

1. 在仓库 Settings → Pages 选择 source = `GitHub Actions`
2. 在 Settings → Secrets and variables → Actions 添加：
   - `VITE_API_BASE` = 上一步部署得到的 FC URL
3. 推送即触发部署，几分钟后访问 `https://<username>.github.io/<repo>/`

> 别忘了在 FC 函数的环境变量里把 `CORS_ORIGINS` 设为你的 Pages 域名，避免 `*`。

### 本地 Docker（备选）

虽然本项目主打 Serverless，仍可容器化：

```dockerfile
# Dockerfile（示例，可加到仓库根）
FROM python:3.10-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app /app/app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## 配置

所有配置通过环境变量传入（也可放进 `.env`）。

| 变量 | 默认值 | 说明 |
|---|---|---|
| `DASHSCOPE_API_KEY` | *(必填)* | DeepSeek API Key |
| `DASHSCOPE_MODEL` | `deepseek-chat` | 模型名（`qwen-turbo` 更快更便宜） |
| `DASHSCOPE_BASE_URL` | DeepSeek 兼容地址 | 切到其他兼容端点时修改 |
| `LLM_TIMEOUT_SECONDS` | 45 | 单次 LLM 调用超时 |
| `LLM_MAX_RETRIES` | 2 | tenacity 重试次数 |
| `REDIS_URL` | 空 | `redis://:pwd@host:6379/0`；为空则缓存禁用 |
| `CACHE_TTL_SECONDS` | 86400 | 缓存 TTL（24h） |
| `CORS_ORIGINS` | `*` | 逗号分隔的允许源列表 |
| `MAX_UPLOAD_MB` | 10 | 上传体积上限 |
| `LOG_LEVEL` | INFO | 日志级别 |

---

## 测试

```bash
cd backend
pytest -v
```

仓库内自带 6 个 smoke test，覆盖：
- 文本清洗与归一化
- SHA256 工具函数
- 匹配算法的边界情况（满分、缺失技能、空 JD）

这些测试**不调用 LLM**，可在 CI 中无依赖运行。LLM 相关的集成测试建议另写并通过 `pytest -m integration` 隔离。

---

## 可改进方向

按 ROI 排序（如果还有时间）：

1. **流式响应**：长简历的 LLM 抽取可改用 SSE 流式返回，前端边展示边填充
2. **结构化 prompt 模板化**：把 prompt 提取到 `prompts/` 目录，便于 A/B 测试
3. **OCR 支持**：用 PaddleOCR 处理扫描件 PDF（代价是镜像增大 ~300 MB，考虑用 FC Custom Container）
4. **批量评分**：`POST /api/v1/match/batch` 接收 N 份简历对 1 个 JD，做并发匹配 + 排序返回
5. **向量召回**：把简历入库到 AnalyticDB / Tair Vector，先做粗排再用 LLM 精排
6. **审计日志**：把每次匹配的 score breakdown 落库，做长期质量分析
7. **PII 脱敏**：日志里默认遮罩姓名/电话/邮箱（核心逻辑已经避开打印 PII，但还可以加 logging filter 兜底）
8. **多语言**：英文简历 + 中文 JD 的混合场景测试
9. **前端鉴权**：当前 API 是公开的，演示足够；生产需要 API Key 或 JWT

---

## 关于工程化

- **错误处理**：自定义 `AppError` 体系 → 所有错误都是清晰的 JSON
- **日志**：JSON 结构化，FC SLS 自动索引
- **Git**：建议按模块分小 commit，例：`feat(backend): pdf parser with fallback`、`feat(matcher): rule + LLM hybrid scoring`、`fix(cache): graceful degradation when redis unreachable`
- **不打印 PII**：所有 logger.info 都避免输出原始电话、邮箱、姓名
- **不存原始 PDF**：内存中处理，处理完即释放

---

## License

MIT — see [LICENSE](LICENSE).

## Author

**YOUR_NAME** · <YOUR_EMAIL@example.com>

提交于 24 小时编程挑战。
