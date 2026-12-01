# AI 教学智能体团队

基于 [agno](https://github.com/agno-agi/agno) + Streamlit 的多智能体教学助手。输入一个主题，四个智能体协同生成完整的学习资料包，并自动保存到本地。

## 智能体分工

| 智能体 | 角色 | 是否联网 |
| --- | --- | --- |
| 教授 | 生成涵盖基础概念、进阶主题与前沿发展的综合知识库 | 否 |
| 学业顾问 | 制定结构化、分阶段的学习路线图（含时间投入预估） | 否 |
| 研究馆员 | 联网策展高质量学习资源（博客 / GitHub / 文档 / 视频 / 课程） | 是 |
| 助教 | 联网编写练习材料、习题与动手项目，附详细解析 | 是 |

模型统一使用国内大模型 **智谱 GLM-5.3**，通过 OpenAI 兼容协议接入；联网搜索走智谱 Web Search 接口。

## 目录结构

```
ai_teaching_agent_team/
├── teaching_agent_team.py   # Streamlit 入口
├── requirements.txt         # 依赖清单
└── outputs/                 # 生成结果自动保存到此（时间戳命名，避免覆盖）
```

## 环境准备

```bash
pip install -r requirements.txt
```

需要一个智谱 AI 的 API Key，在运行后的页面侧边栏输入。

## 运行

```bash
streamlit run teaching_agent_team.py
```

> Windows 下若 `streamlit` 不在 PATH，改用：`python -m streamlit run teaching_agent_team.py`

启动后浏览器会打开本地页面（默认 `http://localhost:8501`）。

## 使用

1. 在左侧边栏输入智谱 AI API Key
2. 在输入框填写想学习的主题（如「机器学习」「LoRA」）
3. 点击「开始」，等待四个智能体依次输出
4. 结果会直接显示在页面上，同时合并保存为 `outputs/<主题>_<时间戳>.md`

终端中也会打印每个智能体的详细响应，便于调试。
