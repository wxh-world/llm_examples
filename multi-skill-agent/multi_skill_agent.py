"""
  测试08：使用SKILL
"""
import os
import logging
from pathlib import Path
from dotenv import load_dotenv
from langchain.agents.middleware.types import AgentMiddleware
from deepagents import create_deep_agent
from langchain.chat_models import init_chat_model
from deepagents.backends import FilesystemBackend

load_dotenv()

# 以脚本所在位置作为根目录（skills 与该脚本同目录），避免依赖运行工作目录
PROJECT_ROOT = Path(__file__).resolve().parent

# 打开技能模块日志，能看到 SKILL.md 被跳过/解析失败的原因
# logging.basicConfig(level=logging.DEBUG)


class PosixFilesystemBackend(FilesystemBackend):
    """修复 Windows 下 ls_info 返回反斜杠路径，导致 SkillsMiddleware 拼出非法路径、技能全部被跳过的问题。"""

    def ls_info(self, path):
        items = super().ls_info(path)
        for it in items:
            p = "/" + it["path"].replace("\\", "/").lstrip("/")
            if it.get("is_dir") and not p.endswith("/"):
                p += "/"
            it["path"] = p
        return items


class PromptDebugMiddleware(AgentMiddleware):
    """打印模型实际收到的技能清单，确认 SKILL 是否注入成功。"""

    _printed = False

    def wrap_model_call(self, request, handler):
        if not PromptDebugMiddleware._printed:
            prompt = request.system_prompt or ""
            # 技能清单是"全量目录"，system prompt 里始终列出所有技能（渐进式披露）
            names = [
                line.split("**")[1]
                for line in prompt.splitlines()
                if line.startswith("- **") and line.count("**") >= 2
            ]
            print("\n===== system prompt 中的技能清单 =====")
            print("技能清单:", names)
            PromptDebugMiddleware._printed = True
        return handler(request)


llm = init_chat_model(
    model="glm-4.5",
    model_provider="openai",
    api_key=os.getenv("ZHIPUAI_API_KEY"),
    base_url=os.getenv("ZHIPUAI_BASE_URL"),
    # extra_body={"thinking": {"type": "enabled"}},
)

# 2. 配置skills
main_agent = create_deep_agent(
    model=llm,
    system_prompt="你是一个智能助手，可以使用SKILL技能！",
    # 使用修复后的 backend（Windows 路径分隔符问题），根目录显式指向项目根目录
    backend=PosixFilesystemBackend(PROJECT_ROOT, virtual_mode=True),
    # 配置读取skill的目录路径
    skills=["skills"],
    # 注入调试中间件，打印模型实际收到的技能列表
    middleware=[PromptDebugMiddleware()],
)

# 执行
result = main_agent.invoke(
    {
        "messages": [
            {"role": "user", "content": "历史上的今天有啥大事发生"},
            # {"role": "user", "content": "将‘我要死了’翻译为表情包"},
            # {"role": "user", "content": "审查一下我当前项目下helloworld.py的代码"}
            # {"role": "user", "content": "帮我生成一个3天南宁旅游的规划"}
        ]
    },
)

print(f"最终输出结果：{result['messages'][-1].content}")

# 检查1已由 PromptDebugMiddleware 在模型调用前输出：
# skills_metadata 被标记为 PrivateStateAttr，invoke 结果里永远拿不到，不能用它判断加载状态。

# ===== 检查2：模型实际读取了哪个 SKILL.md（真正使用了技能的判决依据）=====
# print("\n===== 消息轨迹 =====")
# for m in result["messages"]:
#     m.pretty_print()

read_skills = [
    str(tc.get("args"))
    for m in result["messages"]
    for tc in (getattr(m, "tool_calls", None) or [])
    if "SKILL.md" in str(tc.get("args"))
]
print(f"\n实际读取的 SKILL.md：{read_skills}")
