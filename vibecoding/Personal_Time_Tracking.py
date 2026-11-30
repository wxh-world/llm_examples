import csv
import os
import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime, timedelta, time
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib
import re
import random


def load_data():
    """加载 CSV 数据"""
    if not os.path.exists(CSV_FILE):
        return {}

    data = {}
    with open(CSV_FILE, mode='r', newline='', encoding='utf-8') as file:
        reader = csv.reader(file)
        next(reader, None)  # 跳过表头
        for row in reader:
            if len(row) != 3:
                continue  # 跳过无效行

            date, first_in, last_out = row
            # 仅接受格式严格匹配 YYYY-MM-DD
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
                continue

            try:
                datetime.strptime(date, "%Y-%m-%d")  # 确保日期有效
                first_in_time = datetime.strptime(first_in, "%H:%M")
                last_out_time = datetime.strptime(last_out, "%H:%M")
                data[date] = (first_in_time, last_out_time)
            except ValueError:
                continue  # 跳过格式错误的数据
    return data


def save_data(data):
    """保存数据到 CSV"""
    with open(CSV_FILE, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(["日期", "最早打卡", "最晚打卡"])
        for date, (first_in, last_out) in sorted(data.items()):
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
                continue  # 避免写入错误数据
            writer.writerow([date, first_in.strftime("%H:%M"), last_out.strftime("%H:%M")])

    update_month_filter()  # 确保月份选择框更新


def show_add_window():
    """添加数据窗口"""
    add_window = tk.Toplevel(root)
    add_window.title("添加打卡记录")
    add_window.geometry("300x200")
    add_window.resizable(False, False)

    tk.Label(add_window, text="日期 (YYYY-MM-DD):").pack()
    entry_date = tk.Entry(add_window)
    entry_date.pack()

    tk.Label(add_window, text="最早打卡 (HH:MM):").pack()
    entry_first_in = tk.Entry(add_window)
    entry_first_in.pack()

    tk.Label(add_window, text="最晚打卡 (HH:MM):").pack()
    entry_last_out = tk.Entry(add_window)
    entry_last_out.pack()

    def submit():
        date = entry_date.get().strip()
        first_in = entry_first_in.get().strip()
        last_out = entry_last_out.get().strip()

        # 正则严格匹配 YYYY-MM-DD
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
            messagebox.showerror("错误", "日期格式应为 YYYY-MM-DD（如 2025-03-14）")
            return

        try:
            datetime.strptime(date, "%Y-%m-%d")  # 确保日期有效
        except ValueError:
            messagebox.showerror("错误", "无效的日期，请检查输入")
            return

        try:
            first_in_time = datetime.strptime(first_in, "%H:%M")
            last_out_time = datetime.strptime(last_out, "%H:%M")
        except ValueError:
            messagebox.showerror("错误", "时间格式应为 HH:MM（如 08:30）")
            return

        data = load_data()
        data[date] = (first_in_time, last_out_time)
        save_data(data)
        update_table()
        update_month_filter()  # 确保月份选择框更新
        calculate_month_statistics()
        plot_daily_work_hours()
        messagebox.showinfo("成功", "打卡记录已添加")
        add_window.destroy()

    tk.Button(add_window, text="提交", command=submit).pack(pady=10)


def delete_attendance():
    selected_item = table.selection()
    if not selected_item:
        messagebox.showwarning("警告", "请选择要删除的记录")
        return
    item = table.item(selected_item)
    date = item["values"][0]
    data = load_data()
    if date in data:
        del data[date]
        save_data(data)
        update_table()
        calculate_month_statistics()
        plot_daily_work_hours()
        messagebox.showinfo("成功", "记录已删除")


def calculate_work_hours(start, end):
    """计算有效工时，排除午休和晚餐时间，并确保8点前的打卡时间按8:00计算"""
    start_of_day = datetime.combine(start.date(), time(8, 0))  # 设定最早上班时间 8:00
    if start.time() < time(8, 0):  # 如果打卡时间早于 08:00，调整为 08:00
        start = start_of_day

    total_minutes = 0
    current = start

    while current < end:
        if LUNCH_START <= current.time() < LUNCH_END or DINNER_START <= current.time() < DINNER_END:
            current = datetime.combine(current.date(), LUNCH_END if current.time() < LUNCH_END else DINNER_END)
        else:
            total_minutes += 1
            current += timedelta(minutes=1)

    return total_minutes / 60  # 转换为小时


def calculate_month_statistics():
    """计算选择月份的工时统计"""
    month = selected_month.get()
    data = load_data()

    work_days = []
    work_hours = []

    for date, times in data.items():
        if date.startswith(month):
            work_days.append(date)
            work_hours.append(calculate_work_hours(*times))

    if not work_hours:
        label_stats.config(text="无数据")
        return

    total_hours = sum(work_hours)
    avg_hours = total_hours / len(work_hours)
    max_hours = max(work_hours)
    min_hours = min(work_hours)
    # 选择一个随机短语
    random_messages = [
        "审视自己的内心，从改变自己开始。", "我就是要站着，还把钱挣了。", "爱是超越时空永恒的力量。",
        "死亡不是生命的终点，遗忘才是。", "每个年轻人都不知道如何成长。", "生命的旅途中充满着幸运。",
        "我终于勇敢的对你说：我爱你。"
    ]
    random_quote = random.choice(random_messages)

    label_stats.config(
        text=f"打卡天数: {len(work_days)}\n"
             f"总工时:  {total_hours:.2f} 小时\t\t平均工时: {avg_hours:.2f} 小时\n"
             f"最长工时: {max_hours:.2f} 小时\t最短工时: {min_hours:.2f} 小时\n\n"
             f"{random_quote}")


def plot_daily_work_hours():
    """绘制指定月份的每日工时散点图，X 轴按天数大小排列，仅绘制有打卡记录的点"""
    data = load_data()
    month = selected_month.get()

    if not data or not month:
        messagebox.showwarning("警告", "请选择月份或数据为空")
        return

    # 清除之前的图表
    plt.clf()

    # 解析年份和月份
    year, month_num = map(int, month.split('-'))
    first_day = datetime(year, month_num, 1)

    # 如果是当前月份，最后一天是今天，否则是该月的最后一天
    if year == datetime.now().year and month_num == datetime.now().month:
        last_day = datetime.now()
    else:
        last_day = (first_day + timedelta(days=31)).replace(day=1) - timedelta(days=1)

    # 生成完整日期列表
    dates = [first_day + timedelta(days=i) for i in range((last_day - first_day).days + 1)]
    date_str_list = [d.strftime("%Y-%m-%d") for d in dates]  # 格式化为字符串
    day_labels = [d.day for d in dates]  # 仅显示日期数字（1, 2, 3,...）

    # 计算工时，默认填充 0
    work_hours = [0] * len(dates)

    # 仅存放有打卡记录的点
    plot_x, plot_y = [], []
    for i, date in enumerate(date_str_list):
        if date in data:  # 仅绘制有打卡记录的日期
            first_in, last_out = data[date]
            hours = calculate_work_hours(first_in, last_out)
            work_hours[i] = hours  # 记录工时
            plot_x.append(day_labels[i])  # X 轴改为数字
            plot_y.append(hours)

    # 创建新的散点图
    plt.figure(figsize=(7, 4))
    plt.scatter(plot_x, plot_y, color="b", label=f"{month} 每日工时", marker="o")

    plt.xticks(sorted(day_labels), rotation=45, fontsize=8)  # X 轴按数值排序
    plt.xlabel("日期（天）")
    plt.ylabel("工时（小时）")
    plt.title(f"2025 年 {month_num} 月每日工时")
    plt.legend()
    plt.grid(True)

    # 更新画布
    update_canvas()


def update_canvas():
    """更新 Matplotlib 画布"""
    for widget in frame_chart.winfo_children():
        widget.destroy()

    fig = plt.gcf()
    canvas = FigureCanvasTkAgg(fig, master=frame_chart)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)


def update_table():
    """更新 Tkinter 表格"""
    for row in table.get_children():
        table.delete(row)

    data = load_data()
    for date, (first_in, last_out) in sorted(data.items(), reverse=True):
        work_hours = calculate_work_hours(first_in, last_out)
        table.insert("", "end",
                     values=(date, first_in.strftime("%H:%M"), last_out.strftime("%H:%M"), f"{work_hours:.2f} 小时"))


def update_month_filter():
    """更新月份下拉选项"""
    data = load_data()
    months = sorted(set(date[:7] for date in data.keys()))

    month_dropdown["menu"].delete(0, "end")
    for month in months:
        month_dropdown["menu"].add_command(label=month, command=lambda value=month: on_month_selected(value))

    if months:
        selected_month.set(months[-1])  # 选择最新月份
        calculate_month_statistics()  # 更新统计数据
        plot_daily_work_hours()  # 选择最新月份时自动更新图表


def on_month_selected(value):
    """当用户选择月份时更新数据"""
    selected_month.set(value)
    calculate_month_statistics()
    plot_daily_work_hours()


def apply_theme(root):
    """美化界面风格"""
    style = ttk.Style()

    # 切换到现代主题
    style.theme_use("alt")

    # 统一主窗口和控件背景
    root.configure(bg="#F0F0F0")  # 设置主窗口背景色

    style.configure("TButton",
                    font=("Arial", 12),
                    background="#4A90E2",  # 按钮背景色
                    foreground="white",
                    padding=8,
                    borderwidth=2,
                    relief="flat")  # 取消默认立体边框，变得更现代

    style.map("TButton",
              background=[("active", "#357ABD")],  # 鼠标悬停时变色
              foreground=[("active", "white")])

    style.configure("TLabel",
                    font=("Arial", 11),
                    background="#F0F0F0")  # 让标签背景跟窗口一致

    style.configure("TFrame", background="#F0F0F0")  # 框架背景色

    style.configure("Treeview",
                    font=("Arial", 10),
                    background="white",
                    fieldbackground="white",
                    borderwidth=1)
    style.configure("Treeview.Heading",
                    font=("Arial", 11, "bold"),
                    background="#4A90E2",
                    foreground="white")


if __name__ == "__main__":

    # Matplotlib 中文支持
    matplotlib.rcParams['font.sans-serif'] = ['SimHei']
    matplotlib.rcParams['axes.unicode_minus'] = False

    CSV_FILE = "attendance.csv"

    LUNCH_START, LUNCH_END = time(12, 0), time(13, 30)
    DINNER_START, DINNER_END = time(17, 30), time(18, 0)
    # 创建 Tkinter 窗口
    root = tk.Tk()
    root.title("工时统计系统")
    root.geometry("800x600")

    apply_theme(root)  # 应用简约主题

    selected_month = tk.StringVar()

    frame_top = tk.Frame(root)
    frame_top.pack(pady=10)

    btn_add = tk.Button(frame_top, text="➕ 添加", command=show_add_window)
    btn_add.pack(side=tk.LEFT, padx=10)
    btn_del = tk.Button(frame_top, text="🗑️ 删除", command=delete_attendance)
    btn_del.pack(side=tk.LEFT, padx=10)

    tk.Label(frame_top, text="选择月份:", font=("Arial", 12)).pack(side=tk.LEFT, padx=5)
    month_dropdown = tk.OptionMenu(frame_top, selected_month, "")
    month_dropdown.pack(side=tk.LEFT, padx=5)

    columns = ("日期", "上班卡", "下班卡", "有效工时")
    table = ttk.Treeview(root, columns=columns, show="headings", height=8)
    for col in columns:
        table.heading(col, text=col)
        table.column(col, anchor="center")
    table.pack(pady=10, fill=tk.BOTH, expand=True)

    label_stats = tk.Label(root, font=("Arial", 12), anchor="center", justify="center")
    label_stats.pack(pady=10, fill=tk.X)

    frame_chart = tk.Frame(root)
    frame_chart.pack(pady=10, fill=tk.BOTH, expand=True)

    update_table()
    update_month_filter()
    root.mainloop()
