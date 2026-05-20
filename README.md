# AI 竞品分析系统

基于多智能体协作的自动化竞品分析平台，通过 7 个专业化 AI Agent 协同工作，实现从竞品发现、信息搜索、分析验证到报告生成的全流程自动化。

## 主要功能

- **智能竞品发现** — 根据产品信息自动识别直接竞品、间接竞品和替代方案
- **多维度深度分析** — 覆盖产品定位、核心功能、商业模式、用户评价等 11+ 分析维度
- **证据验证与追溯** — 每条分析结论均绑定证据来源，支持 6 项验证检查和 TraceMap 全链路追溯
- **流式实时交互** — 基于 SSE 的流式推送，实时展示 Agent 执行进度、搜索结果和分析结论
- **结构化报告生成** — 自动生成包含 9 个章节的专业竞品分析报告（Markdown/HTML）
- **双模式输入** — 支持"自动发现竞品"和"指定竞品"两种分析模式

## 系统架构

```
Competitor Finder → Planner → Search → Analysis → Verifier → Review → Report
```

7 个智能体通过 LangGraph StateGraph 编排，形成线性流水线，每个节点处理特定任务并通过统一状态对象传递数据。

| Agent             | 职责                 |
| ----------------- | ------------------ |
| Competitor Finder | 根据产品信息自动发现竞品       |
| Planner           | 制定分析计划，生成搜索任务      |
| Search            | 并行搜索，获取网页内容        |
| Analysis          | 提取可验证的分析声明（Claims） |
| Verifier          | 验证 Claims 可信度，检测幻觉 |
| Review            | 全局质量审核，去重优化        |
| Report            | 生成结构化竞品分析报告        |

## 技术栈

**后端：** Python 3.11+ · FastAPI · LangChain · LangGraph · Tavily Search API · 火山引擎 ARK

**前端：** Vue 3 · Vite · Marked.js · SSE

## 项目结构

```
AI AnalysisSystem/
├── app/                          # 后端应用
│   ├── main.py                   # FastAPI 入口，API 路由与 SSE 流式推送
│   ├── agents/                   # 7 个智能体模块
│   ├── prompts/                  # 各智能体的提示词模板
│   ├── services/                 # LLM 调用服务、报告生成服务
│   ├── tools/                    # 外部工具集成（Tavily、Firecrawl）
│   ├── workflows/                # LangGraph 工作流编排与状态定义
│   └── templates/                # Jinja2 HTML 模板
├── frontend/                     # Vue 3 前端应用
│   └── src/
│       ├── components/           # 7 个 Vue 组件
│       ├── composables/          # 状态管理（useAnalysis）
│       └── services/             # SSE 客户端 API 封装
├── outputs/reports/              # 生成的 HTML 分析报告
├── requirements.txt              # Python 依赖
└── .env                          # 环境变量配置
```

## 安装步骤

### 1. 克隆仓库

```bash
git clone https://github.com/<your-username>/AI-AnalysisSystem.git
cd AI-AnalysisSystem
```

### 2. 后端配置

```bash
# 创建并激活 Conda 环境
conda create -n langchain python=3.11
conda activate langchain

# 安装依赖
pip install -r requirements.txt
```

### 3. 前端配置

```bash
cd frontend
npm install
npm run build
cd ..
```

### 4. 环境变量配置

在项目根目录创建 `.env` 文件：

```env
# 火山引擎 ARK API（必填）
ARK_API_KEY=ark-xxxxx
ARK_BASE_URL=https://ark.cn-beijing.volces.com/api/v3
ARK_MODEL=ep-m-xxxxx

# Tavily 搜索 API（必填）
TAVILY_API_KEY=tvly-dev-xxxxx

# Firecrawl（可选，用于网页深度抓取）
FIRECRAWL_API_KEY=fc-xxxxx
```

> **获取 API Key：**
>
> - 火山引擎 ARK：[火山引擎控制台](https://console.volcengine.com/ark)
> - Tavily：[tavily.com](https://tavily.com/)
> - Firecrawl：[firecrawl.dev](https://www.firecrawl.dev/)

## 使用方法

### 启动服务

```bash
# 确保已激活 Conda 环境
conda activate langchain

# 启动后端服务（同时托管前端静态文件）
python -m app.main
```

服务启动后访问 <http://localhost:8000>

### 前端开发模式

```bash
cd frontend
npm run dev
```

前端开发服务器运行在 <http://localhost:5173，自动代理> API 请求到后端。

### API 接口

| 方法     | 路径                   | 描述               |
| ------ | -------------------- | ---------------- |
| `GET`  | `/api/health`        | 健康检查             |
| `POST` | `/api/analyze`       | 启动竞品分析（SSE 流式响应） |
| `GET`  | `/api/reports`       | 获取报告列表           |
| `GET`  | `/report/{filename}` | 查看指定报告           |

**分析请求示例：**

```json
POST /api/analyze
{
  "product_name": "Cursor",
  "product_description": "AI驱动的代码编辑器",
  "target_users": "开发者",
  "core_features": "AI代码补全、智能重构",
  "mode": "auto",
  "competitors": []
}
```

`mode` 参数说明：

- `"auto"` — 自动发现竞品（Competitor Finder Agent 执行）
- `"specified"` — 使用 `competitors` 字段指定的竞品列表

### SSE 事件类型

| 事件类型       | 说明               |
| ---------- | ---------------- |
| `step`     | 工作流步骤进度，包含节点输出数据 |
| `complete` | 分析完成，包含完整结果      |
| `error`    | 分析出错             |

## 配置说明

### LLM 参数

| Agent             | temperature | max\_tokens | 说明          |
| ----------------- | ----------- | ----------- | ----------- |
| Competitor Finder | 0.3         | 4096        | 竞品发现需要一定创造性 |
| Planner           | 0.1         | 4096        | 任务规划需要精确性   |
| Analysis          | 0.3         | 8192        | 分析需要较大输出空间  |
| Verifier          | 0.2         | 8192        | 验证需要严格性     |
| Review            | 0.2         | 8192        | 审核需要一致性     |
| Report            | 0.3         | 8192        | 报告需要流畅表达    |

### 搜索参数

在 `app/tools/tavily_tool.py` 中可调整：

| 参数               | 默认值          | 说明                        |
| ---------------- | ------------ | ------------------------- |
| `search_depth`   | `"advanced"` | 搜索深度：`basic` / `advanced` |
| `max_results`    | `5`          | 每次搜索返回的最大结果数              |
| `include_answer` | `True`       | 是否包含 AI 摘要                |

## 效果预览图

![分析界面](assets/分析界面.jpeg)

![报告](assets/报告.jpeg)
