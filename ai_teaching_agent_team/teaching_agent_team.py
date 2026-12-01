from datetime import datetime
from pathlib import Path

import streamlit as st
from agno.agent import Agent
from agno.run.agent import RunOutput
from agno.models.openai.like import OpenAILike
import httpx
from agno.utils.pprint import pprint_run_response

# 智谱 AI 的 OpenAI 兼容接口地址
ZHIPU_BASE_URL = "https://open.bigmodel.cn/api/paas/v4"
# 国内大模型：智谱 GLM-5.3
ZHIPU_MODEL_ID = "glm-5.3"
# 智谱联网搜索接口
ZHIPU_WEB_SEARCH_URL = "https://open.bigmodel.cn/api/paas/v4/web_search"
ZHIPU_SEARCH_ENGINE = "search_pro"


def get_zhipu_model():
    """返回智谱 GLM-5.3 模型实例（通过 OpenAI 兼容协议接入国内大模型）"""
    return OpenAILike(
        id=ZHIPU_MODEL_ID,
        api_key=st.session_state['zhipu_api_key'],
        base_url=ZHIPU_BASE_URL,
    )


def zhipu_web_search(query: str) -> str:
    """调用智谱 Web Search API 联网搜索，返回网页标题、摘要和链接。

    参数:
        query: 需要搜索的内容，建议不超过 70 个字符

    返回:
        格式化后的搜索结果文本
    """
    try:
        response = httpx.post(
            ZHIPU_WEB_SEARCH_URL,
            headers={"Authorization": f"Bearer {st.session_state['zhipu_api_key']}"},
            json={
                "search_query": query[:70],
                "search_engine": ZHIPU_SEARCH_ENGINE,
                "search_intent": False,
                "count": 6,
                "content_size": "medium",
            },
            timeout=30,
        )
        response.raise_for_status()
        results = response.json().get("search_result", [])
    except Exception as e:
        return f"搜索失败：{e}"

    if not results:
        return "没有搜索到相关结果。"

    lines = []
    for i, item in enumerate(results, 1):
        lines.append(
            f"{i}. {item.get('title', '')}\n"
            f"摘要：{item.get('content', '')[:400]}\n"
            f"来源：{item.get('media', '')} | {item.get('link', '')} | {item.get('publish_date', '')}"
        )
    return "\n\n".join(lines)


# 设置页面配置
st.set_page_config(page_title="👨‍🏫 AI 教学智能体团队", layout="centered")

# 初始化 API Key 和主题的会话状态
if 'zhipu_api_key' not in st.session_state:
    st.session_state['zhipu_api_key'] = ''
if 'topic' not in st.session_state:
    st.session_state['topic'] = ''

# Streamlit 侧边栏：配置 API Key
with st.sidebar:
    st.title("API Key 配置")
    st.session_state['zhipu_api_key'] = st.text_input("请输入智谱 AI API Key", type="password").strip()

    # 说明终端输出
    st.info("提示：模型调用与联网搜索共用同一个智谱 API Key；执行完成后也可以在终端中查看智能体的详细响应。")

# 校验 API Key
if not st.session_state['zhipu_api_key']:
    st.error("请在侧边栏中输入智谱 AI API Key。")
    st.stop()

# 创建教授智能体（原 KnowledgeBuilder）
professor_agent = Agent(
    name="教授",
    role="研究与知识专家",
    model=get_zhipu_model(),
    instructions=[
        "围绕给定主题，创建一份涵盖基础概念、进阶主题与前沿发展的综合知识库。",
        "先从第一性原理解释该主题，包含关键术语、核心原理与实际应用，整理成一份详细报告，让初学者也能从中获得最大价值。",
        "确保内容排版清晰、易于阅读，使用 Markdown 格式输出。",
    ],
    debug_mode=True,
    markdown=True,
)

# 创建学业顾问智能体（原 RoadmapArchitect）
academic_advisor_agent = Agent(
    name="学业顾问",
    role="学习路径设计师",
    model=get_zhipu_model(),
    instructions=[
        "基于给定主题的知识库，制定一份详细的学习路线图。",
        "将主题拆解为逻辑清晰的子主题，并按进阶顺序排列，输出一份包含全部子主题的详细路线图报告，帮助学习者成为该主题的专家。",
        "为每个阶段标注预计所需的时间投入。",
        "以清晰、结构化的 Markdown 格式呈现路线图。",
    ],
    debug_mode=True,
    markdown=True
)

# 创建研究馆员智能体（原 ResourceCurator）
research_librarian_agent = Agent(
    name="研究馆员",
    role="学习资源专家",
    model=get_zhipu_model(),
    tools=[zhipu_web_search],
    instructions=[
        "为给定主题整理一份高质量的学习资源清单。",
        "使用 `zhipu_web_search` 联网搜索工具查找最新且相关的学习资料。",
        "收录技术博客、GitHub 仓库、官方文档、视频教程和课程。",
        "以策展清单的形式呈现资源，并附上说明与质量评估，使用 Markdown 格式输出。",
    ],
    debug_mode=True,
    markdown=True,
)

# 创建助教智能体（原 PracticeDesigner）
teaching_assistant_agent = Agent(
    name="助教",
    role="习题创作者",
    model=get_zhipu_model(),
    tools=[zhipu_web_search],
    instructions=[
        "为给定主题创建全面的练习材料。",
        "使用 `zhipu_web_search` 联网搜索工具查找例题与实际应用场景。",
        "包含进阶练习、测验、动手项目和真实应用场景。",
        "确保材料与学习路线图的进阶顺序保持一致。",
        "为所有练习材料提供详细的解答与解析，使用 Markdown 格式输出。",
    ],
    debug_mode=True,
    markdown=True,
)

# Streamlit 主界面
st.title("👨‍🏫 AI 教学智能体团队")
st.markdown("输入一个主题，生成详细的学习路径与学习资源")

# 功能说明
st.info("💡 四个智能体将协同工作：教授生成知识库、学业顾问规划学习路线、研究馆员策展学习资源（联网搜索）、助教编写练习材料（联网搜索）。完成后结果将直接显示在下方。")

# 主题输入框
st.session_state['topic'] = st.text_input("输入你想学习的主题：",
                                          placeholder="例如：机器学习、LoRA 等")

# 开始按钮
if st.button("开始"):
    if not st.session_state['topic']:
        st.error("请输入一个主题。")
    else:
        # 生成响应时显示加载动画
        with st.spinner("正在生成知识库..."):
            professor_response: RunOutput = professor_agent.run(
                f"主题是：{st.session_state['topic']}"
            )

        with st.spinner("正在生成学习路线图..."):
            academic_advisor_response: RunOutput = academic_advisor_agent.run(
                f"主题是：{st.session_state['topic']}"
            )

        with st.spinner("正在整理学习资源..."):
            research_librarian_response: RunOutput = research_librarian_agent.run(
                f"主题是：{st.session_state['topic']}"
            )

        with st.spinner("正在创建练习材料..."):
            teaching_assistant_response: RunOutput = teaching_assistant_agent.run(
                f"主题是：{st.session_state['topic']}"
            )

        # 使用 pprint_run_response 在 Streamlit 界面中显示响应
        st.markdown("### 教授响应：")
        st.markdown(professor_response.content)
        pprint_run_response(professor_response, markdown=True)
        st.divider()

        st.markdown("### 学业顾问响应：")
        st.markdown(academic_advisor_response.content)
        pprint_run_response(academic_advisor_response, markdown=True)
        st.divider()

        st.markdown("### 研究馆员响应：")
        st.markdown(research_librarian_response.content)
        pprint_run_response(research_librarian_response, markdown=True)
        st.divider()

        st.markdown("### 助教响应：")
        st.markdown(teaching_assistant_response.content)
        pprint_run_response(teaching_assistant_response, markdown=True)
        st.divider()

        # 把所有响应合并保存到本地 Markdown 文件（outputs 目录，时间戳命名避免覆盖）
        out_dir = Path(__file__).resolve().parent / "outputs"
        out_dir.mkdir(exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        save_path = out_dir / f"{st.session_state['topic']}_{stamp}.md"
        save_path.write_text(
            f"# 主题：{st.session_state['topic']}\n\n"
            f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"## 教授：知识库\n\n{professor_response.content}\n\n"
            f"## 学业顾问：学习路线图\n\n{academic_advisor_response.content}\n\n"
            f"## 研究馆员：学习资源\n\n{research_librarian_response.content}\n\n"
            f"## 助教：练习材料\n\n{teaching_assistant_response.content}\n",
            encoding="utf-8",
        )
        st.success(f"所有响应已保存到：{save_path}")

# 智能体介绍
st.markdown("---")
st.markdown("### 关于这些智能体：")
st.markdown("""
- **教授**：研究主题并创建详细的知识库。
- **学业顾问**：为该主题设计结构化的学习路线图。
- **研究馆员**：联网策展高质量的学习资源。
- **助教**：联网查找并创建练习材料、习题和项目。
""")
