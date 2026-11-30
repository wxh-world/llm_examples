# 个人工时统计系统（Personal Time Tracking）

一个基于 Python + Tkinter 的单文件桌面小工具，由 Trae 的 Vibe Coding 生成，用于记录每天的上下班打卡时间、自动计算有效工时，并按月查看统计结果与工时走势。

![技术栈](https://img.shields.io/badge/Python-3.8%2B-blue) ![GUI](https://img.shields.io/badge/GUI-Tkinter-lightgrey) ![图表](https://img.shields.io/badge/Chart-Matplotlib-orange)

## 功能特性

- **打卡记录管理**：图形界面添加、删除每日记录，数据自动持久化到 `attendance.csv`。
- **有效工时计算**：自动扣除午休、晚餐时间，并把早于 08:00 的打卡按 08:00 计算。
- **月份筛选**：下拉框按月份切换，表格、统计、图表联动刷新。
- **月度统计**：展示打卡天数、总工时、平均工时、最长 / 最短工时，并随机附赠一句「打工人鸡汤」。
- **工时可视化**：Matplotlib 散点图展示当月每日工时，只绘制有打卡记录的日期。
- **输入校验**：日期、时间均做正则 + `strptime` 双重校验，脏数据在读写时会被自动过滤。

## 环境要求

- Python 3.8 及以上
- 依赖库：

```bash
pip install matplotlib
```

`tkinter`、`csv`、`datetime`、`re`、`random` 均为 Python 标准库，无需额外安装。

> Windows 下 Matplotlib 中文显示使用 `SimHei` 字体；macOS / Linux 若缺少该字体，需要把代码中的
> `matplotlib.rcParams['font.sans-serif'] = ['SimHei']` 改为系统自带中文字体（如 `PingFang SC`、`Noto Sans CJK SC`）。

## 快速开始

```bash
python Personal_Time_Tracking.py
```

程序启动后会自动创建（或读取）当前目录下的 `attendance.csv`，窗口标题为「工时统计系统」。

## 使用说明

| 操作 | 说明 |
| --- | --- |
| ➕ 添加 | 弹窗填写日期 `YYYY-MM-DD`、最早打卡 `HH:MM`、最晚打卡 `HH:MM`，提交后立即刷新表格与统计 |
| 🗑️ 删除 | 在表格中选中一行后点击删除，记录会被同步从 CSV 中移除 |
| 选择月份 | 下拉框只列出数据中存在的月份，默认选中最新月份 |
| 表格 | 列：日期 / 上班卡 / 下班卡 / 有效工时，按日期倒序排列 |
| 统计区 | 当月打卡天数、总工时、平均工时、最长 / 最短工时 |
| 图表区 | 当月每日工时散点图，X 轴为日期（天） |

同一天重复添加会覆盖原有记录。

## 工时计算规则

`calculate_work_hours(start, end)` 以分钟为单位逐分钟累加：

1. 若上班打卡早于 **08:00**，按 **08:00** 起算；
2. 处于午休 **12:00–13:30** 或晚餐 **17:30–18:00** 的时间段不计入工时；
3. 其余时间计入，最终换算为小时并保留两位小数。

因此「有效工时」= 实际在岗时间 − 休息时间，早到不会被计入加班。

## 数据文件

文件固定为项目同目录下的 `attendance.csv`，UTF-8 编码，三列：

```csv
日期,最早打卡,最晚打卡
2025-02-12,08:23,19:20
2025-03-11,08:45,20:39
```

- 首行表头在读取时会被跳过，历史文件的英文表头（`Date,First Check-in,Last Check-out`）同样兼容。
- 日期不符合 `YYYY-MM-DD` 或时间不符合 `HH:MM` 的行会被静默忽略，不会导致程序崩溃。
- 保存时按日期升序重写整个文件，并保留备份前请先手动复制该文件。

## 代码结构

```text
Personal_Time_Tracking.py
├── load_data / save_data            # CSV 读写与脏数据过滤
├── show_add_window                  # 添加记录弹窗
├── delete_attendance                # 删除选中记录
├── calculate_work_hours             # 核心工时计算（扣除休息时间）
├── calculate_month_statistics       # 月度统计汇总
├── plot_daily_work_hours / update_canvas  # 散点图绘制与画布刷新
├── update_table / update_month_filter / on_month_selected  # 界面刷新联动
├── apply_theme                      # ttk 主题与配色
└── __main__                         # 窗口初始化、常量配置（休息时段、CSV 路径）
```

修改休息时段只需调整 `__main__` 中的 `LUNCH_START / LUNCH_END / DINNER_START / DINNER_END` 四个常量。

## 已知限制

- 全量重写 CSV，数据量很大时（数千行以上）会有明显延迟，个人使用场景足够。
- 图表标题中的年份写死为 `2025`，跨年使用时标题会与实际年份不符（数据本身不受影响）。
