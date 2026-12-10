"""FastAPI + MongoDB + DeepSeek 最简对话历史 Demo（单文件）。

启动：uvicorn main:app --reload --port 8000
"""

import asyncio
import base64
import io
import json
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import openpyxl
from bson import ObjectId
from bson.errors import InvalidId
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from motor.motor_asyncio import AsyncIOMotorClient
from openai import AsyncOpenAI
from pydantic import BaseModel, Field

# ---------------------------------------------------------------- 基础配置

BASE_DIR = Path(__file__).resolve().parent
# 读取同目录下的 .env 文件（不存在也不报错，会直接用系统环境变量）
load_dotenv(BASE_DIR / ".env")

MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")      # 默认模型
MAX_CONTEXT = int(os.getenv("MAX_CONTEXT_MESSAGES", "10"))  # 传给模型的历史消息条数
EXCEL_CONCURRENCY = int(os.getenv("EXCEL_CONCURRENCY", "5"))  # Excel 批量问答的并发数
EXCEL_SAVE_EVERY = int(os.getenv("EXCEL_SAVE_EVERY", "20"))   # 每完成多少条落盘一次
OUTPUT_DIR = BASE_DIR / "output"  # 处理中的 Excel 落盘目录
OUTPUT_DIR.mkdir(exist_ok=True)   # 提前创建，方便静态挂载

# 全局系统提示词：聊天和 Excel 批量问答共用
SYSTEM_PROMPT = (
    "你是一个极简回答助手。直接给出结论：最多 3 条要点，"
    "全文（含标点）不超过 50 个字；不寒暄、不复述问题、不展开解释。"
)
CURRENT_USER = "u_1001"  # 演示用固定用户；接入登录后应改为从 JWT 中取

# ---------------------------------------------------------------- 数据库

# 创建 MongoDB 异步客户端。注意：这里不会立即连接，第一次操作数据库时才真正建立连接
mongo = AsyncIOMotorClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
db = mongo[os.getenv("MONGO_DB", "chatdb")]  # 选择数据库
conversations = db["conversations"]          # 会话集合：存标题、归属用户等元信息
messages = db["messages"]                    # 消息集合：一条对话消息一个文档


def now() -> datetime:
    """返回当前 UTC 时间，统一时间来源，避免各处写法不一致。"""
    return datetime.now(timezone.utc)


def oid(value: str) -> ObjectId:
    """把前端传来的字符串 id 转成 MongoDB 的 ObjectId。

    传入的 id 格式非法时直接返回 400，避免把异常抛到数据库层。
    """
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise HTTPException(400, "非法的 id")


def sse(payload: dict) -> str:
    """把字典包装成 SSE 协议要求的 data: {...}\\n\\n 格式。"""
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


# ---------------------------------------------------------------- DeepSeek

_llm: AsyncOpenAI | None = None  # 全局复用同一个客户端实例


def get_llm() -> AsyncOpenAI:
    """懒加载 DeepSeek 客户端，没配 Key 时服务也能正常启动。

    只有真正调用对话接口时才会检查 Key 并创建客户端，
    这样即使还没填 .env，静态页面和其他接口也能用。
    """
    global _llm
    if not os.getenv("DEEPSEEK_API_KEY"):
        raise RuntimeError("未配置 DEEPSEEK_API_KEY，请在 .env 中填写")
    if _llm is None:
        _llm = AsyncOpenAI(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        )
    return _llm


async def stream_chat(context: list[dict], model: str):
    """调用 DeepSeek 流式接口，逐块产出事件字典。

    每次 yield 的格式：
    - {"type": "delta", "text": ...}     -> 正文增量
    - {"type": "reasoning", "text": ...} -> 思考过程（仅 deepseek-reasoner）
    - {"type": "usage", "usage": ...}    -> token 用量（流结束时返回一次）
    """
    stream = await get_llm().chat.completions.create(
        model=model, messages=context, stream=True,
        # 要求接口在最后一块返回 token 统计
        stream_options={"include_usage": True},
    )
    async for chunk in stream:
        if chunk.choices:
            delta = chunk.choices[0].delta
            # deepseek-reasoner 会先输出思考过程，普通模型没有这个字段
            reasoning = getattr(delta, "reasoning_content", None)
            if reasoning:
                yield {"type": "reasoning", "text": reasoning}
            if delta.content:
                yield {"type": "delta", "text": delta.content}
        if chunk.usage:
            yield {"type": "usage", "usage": chunk.usage.model_dump()}


async def ask_once(question: str, model: str, timeout: float = 60.0) -> str:
    """非流式调用：一次问一个问题，拿到完整回答。

    批量处理 Excel 时不需要打字机效果，所以不用流式；
    单独设置超时，避免某一行卡死拖住整个任务。
    """
    resp = await get_llm().chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        timeout=timeout,
    )
    return (resp.choices[0].message.content or "").strip()


# ---------------------------------------------------------------- 数据模型与转换


class ChatRequest(BaseModel):
    """对话接口的请求体。

    conversationId 为空表示开启新会话，否则在指定会话里继续聊。
    """
    conversationId: str | None = None
    message: str = Field(min_length=1)  # 消息不能为空
    model: str | None = None            # 不传则用 .env 里的默认模型


def conv_out(d: dict) -> dict:
    """把数据库里的会话文档转成前端需要的 JSON 结构（ObjectId 转字符串）。"""
    return {
        "id": str(d["_id"]), "title": d["title"], "model": d["model"],
        "messageCount": d["messageCount"],
        "lastMessageAt": d["lastMessageAt"].isoformat(),
    }


def msg_out(d: dict) -> dict:
    """把数据库里的消息文档转成前端需要的 JSON 结构。"""
    return {
        "id": str(d["_id"]), "role": d["role"], "content": d["content"],
        "model": d.get("model"), "usage": d.get("usage"),
        "createdAt": d["createdAt"].isoformat(),
    }


# ---------------------------------------------------------------- 应用生命周期


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动/关闭时执行的钩子。

    启动时确保索引存在（重复执行无副作用），
    关闭时释放 MongoDB 连接。
    """
    # 会话列表查询：按用户过滤、按最近活跃排序
    await conversations.create_index([("userId", 1), ("lastMessageAt", -1)])
    # 消息查询：按会话过滤、按 _id 倒序分页
    await messages.create_index([("conversationId", 1), ("_id", -1)])
    yield
    mongo.close()


app = FastAPI(title="DeepSeek Chat Demo", lifespan=lifespan)


# ---------------------------------------------------------------- 接口：会话与消息


@app.get("/api/conversations")
async def list_conversations(limit: int = 20):
    """返回当前用户的会话列表，最近活跃的在前。"""
    rows = await conversations.find(
        {"userId": CURRENT_USER, "archived": False}
    ).sort("lastMessageAt", -1).limit(limit).to_list(limit)
    return {"items": [conv_out(r) for r in rows]}


@app.get("/api/conversations/{conv_id}/messages")
async def list_messages(conv_id: str, limit: int = 50):
    """返回某个会话的消息，按时间正序（旧 -> 新）。

    先按 _id 倒序取最近的 N 条，再反转成正常顺序。
    """
    query = {"conversationId": oid(conv_id), "userId": CURRENT_USER}
    rows = await messages.find(query).sort("_id", -1).limit(limit).to_list(limit)
    rows.reverse()
    return {"items": [msg_out(r) for r in rows]}


@app.delete("/api/conversations/{conv_id}")
async def delete_conversation(conv_id: str):
    """删除会话，并级联删除它下面的所有消息。

    所有条件都带 userId，防止删到别人的数据。
    """
    oid_ = oid(conv_id)
    result = await conversations.delete_one({"_id": oid_, "userId": CURRENT_USER})
    if not result.deleted_count:
        raise HTTPException(404, "会话不存在")
    await messages.delete_many({"conversationId": oid_, "userId": CURRENT_USER})
    return {"ok": True}


# ---------------------------------------------------------------- 接口：流式对话


@app.post("/api/chat")
async def chat(req: ChatRequest, request: Request):
    """核心接口：保存用户消息 -> 组装上下文 -> 流式生成 -> 保存回复。

    返回 SSE 流，前端边接收边渲染。
    """
    model = req.model or MODEL

    # 1. 找会话，没有就新建一个
    if req.conversationId:
        conv = await conversations.find_one(
            {"_id": oid(req.conversationId), "userId": CURRENT_USER}
        )
        if not conv:
            raise HTTPException(404, "会话不存在")
        conv_id = conv["_id"]
    else:
        doc = {
            "userId": CURRENT_USER, "title": req.message.strip()[:50] or "新对话",
            "model": model, "createdAt": now(), "lastMessageAt": now(),
            "messageCount": 0, "archived": False,
        }
        conv_id = (await conversations.insert_one(doc)).inserted_id

    # 2. 先把用户这条消息存库，保证历史完整
    await messages.insert_one({
        "conversationId": conv_id, "userId": CURRENT_USER, "role": "user",
        "content": req.message, "model": None, "usage": None, "createdAt": now(),
    })
    # 同时更新会话的活跃时间和消息计数
    await conversations.update_one(
        {"_id": conv_id},
        {"$set": {"lastMessageAt": now()}, "$inc": {"messageCount": 1}},
    )

    # 3. 取最近 N 条消息作为上下文（倒序取后再反转成时间正序）
    context = [{"role": "system", "content": SYSTEM_PROMPT}] + [
        {"role": m["role"], "content": m["content"]}
        for m in reversed(await messages.find(
            {"conversationId": conv_id, "userId": CURRENT_USER}
        ).sort("_id", -1).limit(MAX_CONTEXT).to_list(MAX_CONTEXT))
    ]

    async def event_gen():
        """异步生成器：边接收 DeepSeek 的流边转发给前端，结束后落库。

        注意：生成器内部抛异常时响应头已经发出去了，
        所以错误也通过 SSE 事件返回，而不是 HTTP 状态码。
        """
        parts, usage = [], None
        # 先告诉前端会话 id（新建会话时前端需要它来续聊）
        yield sse({"type": "meta", "conversationId": str(conv_id), "model": model})
        try:
            async for ev in stream_chat(context, model):
                if ev["type"] in ("delta", "reasoning"):
                    if ev["type"] == "delta":
                        parts.append(ev["text"])  # 只拼接正文，思考过程不存库
                    yield sse(ev)
                elif ev["type"] == "usage":
                    usage = ev["usage"]
        except Exception as exc:
            yield sse({"type": "error", "message": str(exc)})

        # 4. 流结束后，把 AI 回复整体存入数据库
        answer = "".join(parts)
        if answer:
            await messages.insert_one({
                "conversationId": conv_id, "userId": CURRENT_USER,
                "role": "assistant", "content": answer,
                "model": model, "usage": usage, "createdAt": now(),
            })
            await conversations.update_one(
                {"_id": conv_id},
                {"$set": {"lastMessageAt": now()}, "$inc": {"messageCount": 1}},
            )
        # 通知前端本次生成结束
        yield sse({"type": "done", "usage": usage})

    return StreamingResponse(
        event_gen(), media_type="text/event-stream",
        # 关闭缓存和 Nginx 缓冲，保证流式效果实时可见
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------------------------------------------------------------- 接口：Excel 批量问答


@app.post("/api/excel/process")
async def process_excel(file: UploadFile = File(...)):
    """上传 Excel，按 query 列逐行提问，把回答写入 answer 列，返回新文件。

    保证：
    - 并发处理（默认 5），但答案按原始行号写回，行序不会乱；
    - 每行独立 try/except，某行失败只在该行写错误信息，不影响其他行；
    - 通过 SSE 实时回报进度，最后把生成的文件以 base64 返回。
    """
    raw = await file.read()
    try:
        wb = openpyxl.load_workbook(io.BytesIO(raw))
    except Exception:
        raise HTTPException(400, "无法解析文件，请上传 .xlsx 格式的 Excel")

    ws = wb.active

    # 1. 定位表头：第一行中找 query / answer 列（不区分大小写）
    header = {}
    for cell in ws[1]:
        if cell.value is not None:
            header[str(cell.value).strip().lower()] = cell.column
    if "query" not in header:
        raise HTTPException(400, "表头第一行缺少 query 列")
    q_col = header["query"]
    # answer 列不存在就追加到最后一列
    a_col = header.get("answer") or (ws.max_column + 1)
    if "answer" not in header:
        ws.cell(row=1, column=a_col, value="answer")

    # 2. 收集有效问题（跳过空行），保留行号用于写回
    tasks = []
    for row in range(2, ws.max_row + 1):
        value = ws.cell(row=row, column=q_col).value
        if value is not None and str(value).strip():
            tasks.append((row, str(value).strip()))

    # 3. 准备落盘文件：每完成 EXCEL_SAVE_EVERY(默认20) 条就保存一次
    save_every = max(1, EXCEL_SAVE_EVERY)  # 防止配置成 0 导致除零
    OUTPUT_DIR.mkdir(exist_ok=True)
    stem = Path(file.filename or "result.xlsx").stem
    # 去掉文件名里的非法字符，固定存为 output/原文件名_answers.xlsx
    safe_stem = "".join(c for c in stem if c not in '\\/:*?"<>|').strip() or "result"
    output_path = OUTPUT_DIR / f"{safe_stem}_answers.xlsx"
    wb.save(output_path)  # 先存一份原始版本，保证文件从一开始就存在

    def save_workbook():
        """原子写盘：先写 .tmp 再替换，避免别人读到写了一半的文件。"""
        tmp = output_path.with_name(output_path.name + ".tmp")
        wb.save(tmp)
        os.replace(tmp, output_path)

    async def event_gen():
        total = len(tasks)
        ok = fail = 0
        done = 0
        saved = 0
        yield sse({"type": "start", "total": total, "file": output_path.name})

        # 4. 并发处理：最多 EXCEL_CONCURRENCY(默认5) 个同时跑
        #    并发只影响"谁先完成"，答案始终按原始行号 row 写回，顺序不会乱
        sem = asyncio.Semaphore(EXCEL_CONCURRENCY)

        async def solve(row: int, question: str):
            async with sem:  # 拿到并发名额才真正发请求
                try:
                    answer = await ask_once(question, MODEL)
                    if not answer:
                        raise RuntimeError("模型返回空内容")
                    return row, answer, None
                except Exception as exc:
                    # 关键：任何一行失败只记录到这一行，其余任务不受影响
                    return row, f"[错误] {exc}", exc

        # as_completed：哪个任务先完成就先写哪一行，但写的永远是它自己的 row
        for future in asyncio.as_completed([solve(row, q) for row, q in tasks]):
            row, answer, error = await future
            ws.cell(row=row, column=a_col, value=answer)
            if error:
                fail += 1
            else:
                ok += 1
            done += 1

            # 每满 20 条立即落盘，不必等全部跑完
            if done % save_every == 0:
                try:
                    save_workbook()
                    saved = done
                except OSError as exc:
                    yield sse({
                        "type": "warning",
                        "message": f"第 {done} 条落盘失败（文件可能被占用）：{exc}",
                    })

            yield sse({
                "type": "progress", "index": done, "total": total,
                "row": row, "ok": ok, "fail": fail, "saved": saved,
            })

        # 5. 收尾：最后一批可能不足 20 条，也要写盘
        try:
            save_workbook()
            saved = done
        except OSError as exc:
            yield sse({
                "type": "warning",
                "message": f"最终落盘失败（文件可能被占用）：{exc}",
            })

        # 6. 同时把最终文件通过 SSE 返回给浏览器下载
        buffer = io.BytesIO()
        wb.save(buffer)
        yield sse({
            "type": "file",
            "filename": f"{stem}_answers.xlsx",
            "data": base64.b64encode(buffer.getvalue()).decode(),
        })
        yield sse({
            "type": "done", "ok": ok, "fail": fail,
            "saved": saved, "file": output_path.name,
        })

    return StreamingResponse(
        event_gen(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# 处理中的 Excel 落盘后可通过 /output/文件名 下载查看
app.mount("/output", StaticFiles(directory=OUTPUT_DIR), name="output")

# 把 static 目录挂到根路径，访问 http://localhost:8000/ 直接打开前端页面
app.mount("/", StaticFiles(directory=BASE_DIR / "static", html=True), name="static")
