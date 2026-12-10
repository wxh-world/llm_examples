# DeepSeek Chat + Excel 批量问答

一个基于 **FastAPI + MongoDB + DeepSeek** 的对话应用：既能在网页里和 DeepSeek 聊天并保存历史，也能上传 Excel，让模型批量回答 `query` 列并写回 `answer` 列。

## 页面预览

![页面截图](html.png)

## Excel 批量问答结果

![Excel 结果](result.png)

## 功能

- **流式对话**：SSE 打字机效果，回答实时逐字显示
- **历史持久化**：会话与消息存入 MongoDB，刷新、重启不丢
- **会话管理**：左侧列表按最近活跃排序，支持删除会话（级联删除消息）
- **Excel 批量问答**：
  - 读取 `query` 列，逐行提问，结果写入 `answer` 列
  - 默认 **5 并发**，比串行快约 5 倍
  - 答案按原始行号写回，**顺序不会乱**
  - 每行独立捕获异常，单行失败只写 `[错误] ...`，不影响其他行
  - **每完成 20 条自动落盘**，最后不足 20 条的尾批也会保存
  - 处理进度通过 SSE 实时展示，完成后浏览器自动下载结果
- **统一提示词**：回答力求精简（≤3 条要点、全文 ≤50 字）

## 技术栈

| 层 | 技术 |
|---|---|
| Web 框架 | FastAPI + Uvicorn |
| 数据库 | MongoDB（Motor 异步驱动） |
| 模型调用 | DeepSeek API（OpenAI 兼容 SDK） |
| Excel | openpyxl |
| 前端 | 原生 HTML + CSS + JavaScript，无构建步骤 |

## 目录结构

```
deepseek-chat-excel/
├── main.py                 # 后端全部逻辑：配置 / 数据库 / 模型调用 / 接口
├── static/
│   └── index.html          # 单页前端
├── output/                 # Excel 结果落盘目录（运行时生成，已 gitignore）
├── 生活冷知识50问.xlsx      # 示例输入文件（50 条测试问题）
├── html.png                # 页面截图
├── result.png              # Excel 结果截图
├── requirements.txt
├── .env.example
└── README.md
```

## 快速开始

**前置条件**：Python 3.10+，本地已启动 MongoDB（默认 `localhost:27017`）。

```bash
# 1. 安装依赖
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt

# 2. 配置环境变量
copy .env.example .env          # Windows
# cp .env.example .env          # macOS / Linux
# 编辑 .env，填入 DEEPSEEK_API_KEY

# 3. 启动
uvicorn main:app --reload --port 8000
```

打开 <http://localhost:8000> 即可使用，接口文档在 <http://localhost:8000/docs>。

## 配置项

在 `.env` 中设置，均有默认值：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `MONGO_URI` | `mongodb://localhost:27017` | MongoDB 连接地址 |
| `MONGO_DB` | `chatdb` | 数据库名 |
| `DEEPSEEK_API_KEY` | 空 | **必填**，未配置时服务可启动但对话会报错 |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | 接口地址 |
| `DEEPSEEK_MODEL` | `deepseek-chat` | 模型，可换 `deepseek-reasoner` |
| `MAX_CONTEXT_MESSAGES` | `10` | 每次带给模型的历史消息条数 |
| `EXCEL_CONCURRENCY` | `5` | Excel 处理并发数 |
| `EXCEL_SAVE_EVERY` | `20` | 每完成多少条落盘一次 |

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/conversations` | 会话列表（最近活跃在前） |
| `GET` | `/api/conversations/{id}/messages` | 某会话的消息，按时间正序 |
| `DELETE` | `/api/conversations/{id}` | 删除会话并级联删除消息 |
| `POST` | `/api/chat` | 流式对话（SSE），body：`{conversationId?, message}` |
| `POST` | `/api/excel/process` | 上传 Excel（multipart），返回 SSE 进度 + 结果文件 |
| `GET` | `/output/{文件名}` | 下载已落盘的结果文件 |

### SSE 事件类型

| 事件 | 含义 |
|---|---|
| `meta` | 会话 id 与模型名（聊天） |
| `delta` / `reasoning` | 正文增量 / 思考过程（`deepseek-reasoner`） |
| `start` / `progress` / `warning` / `done` | Excel 任务进度、告警与结束 |
| `file` | 结果文件（base64） |
| `error` | 错误信息 |

## Excel 批量问答说明

**输入格式**：第一行为表头，必须包含 `query` 列（不区分大小写）；`answer` 列不存在会自动新增，其他列原样保留，空问题行自动跳过。

**保证**：

1. 并发只影响完成顺序，答案始终写回自己的行号，行序不会乱；
2. 每行独立 `try/except` + 60 秒超时，单行失败不阻塞其他行；
3. 每 20 条保存一次，结束再保存尾批；
4. 结果固定保存为 `output/原文件名_answers.xlsx`，同时通过 SSE 返回浏览器下载。

**耗时参考**：50 条约 1~2 分钟（取决于模型速度），期间请勿关闭页面。

## 数据模型

**conversations**

```json
{
  "_id": "ObjectId",
  "userId": "u_1001",
  "title": "会话标题",
  "model": "deepseek-chat",
  "createdAt": "ISODate",
  "lastMessageAt": "ISODate",
  "messageCount": 4,
  "archived": false
}
```

**messages**

```json
{
  "_id": "ObjectId",
  "conversationId": "ObjectId",
  "userId": "u_1001",
  "role": "user | assistant",
  "content": "消息内容",
  "model": "deepseek-chat",
  "usage": { "prompt_tokens": 320, "completion_tokens": 180 },
  "createdAt": "ISODate"
}
```

索引：`(userId, lastMessageAt)`、`(conversationId, _id)`。

## 已知限制

- 用户身份在 `main.py` 顶部硬编码为 `CURRENT_USER`，接入登录后应改为从 JWT 中获取；
- 提示词对回答长度的约束是“软限制”，模型偶尔可能超出 50 字；
- Excel 在内存中处理，超大文件（数十万行）需要改为分批读写；
- 生产部署请收窄 CORS 范围，并给静态资源与接口加上鉴权。
