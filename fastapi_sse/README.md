# SSE 实时推送示例（FastAPI + 原生 JS）

一个最小可运行的 Server-Sent Events 演示：前端选择内容分类，后端每隔 1 秒推送一条随机文案，共 5 条，推送完成后关闭连接。

页面不依赖任何前端框架，后端使用 FastAPI + `StreamingResponse`，适合用来学习 SSE 的完整链路（POST 提交任务 → 后台任务写队列 → SSE 推送 → 前端渲染）。

---

## 功能

- 下拉框选择 17 种文案分类（安慰、签名、趣味笑话、网易云等）
- 提交后立即返回会话 ID，结果通过 SSE 逐条推送
- 前端按类型区分展示：进度条目、完成提示、错误提示
- 多次生成的结果会累积保留，用分隔线区分批次
- 「清除」按钮可随时清空输出并断开当前连接
- 连接中禁用「生成」按钮，避免重复提交
- 响应式布局，窄屏自动适配

## 目录结构

```
flask_sse/
├── sse_server.py     # FastAPI 后端：POST 接收任务 + SSE 推送结果
├── sse_client.html   # 前端页面：分类选择、提交、SSE 接收与渲染
└── README.md
```

> 说明：后端虽然运行在 `flask_sse` 目录下，但实际使用的是 **FastAPI**，不是 Flask。目录名沿用自早期的练习工程。

## 环境要求

- Python 3.10+（代码中使用了 f-string 内嵌同类引号，需 Python 3.12+；低版本请先改写 `sse_server.py` 第 62 行）
- 现代浏览器（Chrome / Edge / Firefox），支持 `EventSource`

## 快速开始

### 1. 安装依赖

```bash
pip install fastapi uvicorn requests
```

### 2. 启动后端

```bash
cd flask_sse
python sse_server.py
```

服务默认监听 `http://127.0.0.1:8001`，可以在 `sse_server.py` 末尾修改 `host` / `port`。

### 3. 打开前端

直接用浏览器打开 `sse_client.html` 即可（双击文件或拖进浏览器），不需要额外的静态服务器。

> 前端通过绝对地址 `http://127.0.0.1:8001` 访问后端。如果改了端口，需要同步修改 `sse_client.html` 中的两处 URL。

## 接口说明

### POST `/submit_query`

提交一个生成任务，立即返回，不等待结果。

请求体：

```json
{
  "query": "安慰",
  "session_id": "query_1733456789012"
}
```

- `query`：分类名称，必须是 `categories` 字典中的 key（如 `安慰`、`伤感`、`网易云`）
- `session_id`：会话 ID，前端自动生成，用于关联后续的 SSE 连接

响应：

```json
{ "message": "", "session_id": "query_1733456789012" }
```

### GET `/stream/{session_id}`

建立 SSE 连接，持续推送该会话的结果，直到收到 `complete` 事件。

> 注意：浏览器端不要用普通 `fetch` 调用此接口。`EventSource` 无法携带自定义请求头，也无法使用 POST，所以设计上是「POST 提交 + GET 订阅」两步。

推送格式：

```
event: progress
data: 有些路很远，走下去会很累，可是不走，会后悔。

event: complete
data: 
```

| 事件名 | 含义 | 前端处理 |
| --- | --- | --- |
| `progress` | 一条生成结果 | 紫色条目追加显示 |
| `complete` | 全部完成 | 绿色提示，关闭连接 |

## 工作原理

```
浏览器                    FastAPI                    外部文案 API
   │  POST /submit_query       │                           │
   │──────────────────────────>│                           │
   │                           │ BackgroundTasks 启动       │
   │  GET /stream/{session_id} │ long_task()               │
   │──────────────────────────>│                           │
   │                           │ 创建 asyncio.Queue ───────┐│
   │                           │ 循环 5 次：请求文案 ───────┼┼──>
   │                           │ 写入队列，sleep 1s        ││
   │  event: progress          │<──────────────────────────┘│
   │<──────────────────────────│ 从队列取出，拼接 SSE 文本  │
   │  event: complete          │                           │
   │<──────────────────────────│ 队列收到结束标记，关闭      │
   │  关闭 EventSource          │                           │
```

关键点：

1. **`task_queues`**：以 `session_id` 为键保存 `asyncio.Queue`，把后台任务和 SSE 响应解耦。
2. **`StreamingResponse`**：`media_type="text/event-stream"`，配合生成器 `yield` 逐条推送。
3. **等待队列创建**：`/stream` 里先 `while session_id not in task_queues` 自旋等待，防止 SSE 连接比后台任务先到。
4. **SSE 文本格式**：每条消息由 `event: xxx\ndata: xxx\n\n` 组成，末尾的空行是消息分隔符，不能省略。

## 分类字典

前后端各维护了一份相同的 `categories`（17 项），前端用它渲染下拉框，后端用它把分类名转成外部 API 的编号。新增分类时**两边都要改**，否则会出现「前端可选、后端 KeyError」的情况。

| 分类 | 编号 | 分类 | 编号 |
| --- | --- | --- | --- |
| 安慰 | 1 | 伤感 | 9 |
| 签名 | 2 | 舔狗 | 10 |
| 趣味笑话 | 3 | 社会 | 11 |
| 随机一言 | 4 | 诗词 | 12 |
| 英汉 | 5 | 骚话 | 13 |
| 毒鸡汤 | 6 | 经典 | 14 |
| 爱情 | 7 | 情话 | 15 |
| 温柔 | 8 | 人生 | 16 |
|  |  | 网易云 | 17 |

## 已知问题与改进方向

- **依赖第三方接口**：文案来自 `https://api.qhsou.com/api/yy.php`，该接口不可用时生成会直接报错。
- **同步请求阻塞事件循环**：`long_task` 中使用 `requests.get` 是同步阻塞调用，会卡住整个事件循环；生产环境建议换成 `httpx.AsyncClient`。
- **仅支持单进程**：`task_queues` 是进程内内存字典，`uvicorn --workers 2` 或多实例部署时会取不到队列；需要改用 Redis 等外部存储。
- **队列无清理**：`task_queues` 只增不减，长时间运行会内存泄漏，建议任务完成后 `pop` 掉，或加过期回收。
- **端口硬编码**：前端的两处 `http://127.0.0.1:8001` 写死在代码里，建议抽成配置常量或改用相对路径 + 反向代理。
- **空消息条目**：`/submit_query` 返回的 `message` 为空字符串，前端仍会追加一个空的灰色条目，可以加个非空判断。

## 重命名对照

| 原文件名 | 新文件名 | 说明 |
| --- | --- | --- |
| `test_flask_08.py` | `sse_server.py` | FastAPI 后端，负责提交任务与 SSE 推送 |
| `sse4.html` | `sse_client.html` | 前端页面，负责分类选择与结果渲染 |

## 验证方式

1. 启动后端，终端出现 `Uvicorn running on http://127.0.0.1:8001`
2. 打开 `sse_client.html`，下拉框应有 17 个分类
3. 选择一个分类点「生成」，状态标签从「连接中」变为「已完成」，输出区逐条出现 5 条文案
4. 再次生成，旧结果仍在，上方多一条 `分类名 · 时间` 分隔线
5. 点「清除」，输出清空、状态回到「未开始」
