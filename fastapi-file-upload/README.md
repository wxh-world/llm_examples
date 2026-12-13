# FastAPI 文件上传服务

一个面向学习的 **文件上传 API + 网页界面**，使用 FastAPI、SQLAlchemy 和 SQLite 实现。
支持拖拽上传、分页浏览、搜索筛选、在线修改描述、下载与删除，并附带 Swagger / ReDoc 文档。

---

## 功能特性

- **拖拽 / 点击上传**：弹出式上传窗口，显示文件类型、大小和上传进度
- **文件库**：卡片式列表，按上传时间倒序，每页 10 条
- **搜索**：按文件名或描述模糊搜索
- **类型筛选**：图片、文本、PDF、音频、视频
- **在线管理**：修改描述、下载原文件、删除（带确认）
- **响应式界面**：自动跟随系统浅色 / 深色主题
- **完整 API 文档**：`/docs`（Swagger UI）与 `/redoc`（ReDoc）
- **SQLite 持久化**：WAL 模式，多 worker 进程共享同一个数据库文件

## 技术栈

| 组件 | 说明 |
|------|------|
| FastAPI | Web 框架与依赖注入 |
| Pydantic v2 / pydantic-settings | 请求响应模型与配置管理 |
| SQLAlchemy 2.0 | ORM 与连接管理 |
| SQLite（WAL） | 本地文件数据库 |
| Uvicorn | ASGI 服务器 |
| 原生 HTML / CSS / JavaScript | 前端，无构建步骤、无 CDN 依赖 |

---

## 快速开始

要求 **Python 3.11+**。

### Windows（PowerShell）

```powershell
cd beginner/fastapi-file-upload
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

### macOS / Linux

```bash
cd beginner/fastapi-file-upload
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

启动后打开：

| 地址 | 内容 |
|------|------|
| <http://127.0.0.1:8000/> | 网页界面 |
| <http://127.0.0.1:8000/docs> | Swagger UI |
| <http://127.0.0.1:8000/redoc> | ReDoc |
| <http://127.0.0.1:8000/api/v1/health> | 健康检查 |

首次启动会自动创建 `files.db` 并写入两条演示数据。

---

## 配置

配置通过环境变量或项目根目录的 `.env` 文件读取（参考 `.env.example`）。

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `APP_NAME` | `File Upload API` | 应用名称 |
| `APP_VERSION` | `1.0.0` | 应用版本 |
| `DEBUG` | `false` | 是否开启调试模式 |
| `API_V1_PREFIX` | `/api/v1` | API 路由前缀 |
| `CORS_ORIGINS` | `["http://localhost:3000","http://127.0.0.1:3000"]` | 允许跨域的来源 |
| `MAX_UPLOAD_BYTES` | `5242880`（5 MiB） | 单文件大小上限 |
| `DATABASE_URL` | `sqlite:///./files.db` | 数据库连接串 |

> `DATABASE_URL` 中的 SQLite 相对路径会被固定到**项目根目录**，因此从任意目录启动都指向同一个数据库文件。

---

## 项目结构

```text
fastapi-file-upload/
├── app/
│   ├── main.py                     # 应用工厂、CORS、静态资源、全局异常处理
│   ├── db.py                       # 引擎、WAL、Session、建表与种子数据
│   ├── core/
│   │   ├── config.py               # Settings（环境变量）
│   │   └── exceptions.py           # AppError / NotFoundError / PayloadTooLargeError
│   ├── api/
│   │   ├── deps.py                 # 依赖注入：Session → Repository → Service
│   │   └── v1/
│   │       ├── router.py           # /api/v1 路由汇总
│   │       └── endpoints/
│   │           ├── files.py        # 文件上传、列表、下载、修改、删除
│   │           └── health.py       # 健康检查
│   ├── models/file.py              # SQLAlchemy ORM 模型
│   ├── schemas/file.py             # FileRead / FilePage / FileUpdate
│   ├── repositories/file_repository.py  # 数据访问：分页、筛选、CRUD
│   ├── services/file_service.py    # 业务逻辑：校验、分页、响应转换
│   └── static/                     # 网页界面（HTML / CSS / JS）
│       ├── index.html
│       ├── styles.css
│       └── app.js
├── requirements.txt
├── .env.example
└── README.md
```

运行时生成的 `files.db`、`files.db-wal`、`files.db-shm` 不会被提交到 Git。

---

## 架构与请求流程

项目采用简单的三层结构：

```text
HTTP 请求
   │
   ▼
FastAPI 路由（app/api/v1/endpoints）
   │  Depends(get_file_service)
   ▼
FileService（业务规则：校验、分页、筛选）
   │
   ▼
FileRepository（SQL 查询与写库）
   │
   ▼
SQLAlchemy Session → SQLite（files.db）
```

几个关键设计：

- **列表和元数据不加载文件内容**：查询时对 `content` 使用 `defer()`，避免把 BLOB 读进内存
- **下载单独查内容**：只有 `/files/{id}/content` 才读取 `content` 字段
- **筛选、排序、分页都在 SQL 中完成**：`LIMIT / OFFSET / ORDER BY`，不把全表拉到 Python 再处理
- **异常统一处理**：业务层抛出 `AppError`，由 `main.py` 转换为对应 HTTP 状态码

---

## API 说明

所有接口前缀为 `/api/v1`。以下 `curl` 示例适用于 Git Bash / macOS / Linux；
在 PowerShell 中请使用 `curl.exe`，避免与内置的 `curl` 别名混淆。

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/health` | 健康检查，返回 `{"status": "ok"}` |
| `GET` | `/files` | 分页列表，支持搜索与类型筛选 |
| `POST` | `/files` | 上传文件（multipart/form-data） |
| `GET` | `/files/{id}` | 获取文件元数据 |
| `GET` | `/files/{id}/content` | 下载文件原始字节 |
| `PATCH` | `/files/{id}` | 修改文件描述 |
| `DELETE` | `/files/{id}` | 删除文件 |

### 列表与分页

```http
GET /api/v1/files?page=1&page_size=10&content_type=text&q=md
```

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `page` | `1` | 页码，从 1 开始；越界时返回最后一页 |
| `page_size` | `10` | 每页条数，最大 100 |
| `content_type` | 空 | 按 MIME 类型子串筛选，如 `text`、`image/`、`pdf` |
| `q` | 空 | 在文件名或描述中模糊搜索 |

响应结构：

```json
{
  "items": [
    {
      "id": 2,
      "filename": "notes.md",
      "content_type": "text/markdown",
      "size_bytes": 22,
      "description": "Markdown snippet.",
      "download_path": "/api/v1/files/2/content",
      "uploaded_at": "2026-02-05T14:30:00Z"
    }
  ],
  "total": 12,
  "total_size": 26528,
  "page": 1,
  "page_size": 10,
  "pages": 2
}
```

### 上传文件

```bash
curl -X POST http://127.0.0.1:8000/api/v1/files \
  -F "file=@./README.md" \
  -F "description=项目说明"
```

成功返回 `201 Created` 和文件元数据：

```json
{
  "id": 3,
  "filename": "README.md",
  "content_type": "text/markdown",
  "size_bytes": 2732,
  "description": "项目说明",
  "download_path": "/api/v1/files/3/content",
  "uploaded_at": "2026-12-13T10:00:00Z"
}
```

### 下载文件

```bash
curl -OJ http://127.0.0.1:8000/api/v1/files/1/content
```

响应头包含：

```http
Content-Disposition: attachment; filename="welcome.txt"
```

### 修改描述

```bash
curl -X PATCH http://127.0.0.1:8000/api/v1/files/3 \
  -H "Content-Type: application/json" \
  -d '{"description": "更新后的描述"}'
```

只允许修改描述，文件内容不可变。描述最长 500 字符，传空字符串可清除描述。

### 删除文件

```bash
curl -X DELETE http://127.0.0.1:8000/api/v1/files/3
```

成功返回 `204 No Content`。

### 错误响应

| 状态码 | 场景 |
|--------|------|
| `400` | 文件名为空、文件内容为空 |
| `404` | 文件不存在 |
| `413` | 文件超过 `MAX_UPLOAD_BYTES` |
| `422` | 请求参数校验失败（如 `page < 1`、描述超过 500 字） |

错误响应格式：

```json
{ "detail": "File 99 not found" }
```

---

## 数据存储

- 文件元数据和二进制内容都保存在项目根目录的 `files.db` 中
- 使用 SQLite **WAL 模式**，允许多个读者与一个写者并发
- `files.db-wal` 和 `files.db-shm` 是 WAL 模式的正常伴随文件，**运行期间不要单独删除**
- 首次启动自动建表，并写入两条种子数据：

| Id | 文件名 | 类型 |
|----|--------|------|
| `1` | `welcome.txt` | `text/plain` |
| `2` | `notes.md` | `text/markdown` |

### 重置数据

先停止服务，再删除三个文件：

```powershell
# Windows PowerShell
Remove-Item files.db, files.db-wal, files.db-shm -ErrorAction SilentlyContinue
```

```bash
# macOS / Linux
rm -f files.db files.db-wal files.db-shm
```

下次启动会重新建表并恢复种子数据。

---

## 多进程运行

```bash
uvicorn app.main:app --workers 4
```

- 多个 worker 共享同一个 `files.db`
- 读操作可以并发，写操作由 SQLite 串行化
- 建表和种子数据初始化做了启动竞争重试，多个 worker 同时启动不会报错
- `--reload` 只适合单进程开发，不要和 `--workers` 同时使用

---

## 并发能力参考

在本机（i7-11800H，8 核 16 线程，32 GB 内存，Windows 11）使用 4 个 worker、
201 个文件、loopback 压测，数量级如下（仅供参考）：

| 场景 | 4 workers |
|------|-----------|
| 健康检查 | ~1800 RPS |
| 分页列表 | ~500–650 RPS |
| 上传 4 KB 文件 | ~660 次/秒 |
| 上传 5 MiB 文件 | ~15 次/秒 |
| 下载 1 MiB 文件 | ~310 次/秒 |
| 稳定并发请求 | 约 100–200 |

瓶颈主要来自：

- SQLite 单写者，写操作无法随 worker 线性扩展
- 文件以 BLOB 形式存库，大文件写入成本高
- SQLAlchemy 默认连接池为每 worker `5 + 10` 个连接，并发更高时会出现 `QueuePool limit ... timed out`

这个项目适合学习、演示和小规模内部使用，不适合高并发生产环境。

---

## 已知限制

- 文件内容以 BLOB 存储在 SQLite 中，单文件上限 5 MiB
- 上传时会把整个文件读入内存后再校验大小
- SQLite 只适合单机，多台机器无法共享同一个数据库文件
- 没有用户认证、权限控制、限流和病毒扫描
- 当前版本未包含自动化测试

## 后续可以改进

- 将数据库换成 PostgreSQL，提高并发写能力
- 文件改为存储到磁盘 / MinIO / S3，数据库只保存路径
- 上传接口改为流式写入，避免整文件进内存
- 引入任务队列（Redis + ARQ / Celery）处理耗时操作
- 增加认证、限流与自动化测试

---

## 说明

本项目用于 FastAPI 学习与示例，按现状提供，未附带特定开源许可证。
