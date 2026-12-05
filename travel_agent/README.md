# AI 旅行规划助手（智谱 GLM）

基于 [Streamlit](https://streamlit.io/) 与 [Agno](https://github.com/agno-agi/agno) 构建的 AI 旅行规划小工具：输入目的地、旅行天数和出发日期，双 Agent 协作——先**联网调研**，再**逐日规划**，最后把行程导出为 `.ics` 日历文件。

![运行界面](img.png)

## 功能特性

- **联网调研**：调用智谱（BigModel）Web Search API 搜索景点、餐饮、住宿与交通信息，从结果中筛选出信息密度最高的 3–5 篇文章。
- **双 Agent 协作**：
  - `研究助手`：负责联网检索、去重、剔除广告，输出结构化调研资料。
  - `行程规划师`：只依据调研资料起草逐日行程，资料中没有的信息一律标注「需核实」，不编造票价、营业时间等事实。
- **行程约束**：每天最多 4 个活动、同一天景点安排在同一片区避免折返、写清景点间交通方式、换酒店当天说明行李处理、最后一天预留返程时间。
- **导出日历**：将 `Day N:` 格式的行程解析为全天事件，生成标准 `.ics` 文件，可导入 Google Calendar / Apple 日历 / Outlook 等。
- **自动保存**：每次生成的行程自动保存为 `travel_itinerary_<时间戳>.md`，方便回看与版本对比。

## 目录结构

```
travel_agent/
├── zhipu_travel_agent.py              # 主程序（Streamlit + Agno）
├── img.png                            # 运行界面截图
├── travel_itinerary_20261205_142010.md # 一次实际运行的输出示例
└── README.md
```

## 环境准备

```bash
pip install streamlit agno httpx icalendar
```

需要一枚**智谱（BigModel）API Key**：模型调用与联网搜索共用同一个 Key，可在 https://open.bigmodel.cn 申请。

## 运行方式

```bash
streamlit run zhipu_travel_agent.py
```

启动后在页面中：

1. 输入智谱 API Key；
2. 填写目的地（如「西安」）、旅行天数、出发日期；
3. 点击「生成行程」，等待调研与规划完成；
4. 点击「下载行程（.ics 日历）」导入日历。

## 示例输出

[`travel_itinerary_20261205_142010.md`](./travel_itinerary_20261205_142010.md) 是一次实际运行的保存结果（西安 3 天行程），格式如下：

```text
Day 1:
上午：抵达西安。若飞机到咸阳机场，可乘机场大巴或地铁4号线转2号线至钟楼……
中午：从永宁门下城墙，步行至书院门逛字画古文化街……
下午：从书院门步行前往钟鼓楼……
晚上：步行至回民街晚餐，推荐腊汁肉夹馍、牛羊肉泡馍……
住宿：钟鼓楼/永宁门附近酒店，本行程三天不换住处……

Day 2:
……
```

> 注：输出中未核实的信息会明确写「需核实」，避免误导。

## 工作流程

```text
用户输入（目的地 / 天数 / 出发日期）
        │
        ▼
  ┌─────────────┐   调用智谱 Web Search API
  │  研究助手    │ ──────────────────────────► 筛选 3–5 篇高价值文章
  └─────────────┘
        │ 结构化调研资料
        ▼
  ┌─────────────┐
  │ 行程规划师   │ ──► 逐日行程（Day 1 ~ Day N）
  └─────────────┘
        │
        ├──► 页面展示
        ├──► 自动保存 travel_itinerary_<时间戳>.md
        └──► 生成并下载 travel_itinerary.ics
```

## 主要配置

| 配置项 | 位置 | 说明 |
| --- | --- | --- |
| `ZHIPU_BASE_URL` | `zhipu_travel_agent.py` | 智谱 OpenAI 兼容接口地址 |
| `ZHIPU_MODEL_ID` | `zhipu_travel_agent.py` | 使用的模型，默认 `glm-5.3` |
| `ZHIPU_SEARCH_ENGINE` | `zhipu_travel_agent.py` | 联网搜索引擎，默认 `search_pro` |
| `max_tokens` | `planner` Agent | 行程输出上限，默认 8192 |

## 注意事项

- `.ics` 导出依赖行程严格以 `Day 1:`、`Day 2:` 等开头；若模型未按格式输出，程序会退化为把全文放入一个全天事件。
- 联网搜索单次查询截断到 70 字符，最多返回 6 条结果。
- 本工具仅供行程参考，票价、营业时间、演出场次等请以官方渠道为准。
