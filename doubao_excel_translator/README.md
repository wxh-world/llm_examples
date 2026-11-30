# doubao_excel_translator

用豆包大模型（火山方舟）批量翻译 Excel 中的论文**标题（title）与摘要（abstract）**，译文按行就地回填，保留 `\href` 等 LaTeX 格式。

## 功能

- 读取 Excel，逐行取 `title` / `abstract` 两列调用豆包翻译。
- 异步高并发（默认 10 并发，可调），结果严格按行对应回填，不错位。
- 单条失败不中断整体，失败行保留英文原文并在终端提示。
- 翻译提示词约束：术语统一、希腊字母保留、摘要末尾代码链接 `\href{...}` 100% 原样保留。

## 依赖

```bash
pip install openai pandas openpyxl
```

## 配置

在火山方舟控制台开通豆包模型并创建 API Key，写入环境变量（脚本不写死 Key）：

```powershell
# PowerShell（当前会话有效）
$env:ARK_API_KEY="你的 API Key"

# 或长期生效（重开终端后有效）
setx ARK_API_KEY "你的 API Key"
```

## 运行

仓库自带示例文件：`sample_input.xlsx`（输入）→ `sample_output.xlsx`（输出）。

开箱即用（翻译同目录的 `sample_input.xlsx`）：

```bash
python translate_excel.py
```

自定义输入输出与并发：

```bash
python translate_excel.py --input my_papers.xlsx --output my_papers_zh.xlsx --concurrency 20
```

## 数据格式约定

| 项 | 要求 |
|---|---|
| 输入列 | 必须含 `title`、`abstract` 两列（列名严格一致） |
| 空值 | 自动填充为「无标题」「无摘要」 |
| 输出 | 在原列上**就地覆盖**为中文译文，不新增列 |
| 失败行 | 翻译失败或输出无法拆分时，保留原文并打印提示 |
| 输出结构 | 译文标题一行 + 空行 + 译文摘要；摘要末尾代码链接原样保留 |

## 模型说明

默认模型 `doubao-seed-2-1-pro-260915`（术语准确度与指令遵循更稳，适合强格式约束任务）。批量、控成本时在 `translate_excel.py` 的 `single_chat_completion` 中把 `model` 改为 `doubao-seed-2.1-lite`。

如需关闭深度思考以提速省成本，可在 `chat.completions.create` 中传入 `thinking={"type": "disabled"}`（代码中已留注释位置）。

## 文件说明

```
doubao_excel_translator/
├── translate_excel.py   # 主脚本：读取 Excel → 并发翻译 → 回填输出
├── sample_input.xlsx    # 示例输入（含 title / abstract 列）
├── sample_output.xlsx   # 示例输出
└── README.md
```
