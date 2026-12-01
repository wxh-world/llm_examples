import asyncio
import uuid
from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import requests
import json

# 1. 创建应用
app = FastAPI()

# 2. 跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许的源
    allow_credentials=True,  # 允许携带cookie
    allow_methods=["*"],  # 允许的请求方法
    allow_headers=["*"],  # 允许的请求头
)

# 3. 定义字典:
# key:会话id session_id
# value:异步队列
task_queues = {}

categories = {
    "安慰": 1,
    "签名": 2,
    "趣味笑话": 3,
    "随机一言": 4,
    "英汉": 5,
    "毒鸡汤": 6,
    "爱情": 7,
    "温柔": 8,
    "伤感": 9,
    "舔狗": 10,
    "社会": 11,
    "诗词": 12,
    "骚话": 13,
    "经典": 14,
    "情话": 15,
    "人生": 16,
    "网易云": 17,
}

# 4. 定义异步耗时任务：直接往队列丢数据
async def long_task(session_id: str, query: str):
    # 为当前会话创建专属异步队列
    queue = asyncio.Queue()
    task_queues[session_id] = queue

    # 根据问题生成结果 TODO

    # 按查询词生成5条结果，每秒1条丢进队列
    for i in range(5):
        str_num = str(categories[query])
        res = requests.get(f"https://api.qhsou.com/api/yy.php?encode=json&code={str_num}")
        # print(json.loads(res.text)["content"])
        progress_msg = {
            "event": "progress",
            "data": f"{json.loads(res.text)["content"]}"
        }
        await queue.put(progress_msg)  # 进度消息入队
        await asyncio.sleep(1)

    # 任务完成，往队列丢完成消息
    complete_msg = {
        "event": "complete",
        "data": f""
    }
    await queue.put(complete_msg)


# 5. 定义请求体模型
class QueryRequest(BaseModel):
    query: str
    session_id: str

# 6. 提交任务接口：post形式
@app.post("/submit_query")
async def submit_query(req: QueryRequest, background_tasks: BackgroundTasks):
    # 把查询词和会话ID传给后台任务
    background_tasks.add_task(long_task, req.session_id, req.query)
    return {"message": "", "session_id": req.session_id}

# 7. 从队列取数据
@app.get("/stream/{session_id}")
async def stream_result(session_id: str):

    async def event_generator():
        # 等待当前会话的队列创建（防止SSE比任务先启动）
        while session_id not in task_queues:
            await asyncio.sleep(0.1)
        queue = task_queues[session_id]

        # 循环从队列取消息，有消息就推，收到结束标记就停
        while True:
            msg = await queue.get()  # 异步阻塞等待消息
            if msg is None:  # 收到结束标记，退出循环
                break

            # 拼接自定义Event的SSE格式
            yield f"event: {msg['event']}\n"
            yield f"data: {msg['data']}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001)
