# llm_examples

大模型应用开发案例合集。每个子目录都是一个**可独立运行的最小示例**，覆盖 SSE 实时推送、多智能体协作、Agent + Skill、模型批量处理、网页采集、Vibe Coding 桌面工具，以及一个完整的大型 RAG 项目。

各项目均自带上手说明，本文件只做总览与导航。想直接跑起来，挑一个目录进去看它的 `README.md` 即可。

> ⚠️ 本仓库仅用于学习与技术研究。示例中的第三方接口、模型密钥、采集脚本请自行遵守对应服务条款与法律法规，不要用于商业用途或高频请求。

---

## 项目一览

| 项目 | 一句话说明 | 核心技术 | 难度 |
| --- | --- | --- | --- |
| 🏥 [rag-medical-demo](https://github.com/wxh-world/rag-medical-demo) | 健康医学科普 RAG 问答系统（**独立仓库**） | FastAPI / LangGraph / Milvus / BGE-M3 / SSE | ⭐⭐⭐⭐ |
| [FastAPI_SSE](./FastAPI_SSE) | 前后端 SSE 实时推送最小闭环 | FastAPI / StreamingResponse / EventSource | ⭐⭐ |
| [ai_teaching_agent_team](./ai_teaching_agent_team) | 四智能体协作生成学习资料包 | agno / Streamlit / 智谱 GLM | ⭐⭐⭐ |
| [multi-skill-agent](./multi-skill-agent) | 一个 Agent 挂载多个 Skill 并按需加载 | deepagents / LangChain / 智谱 GLM | ⭐⭐⭐ |
| [doubao_excel_translator](./doubao_excel_translator) | 豆包模型批量翻译 Excel 论文标题与摘要 | 豆包（火山方舟）/ OpenAI SDK / pandas | ⭐⭐ |
| [spider](./spider) | 知乎、夸克新闻文章采集导出 Excel | Python / Selenium | ⭐⭐ |
| [vibecoding](./vibecoding) | AI 生成的个人工时统计桌面小工具 | Python / Tkinter / Matplotlib | ⭐ |

---

## 🏥 重点推荐：rag-medical-demo（独立仓库）

**仓库地址：<https://github.com/wxh-world/rag-medical-demo>**

RAG 项目体量较大（包含工作流编排、向量库、本地嵌入模型、文档与测试），因此**单独维护在一个仓库中**，不在本目录内。它是整个案例集合里最完整、最接近工程实践的一个，建议在学完前面几个小案例后重点阅读。

### 它是什么

一个**面向 RAG 初学者的入门项目**：用一个可实际运行的健康医学科普问答系统，完整演示

> 文档导入 → 切片 → 向量化入库 → 检索增强 → 大模型回答

的构建流程，帮助理解 RAG 的基本原理与工程实现。项目以学习为目的，不是生产级系统。

### 两条核心链路

1. **文档导入（离线建库）**
   上传 Markdown 医学文档 → 切分 → LLM 识别医学主题 → 本地 BGE-M3 生成稠密/稀疏向量 → 写入 Milvus。
2. **知识问答（在线检索）**
   用户提问 → 确认医学主题 → **三路并行检索**（切片检索 / HyDE / 联网搜索）→ RRF 融合 → Rerank 精排 → 大模型生成答案 → **SSE 流式返回**。

导入与查询通过 Milvus 中的两个集合衔接：

| 集合 | 写入方 | 读取方 | 作用 |
| --- | --- | --- | --- |
| `kb_medical_topics` | 导入流程 | 查询流程（主题确认） | 医学主题词典 |
| `kb_medical_chunks` | 导入流程 | 查询流程（切片检索） | 文档切片及向量 |

会话历史保存在 MongoDB，前端是两个由后端直接托管的原生 HTML 页面。

### 技术栈

| 类别 | 选型 |
| --- | --- |
| 语言 / 运行时 | Python 3.12 |
| Web 框架 | FastAPI、Uvicorn |
| 工作流编排 | LangGraph |
| LLM 调用 | LangChain + OpenAI 兼容接口 |
| 向量化 | BGE-M3（FlagEmbedding / Transformers，本地模型） |
| 向量库 | Milvus Lite（`pymilvus`，数据落在 `data/milvus.db`） |
| 会话历史 | MongoDB |
| 检索增强 | 百炼联网搜索 MCP、HTTP Rerank 服务 |
| 流式输出 | SSE |
| 前端 | 原生 HTML + CSS + JavaScript（无构建步骤） |

### 为什么值得看

- **真实的两条 LangGraph 工作流**：导入与查询各自拆分为独立节点，状态流转清晰，可对照 `docs/FLOWCHARTS.md` 阅读。
- **检索做得比多数 demo 完整**：三路召回 + RRF 融合 + Rerank，是理解「召回—融合—精排」的标准范例。
- **工程细节齐全**：任务进度、日志、异常封装、配置分层都已考虑，接近可维护的项目结构。
- **文档完善**：`docs/` 目录包含流程说明、架构设计与联调记录。

### 快速开始

```bash
git clone https://github.com/wxh-world/rag-medical-demo.git
cd rag-medical-demo
pip install -r requirements.txt
# 按 README 与 .env 占位值配置模型 Key、MongoDB、Rerank 服务等
```

详细的依赖安装、环境变量、启动方式与接口说明，请以该仓库的 `README.md` 为准。

> **免责声明**：该系统只做健康医学科普，不提供诊断、不给处方；联网内容需自行核对，身体不适请及时就医。

---

## 各项目详解

### 1. FastAPI_SSE —— SSE 实时推送

一个最小可运行的 Server-Sent Events 演示：前端选择文案分类，后端每隔 1 秒推送一条随机文案，共 5 条后关闭连接。

**核心设计**：采用「POST 提交任务 + GET 订阅结果」两步式。`/submit_query` 立即返回 `session_id`，后台任务写入 `asyncio.Queue`；`/stream/{session_id}` 用 `StreamingResponse` 持续从队列取数据，按 `event: progress / complete` 格式推送。

**适合学习**：SSE 完整链路、FastAPI 后台任务与生成器响应、前后端无框架协作。

```bash
pip install fastapi uvicorn requests
cd FastAPI_SSE
python sse_server.py      # 服务监听 http://127.0.0.1:8001
# 浏览器直接打开 sse_client.html
```

README 中已列出同步请求阻塞事件循环、队列不清理、单进程限制等已知问题，适合当作「从 demo 走向生产」的改进清单。

📄 [详细说明](./FastAPI_SSE/README.md)

---

### 2. ai_teaching_agent_team —— 多智能体教学团队

基于 [agno](https://github.com/agno-agi/agno) + Streamlit 的多智能体应用：输入一个学习主题，四个智能体协同产出一套完整学习资料包。

| 智能体 | 职责 | 联网 |
| --- | --- | --- |
| 教授 | 综合知识库（基础 / 进阶 / 前沿） | 否 |
| 学业顾问 | 分阶段学习路线图与时间预估 | 否 |
| 研究馆员 | 策展博客 / GitHub / 文档 / 视频 / 课程 | 是 |
| 助教 | 练习题、习题与动手项目（含解析） | 是 |

模型统一使用智谱 GLM，联网走智谱 Web Search。结果自动合并保存为 `outputs/<主题>_<时间戳>.md`。

```bash
pip install -r requirements.txt
streamlit run teaching_agent_team.py   # 侧边栏填入智谱 API Key
```

📄 [详细说明](./ai_teaching_agent_team/README.md)

---

### 3. multi-skill-agent —— 多 Skill Agent

用 `deepagents` + 智谱 GLM 演示「一个 Agent 挂载多个 Skill，按任务自动选择并加载」的最小示例。

技能采用**渐进式披露**：system prompt 里只放技能名称、描述与路径，模型判断任务相关时才读取 `SKILL.md` 正文并按流程执行。内置 `code-reviewer`、`emoji-translator`、`travel-planner` 三个技能。

脚本会打印「实际读取的 SKILL.md」——这才是判断技能是否真正被使用的依据，而不是 system prompt 里的全量清单。

```bash
pip install deepagents langchain python-dotenv
# .env 中配置 ZHIPUAI_API_KEY / ZHIPUAI_BASE_URL
python multi_skill_agent.py
```

> 代码中包含 `PosixFilesystemBackend`，用于规避 `deepagents 0.3.5` 在 Windows 下的虚拟路径兼容问题。

📄 [详细说明](./multi-skill-agent/README.md)

---

### 4. doubao_excel_translator —— 豆包批量翻译 Excel

用豆包大模型（火山方舟）批量翻译 Excel 中的论文 **title / abstract**，译文按行就地回填，保留 `\href` 等 LaTeX 格式。

- 异步高并发（默认 10，可调），结果严格按行对应，不错位
- 单条失败不中断整体，失败行保留原文并提示
- 提示词约束术语统一、希腊字母保留、代码链接 100% 原样保留

```bash
pip install openai pandas openpyxl
setx ARK_API_KEY "你的 API Key"      # 或当前会话 $env:ARK_API_KEY
python translate_excel.py            # 默认处理 sample_input.xlsx
python translate_excel.py --input my_papers.xlsx --output my_papers_zh.xlsx --concurrency 20
```

📄 [详细说明](./doubao_excel_translator/README.md)

---

### 5. spider —— 网页文章采集

两个基于 Python + Selenium 的采集脚本，分别采集**知乎**与**夸克新闻**文章内容并导出为 Excel。

```
spider/
├── chromedriver.exe     # 需与本地 Chrome 版本匹配
├── zhihu_spider.py
├── quark_spider.py
└── *.xlsx               # 采集结果示例
```

> 仅供 Python 爬虫技术学习研究，请遵守目标网站 `robots.txt` 与相关法律法规，切勿用于商业用途或高频恶意请求。

📄 [详细说明](./spider/README.md)

---

### 6. vibecoding —— 个人工时统计系统

由 Trae 的 Vibe Coding 生成的单文件桌面小工具（Python + Tkinter + Matplotlib）：记录每日上下班打卡，自动扣除午休（12:00–13:30）与晚餐（17:30–18:00）计算有效工时，并按月统计、绘制工时散点图。数据持久化在 `attendance.csv`。

```bash
pip install matplotlib
python Personal_Time_Tracking.py
```

📄 [详细说明](./vibecoding/README.md)

---

## 推荐学习路径

1. **入门手感** → `vibecoding`：体会 AI 辅助编码能直接产出什么
2. **实时通信** → `FastAPI_SSE`：掌握「提交 + 订阅」与 SSE 流式推送
3. **模型调用** → `doubao_excel_translator`：学习批量、并发、结构化输出与失败兜底
4. **Agent 基础** → `multi-skill-agent`：理解 Skill 的渐进式披露与工具选择
5. **多智能体** → `ai_teaching_agent_team`：看多个角色如何分工协作
6. **综合实战** → [rag-medical-demo](https://github.com/wxh-world/rag-medical-demo)：完整的 RAG 工程链路
7. **数据获取** → `spider`：为 RAG 或数据分析准备语料

---

## 通用说明

- **Python 版本**：除特别注明外，建议 Python 3.10+；`FastAPI_SSE` 部分写法需要 3.12+，`rag-medical-demo` 明确要求 3.12。
- **密钥管理**：所有项目都不应把 API Key 写死在代码里。优先使用 `.env` / 环境变量，并确认 `.gitignore` 已忽略。
- **依赖安装**：各项目依赖相互独立，建议为每个项目单独建虚拟环境，避免版本冲突。
- **国内模型**：案例以智谱 GLM、豆包为主，均通过 OpenAI 兼容协议接入，换成其他兼容厂商只需改 Base URL 与模型名。

## 仓库结构

```text
llm_examples/
├── README.md                  # 本文件
├── FastAPI_SSE/               # SSE 实时推送
├── ai_teaching_agent_team/    # 多智能体教学团队
├── multi-skill-agent/         # 多 Skill Agent
├── doubao_excel_translator/   # 豆包 Excel 翻译
├── spider/                    # 网页采集
└── vibecoding/                # 工时统计工具

rag-medical-demo/              # 独立仓库：https://github.com/wxh-world/rag-medical-demo
```

## 贡献与反馈

欢迎提 Issue 或 PR 补充新的案例。新增项目请：

1. 放在独立子目录中；
2. 自包含可运行代码与 `README.md`（环境、运行方式、已知限制）；
3. 在本文件的「项目一览」与「各项目详解」中补充条目。
