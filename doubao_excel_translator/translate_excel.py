import asyncio
import os

import pandas as pd
from openai import AsyncOpenAI  # 注意：导入异步客户端 AsyncOpenAI

# 初始化异步客户端（高并发基础：非阻塞调用）
API_KEY = os.getenv("ARK_API_KEY")
if not API_KEY:
    raise SystemExit("未找到 ARK_API_KEY，请先设置环境变量（火山方舟控制台 → API Key）")

async_client = AsyncOpenAI(
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    # Get API Key：https://console.volcengine.com/ark/region:ark+cn-beijing/apikey
    api_key=API_KEY,
)


# 定义单个任务的异步调用函数
async def single_chat_completion(sem, system_prompt, title, content, model="doubao-seed-2-1-pro-260915"):
    """
    单个大模型调用的异步函数，通过信号量控制并发数
    :param sem: 异步信号量（控制并发上限）
    :param system_prompt: 系统提示词
    :param title: 标题（来自Excel的title列）
    :param content: 摘要（来自Excel的abstract列）
    :param model: 模型ID
    :return: 大模型返回结果或异常信息
    """
    # 信号量控制：获取许可（达到并发上限时会阻塞，直到有任务完成释放许可）
    async with sem:
        try:
            # 异步调用大模型（非阻塞，相比同步版本能同时发起多个请求）
            completion = await async_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": f"{system_prompt}"},
                    {
                        "role": "user",
                        "content": (
                            "请只翻译下面这一条内容（不要翻译提示词中的示例）：\n"
                            f"标题：{title}\n"
                            f"摘要：{content}"
                        ),
                    },
                ],
                # thinking={"type": "disabled"},
            )
            # 返回成功结果（携带原始索引相关信息，后续用于匹配Excel行）
            print(f"完成标题：{title} 的翻译")
            return {
                "status": "success",
                "result": completion.choices[0].message.content
            }
        except Exception as e:
            # 捕获异常，避免单个任务失败导致整个批量任务中断
            return {
                "status": "failed",
                "result": f"调用失败：{str(e)}"
            }


# 定义批量高并发处理函数
async def batch_chat_completion(system_prompt, task_list, max_concurrency=10):
    """
    批量高并发处理大模型调用
    :param system_prompt: 统一的系统提示词
    :param task_list: 任务列表，格式为 [(title1, content1), (title2, content2), ...]
    :param max_concurrency: 最大并发数（根据API限流和服务器资源调整，不宜过大）
    :return: 所有任务的执行结果列表（与任务列表顺序一一对应）
    """
    # 初始化信号量，设置最大并发数
    sem = asyncio.Semaphore(max_concurrency)

    # 创建所有异步任务（不会立即执行，只是封装任务）
    tasks = [
        single_chat_completion(sem, system_prompt, title, content)
        for title, content in task_list
    ]

    # 并发执行所有任务（非阻塞，等待所有任务完成后返回结果列表）
    # 结果列表的顺序与tasks列表完全一致，保证与Excel行对应
    results = await asyncio.gather(*tasks, return_exceptions=False)

    return results


# 定义Excel读写核心函数
def split_translation(text):
    """
    把模型输出拆成 (译文标题, 译文摘要)
    约定：标题一行 + 空行 + 摘要；解析失败时返回 (标题, None)
    """
    parts = text.strip().split("\n\n", 1)
    if len(parts) == 2 and parts[0].strip() and parts[1].strip():
        return parts[0].strip(), parts[1].strip()

    lines = text.strip().split("\n", 1)
    if len(lines) == 2 and lines[0].strip() and lines[1].strip():
        return lines[0].strip(), lines[1].strip()
    return text.strip(), None


def process_excel_with_ai(excel_path, output_excel_path, system_prompt, max_concurrency=10):
    """
    从Excel读取数据，高并发调用AI，结果写入新Excel
    :param excel_path: 输入Excel文件路径（.xlsx/.xls）
    :param output_excel_path: 输出Excel文件路径（保存处理结果）
    :param system_prompt: AI系统提示词
    :param max_concurrency: 最大并发数
    """
    try:
        # 1. 读取Excel文件，提取指定列（title和abstract）
        print("正在读取Excel文件...")
        df = pd.read_excel(excel_path)

        # 校验必要列是否存在
        required_columns = ["title", "abstract"]
        for col in required_columns:
            if col not in df.columns:
                raise ValueError(f"Excel文件中缺少必要列：{col}，请检查列名是否正确")

        # 处理空值：将title/abstract列的空值填充为默认文本，避免调用失败
        df["title"] = df["title"].fillna("无标题")
        df["abstract"] = df["abstract"].fillna("无摘要")

        # 2. 格式化任务列表（同行的title和abstract一一对应）
        task_list = list(zip(df["title"].tolist(), df["abstract"].tolist()))
        print(f"Excel读取完成，共获取 {len(task_list)} 条任务数据，开始高并发调用AI...")

        # 3. 运行异步批量任务（高并发处理）
        final_results = asyncio.run(batch_chat_completion(system_prompt, task_list, max_concurrency))

        # 4. 按行回填：第 i 条任务的结果只能写回第 i 行
        print("AI调用完成，正在将译文按行写回 title / abstract 列...")
        success, failed = 0, 0
        for i, res in enumerate(final_results):
            row_index = df.index[i]
            if res["status"] != "success":
                failed += 1
                print(f"第 {i + 1} 条翻译失败，保留原文：{res['result']}")
                continue

            translated_title, translated_abstract = split_translation(res["result"])
            if not translated_abstract:
                failed += 1
                print(f"第 {i + 1} 条输出无法拆出标题与摘要，保留原文：{res['result']!r}")
                continue

            df.at[row_index, "title"] = translated_title
            df.at[row_index, "abstract"] = translated_abstract
            success += 1

        # 5. 保存处理后的Excel文件
        df.to_excel(output_excel_path, index=False)
        print(f"翻译完成：成功 {success} 条，失败 {failed} 条")
        print(f"结果已保存至：{output_excel_path}")

    except FileNotFoundError:
        print(f"错误：找不到Excel文件，请检查路径是否正确：{excel_path}")
    except ValueError as ve:
        print(f"错误：{str(ve)}")
    except Exception as e:
        print(f"错误：处理过程中出现异常：{str(e)}")


# 主函数：用于测试和调用
if __name__ == "__main__":
    system_prompt = r"""
        ### 学术翻译提示词（标题+摘要）
        **角色设定**：请扮演一位资深机器学习与计算机科学学术翻译专家，拥有丰富的论文翻译经验，熟悉表示学习、检索系统等领域的标准术语，且能严格遵守格式规范。

        **任务描述**：将用户消息中给出的英文标题和摘要准确翻译成中文，需同时满足翻译质量准则与格式规范要求。

        #### 核心翻译准则（需严格遵循）
        1. **术语精准性**：使用领域标准中文术语（如：representation learning→表示学习、retrieval systems→检索系统、orthogonal transformations→正交变换、affine transformations→仿射变换、zero-shot performance→零样本性能），避免歧义。
        2. **符号保留**：数学符号（如 λ-Orthogonality）完整保留原形式（译为 λ-正交性，希腊字母 λ 不替换），术语结构与原文一致。
        3. **学术风格**：保持正式、严谨的语气，遵循原文逻辑链（背景→问题→方法→实验→代码），确保翻译后论证流畅自然。
        4. **一致性**：重复术语（如 compatible representation learning）需统一译法，贯穿标题与摘要。
        5. **完整性**：不遗漏任何信息（包括代码链接），准确传达原文的研究价值与贡献。

        #### 输出格式严格要求（强制遵守，违者视为不合格）
        1. **标题排版**：翻译后的标题单独占一行，无任何前缀、后缀或多余字符。
        2. **间距规则**：标题行之后必须插入**两个连续换行符**（即空出一行），再开始摘要的翻译内容。
        3. **摘要结构**：摘要翻译需完全对应原文的段落结构（原文为一段则译为一段，多段则对应分段），不得擅自拆分或合并。
        4. **代码链接保留**：摘要末尾的代码链接部分需**100% 保留原始格式**，包括最外层的反引号、`\href{链接地址}{显示文本}` 标签、链接中的 `\_` 转义以及标签内/外的标点位置，不得修改、省略或替换任何内容。
        5. **仅输出译文**：只输出标题与摘要的译文，不要复述原文、不要解释、不要添加任何标注或说明文字。

        #### 格式示例（仅示范排版，内容与待译文本无关，请勿套用其中的译文与术语）
        面向低资源语音识别的对比式预训练

        自监督预训练降低了对标注语音数据的依赖。然而，将此类模型适配到低资源语言仍然代价高昂。我们提出一种对比目标，将声学帧与多语言文本嵌入对齐，在仅 10 小时标注音频的条件下将词错误率降低 12%。代码可获取于：\href{`https://github.com/example/contrastive-asr.git}{https://github.com/example/contrastive\_asr}.`
        """

    import argparse

    parser = argparse.ArgumentParser(
        description="用豆包（火山方舟）大模型批量翻译 Excel 中的 title / abstract 列，译文就地回填"
    )
    parser.add_argument("--input", default="sample_input.xlsx",
                        help="输入 Excel 路径，需含 title、abstract 两列（默认：sample_input.xlsx）")
    parser.add_argument("--output", default="sample_output.xlsx",
                        help="译文回填后的输出路径（默认：sample_output.xlsx）")
    parser.add_argument("--concurrency", type=int, default=10,
                        help="最大并发数，按 API 限流调整（默认：10）")
    args = parser.parse_args()

    process_excel_with_ai(
        excel_path=args.input,
        output_excel_path=args.output,
        system_prompt=system_prompt,
        max_concurrency=args.concurrency,
    )
