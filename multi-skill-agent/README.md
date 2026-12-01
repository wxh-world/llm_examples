# multi-skill-agent

用 `deepagents` + 智谱 GLM-4.5 演示「一个 Agent 挂载多个 Skill，按任务自动选择并加载」的最小可运行示例。

技能采用**渐进式披露**：system prompt 里只放技能名称 + 描述 + 路径，模型判断任务相关时才 `read_file` 读取 `SKILL.md` 正文，并按其中的流程执行。

## 目录结构

```
multi-skill-agent/
├── multi_skill_agent.py     # 入口脚本
├── helloworld.py            # 代码审查示例的目标文件
├── skills/
│   ├── code-reviewer/SKILL.md
│   ├── emoji-translator/SKILL.md
│   └── travel-planner/SKILL.md
├── .env                     # ZHIPUAI_API_KEY / ZHIPUAI_BASE_URL（不要提交）
└── .gitignore
```

## 环境依赖

```
pip install deepagents langchain python-dotenv
```

`.env` 需要两项：

```
ZHIPUAI_API_KEY=你的密钥
ZHIPUAI_BASE_URL=https://open.bigmodel.cn/api/paas/v4
```

## 运行

```
python multi_skill_agent.py
```

在脚本底部 `main_agent.invoke(...)` 的消息处切换提问，可验证不同技能的选择：

| 提问示例 | 应读取的技能 |
| --- | --- |
| 审查一下我当前项目下 helloworld.py 的代码 | code-reviewer |
| 将「我要死了」翻译为表情包 | emoji-translator |
| 帮我生成一个 3 天南宁旅游的规划 | travel-planner |
| 历史上的今天有啥大事发生 | 无（不应读取任何 SKILL.md） |

## 如何确认技能真的被使用

脚本输出两段信息：

```
===== system prompt 中的技能清单 =====
技能清单: ['code-reviewer', 'emoji-translator', 'travel-planner']

实际读取的 SKILL.md：["{'file_path': '/skills/travel-planner/SKILL.md'}"]
```

- `技能清单` 是**全量目录**，三个技能始终都在，只说明技能加载成功，不代表本次使用了谁
- `实际读取的 SKILL.md` 才是判据：里面出现的路径就是模型真正遵循的技能；为空说明模型按自己的理解回答

## 工作流程

1. `SkillsMiddleware` 扫描 `skills/` 下的子目录，解析每个 `SKILL.md` 的 YAML frontmatter
2. 把技能清单注入 system prompt
3. 模型判断任务是否命中某个技能，命中则 `read_file` 读取 `SKILL.md` 并按其步骤执行
4. 脚本末尾从消息轨迹中提取实际读取的 `SKILL.md` 路径

## Windows 兼容说明

`deepagents 0.3.5` 的 `FilesystemBackend.ls_info` 在 `virtual_mode` 下返回带反斜杠的虚拟路径（如 `/\skills\travel-planner/`），`SkillsMiddleware` 拼接 `SKILL.md` 路径后会变成非法路径，导致所有技能被静默跳过（system prompt 显示 `No skills available yet`）。

脚本中的 `PosixFilesystemBackend` 覆写 `ls_info`，把路径统一归一化为 POSIX 格式解决该问题。若后续升级 `deepagents` 修复了此问题，可尝试移除该子类。

另外，backend 根目录取自脚本所在目录，因此**任意工作目录运行都能正确找到 `skills/`**。

## 新增技能

在 `skills/` 下新建目录并放入 `SKILL.md`：

```markdown
---
name: my-skill
description: 说明何时使用该技能
---
# My Skill
...技能步骤...
```

`name` 必须与目录名一致，重启脚本即可生效。
