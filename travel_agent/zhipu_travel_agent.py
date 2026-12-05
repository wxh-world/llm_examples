from textwrap import dedent
from agno.agent import Agent
from agno.run.agent import RunOutput
import httpx
import streamlit as st
import re
from agno.models.openai import OpenAIChat
from icalendar import Calendar, Event
from datetime import datetime, timedelta
from pathlib import Path
# 智谱（BigModel）OpenAI 兼容接口
ZHIPU_BASE_URL = "https://open.bigmodel.cn/api/paas/v4"
ZHIPU_MODEL_ID = "glm-5.3"
# 智谱联网搜索接口
ZHIPU_WEB_SEARCH_URL = "https://open.bigmodel.cn/api/paas/v4/web_search"
ZHIPU_SEARCH_ENGINE = "search_pro"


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
            headers={"Authorization": f"Bearer {zhipu_api_key}"},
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


def _clean_text(text: str) -> str:
    """把 Markdown 文本清理成适合日历显示的纯文本。"""
    text = re.sub(r'^[ \t]*[-*_]{3,}[ \t]*$', '', text, flags=re.MULTILINE)  # 分隔线
    text = re.sub(r'^[ \t]*#{1,6}[ \t]*', '', text, flags=re.MULTILINE)       # 标题
    text = re.sub(r'^[ \t]*>[ \t]?', '', text, flags=re.MULTILINE)            # 引用
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)                              # 粗体
    text = text.replace('**', '')                                             # 残留粗体标记
    text = re.sub(r'^[ \t]*[-*+][ \t]+', '· ', text, flags=re.MULTILINE)      # 列表
    text = text.replace('→', '，然后')
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def generate_ics_content(plan_text: str, start_date: datetime = None) -> bytes:
    """
        根据行程文本生成 ICS 日历文件。

        参数:
            plan_text: 行程文本，每天以「Day 1:」「Day 2:」开头
            start_date: 行程开始日期，默认为今天

        返回:
            bytes: ICS 文件内容
        """
    cal = Calendar()
    cal.add('prodid', '-//AI Travel Planner//github.com//')
    cal.add('version', '2.0')

    if start_date is None:
        start_date = datetime.today()

    # 按「Day N」切分，兼容中英文冒号
    day_pattern = re.compile(r'Day\s*(\d+)\s*[:：]?\s*(.*?)(?=Day\s*\d+|$)', re.DOTALL)
    matches = day_pattern.findall(plan_text)

    # 同一天可能被输出多次（总览 + 明细），只保留内容最详细的一段
    day_map = {}
    for day_num, content in matches:
        day_num = int(day_num)
        if len(content.strip()) > len(day_map.get(day_num, "")):
            day_map[day_num] = content

    if not day_map:  # 没有识别到「Day N」结构时，把全部内容放进一个全天事件
        event = Event()
        event.add('summary', "旅行行程")
        event.add('description', _clean_text(plan_text))
        event.add('dtstart', start_date.date())
        event.add('dtend', start_date.date() + timedelta(days=1))
        event.add("dtstamp", datetime.now())
        cal.add_component(event)
    else:
        # 逐天生成全天事件
        for day_num in sorted(day_map):
            current_date = start_date + timedelta(days=day_num - 1)

            event = Event()
            event.add('summary', f"第 {day_num} 天行程")
            event.add('description', _clean_text(day_map[day_num]))

            event.add('dtstart', current_date.date())
            event.add('dtend', current_date.date() + timedelta(days=1))
            event.add("dtstamp", datetime.now())
            cal.add_component(event)

    return cal.to_ical()


# 页面设置
st.title("AI 旅行规划助手（智谱 GLM）")
st.caption("输入目的地和天数，AI 自动联网调研并生成个性化逐日行程，可导出为日历文件")

# 用 session_state 保存已生成的行程
if 'itinerary' not in st.session_state:
    st.session_state.itinerary = None

# 获取智谱 API Key（模型调用与联网搜索共用同一个 Key）
zhipu_api_key = st.text_input("请输入智谱（BigModel）API Key", type="password")

if zhipu_api_key:
    researcher = Agent(
        name="研究助手",
        role="根据用户偏好搜索旅行目的地、活动和住宿信息",
        model=OpenAIChat(id=ZHIPU_MODEL_ID, api_key=zhipu_api_key, base_url=ZHIPU_BASE_URL),
        description=dedent(
            """\
        你是一位世界级的旅行调研专家。给定一个旅行目的地和用户计划出行的天数，
        你需要联网检索资料，并从中筛选出最有价值的 3-5 篇文章交给后续的行程撰写者。
        后续撰写者只能看到你筛选后的内容，所以请只保留信息密度高、来源可靠的文章。
        """
        ),
        instructions=[
            "根据目的地和出行天数，生成 2 个搜索词（最多搜索 3 次），覆盖景点、餐饮、住宿和交通。",
            "对每个搜索词调用 `zhipu_web_search`，剔除重复、广告和与旅行无关的结果。",
            "最终只输出 3-5 篇最有价值的文章，每篇严格按以下格式：",
            "【文章1】标题：… 来源：… 发布时间：… 链接：…",
            "关键信息：用 120 字以内概括这篇文中与行程相关的景点、餐饮、住宿、交通信息。",
            "不要输出搜索过程或思考过程；资料不足时宁可少给，也不要凑数。",
        ],
        tools=[zhipu_web_search],
        add_datetime_to_context=True,
    )
    planner = Agent(
        name="行程规划师",
        role="根据用户偏好和调研结果起草行程",
        model=OpenAIChat(
            id=ZHIPU_MODEL_ID,
            api_key=zhipu_api_key,
            base_url=ZHIPU_BASE_URL,
            max_tokens=8192,
        ),
        description=dedent(
            """\
        你是一位资深旅行规划师。给定旅行目的地、出行天数和一份调研结果，
        你的目标是根据用户的需求与偏好起草一份行程。
        """
        ),
        instructions=[
            "根据目的地、出行天数和调研结果，起草一份包含每日活动安排和住宿建议的行程。",
            "行程要详略得当、安排均衡，尽量引用调研结果中的事实。",
            "同一天内部按上午、中午、下午、晚上、住宿的顺序写，每个时段另起一行，并写清景点之间的交通方式。",
            "每天最多安排 4 个活动，同一天的景点必须安排在同一个区（如南山、罗湖、大鹏），不要跨区折返。",
            "更换住宿地点的那天，要说明行李如何寄存或携带；最后一天若需返程，写清最晚出发时间并预留足够的交通时间。",
            "全文控制在 1200 字以内，避免内容被截断。",
            "直接从「Day 1:」开始写到最后一天，不要输出总览、目录、来源清单或行前要点等额外章节；交通、预约等提示写进对应那天的内容里。",
            "使用纯文本，不要使用 Markdown 粗体、分隔线或标题符号。",
            "不要编造事实；资料里没有的信息（票价、营业时间等）直接写「需核实」。",
            "必须严格按以下格式输出，方便导出日历：第一天以「Day 1:」开头，第二天以「Day 2:」开头，以此类推。",
        ],
        add_datetime_to_context=True,
    )

    # 用户输入目的地、旅行天数和出发日期
    destination = st.text_input("你想去哪里旅行？")
    num_days = st.number_input("计划旅行多少天？", min_value=1, max_value=30, value=7)
    start_date = st.date_input("出发日期", value=datetime.today())

    col1, col2 = st.columns(2)

    with col1:
        if st.button("生成行程"):
            with st.spinner("正在调研你的目的地……"):
                research_results: RunOutput = researcher.run(
                    f"请调研{destination}的{num_days}天旅行信息", stream=False
                )
                st.write("调研完成")

            with st.spinner("正在生成你的个性化行程……"):
                prompt = f"""
                目的地：{destination}
                行程天数：{num_days} 天

                以下是筛选后的资料（只有 3-5 篇）：
                {research_results.content}

                请只根据上面的资料生成逐日行程，从「Day 1:」开始标注每一天。
                资料里没有的信息（票价、营业时间、交通耗时等）请写「需核实」，不要自己编。
                同一天的景点要安排在同一片区，并写清从上一个点到下一个点怎么去。
                """
                response: RunOutput = planner.run(prompt, stream=False)
                # 保存到 session_state
                st.session_state.itinerary = response.content
                st.write(response.content)

                # 把生成结果保存到本文件所在目录（zhipu/）
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                start_dt = datetime.combine(start_date, datetime.min.time())
                out_dir = Path(__file__).resolve().parent
                md_path = out_dir / f"travel_itinerary_{stamp}.md"
                # ics_path = out_dir / f"travel_itinerary_{stamp}.ics"
                md_path.write_text(response.content, encoding="utf-8")
                # ics_path.write_bytes(generate_ics_content(response.content, start_dt))
                st.success(f"已保存到 {out_dir}：{md_path.name}")

    # 有行程时才显示下载按钮
    with col2:
        if st.session_state.itinerary:
            # 生成 ICS 文件
            start_dt = datetime.combine(start_date, datetime.min.time())
            ics_content = generate_ics_content(st.session_state.itinerary, start_dt)

            st.download_button(
                label="下载行程（.ics 日历）",
                data=ics_content,
                file_name="travel_itinerary.ics",
                mime="text/calendar"
            )
