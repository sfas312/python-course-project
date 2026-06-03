from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "基于机器学习的肥胖风险等级预测与生活习惯可视化分析系统_实践报告.docx"
DATA = ROOT / "data" / "obesity_levels" / "ObesityDataSet_raw_and_data_sinthetic.csv"
METRICS = ROOT / "backend" / "artifacts" / "metrics.json"
SCHEMA = ROOT / "backend" / "artifacts" / "feature_schema.json"
SCREENSHOTS = ROOT / "screenshots"

TITLE = "基于机器学习的肥胖风险等级预测与生活习惯可视化分析系统"
ACCENT = RGBColor(31, 127, 114)
BLACK = RGBColor(0, 0, 0)


def set_run_font(run, size=10.5, bold=False, name="宋体", ascii_name="Times New Roman"):
    run.font.name = ascii_name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = BLACK


def set_paragraph_font(paragraph, size=10.5, bold=False):
    for run in paragraph.runs:
        set_run_font(run, size=size, bold=bold)


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(text)
    run._r.append(fld_end)
    set_run_font(run, size=9)


def shade_cell(cell, fill="E9F5F2"):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT, size=10):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    run = p.add_run(str(text))
    set_run_font(run, size=size, bold=bold)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def set_table_style(table):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
                p.paragraph_format.space_after = Pt(2)
                set_paragraph_font(p, 10)


def add_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    set_table_style(table)
    for i, header in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], header, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        shade_cell(table.rows[0].cells[i])
    for row_data in rows:
        row = table.add_row()
        for i, value in enumerate(row_data):
            align = WD_ALIGN_PARAGRAPH.CENTER if len(str(value)) < 18 else WD_ALIGN_PARAGRAPH.LEFT
            set_cell_text(row.cells[i], value, align=align)
    if widths:
        for row in table.rows:
            for idx, width in enumerate(widths):
                row.cells[idx].width = Cm(width)
    return table


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    if level == 1:
        p.paragraph_format.space_before = Pt(18)
        p.paragraph_format.space_after = Pt(8)
        run = p.add_run(text)
        set_run_font(run, size=15, bold=True, name="黑体")
    elif level == 2:
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        run = p.add_run(text)
        set_run_font(run, size=12, bold=True, name="黑体")
    else:
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        set_run_font(run, size=10.5, bold=True, name="黑体")
    return p


def add_para(doc, text="", first_line=True):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    p.paragraph_format.space_after = Pt(6)
    if first_line:
        p.paragraph_format.first_line_indent = Pt(21)
    run = p.add_run(text)
    set_run_font(run, 10.5)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style=None)
    p.paragraph_format.left_indent = Pt(21)
    p.paragraph_format.first_line_indent = Pt(-10.5)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run("• ")
    set_run_font(run, 10.5, bold=True)
    run = p.add_run(text)
    set_run_font(run, 10.5)
    return p


def add_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run(text)
    set_run_font(run, size=9, bold=True)


def add_image(doc, filename, caption, width=6.25, page_break_after=False):
    image_path = SCREENSHOTS / filename
    if image_path.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(str(image_path), width=Inches(width))
        add_caption(doc, caption)
        if page_break_after:
            doc.add_page_break()


def add_code_block(doc, title, path, max_lines=None):
    add_heading(doc, title, 3)
    code_path = ROOT / path
    text = code_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if max_lines:
        lines = lines[:max_lines]
        lines.append("...（完整代码见项目文件：" + path + "）")
    for chunk_start in range(0, len(lines), 35):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Pt(8)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run("\n".join(lines[chunk_start : chunk_start + 35]))
        run.font.name = "Consolas"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "等线")
        run.font.size = Pt(7.5)
        run.font.color.rgb = BLACK


def build():
    df = pd.read_csv(DATA)
    df["BMI"] = df["Weight"] / (df["Height"] ** 2)
    metrics = json.loads(METRICS.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(2.54)
    sec.right_margin = Cm(2.54)
    add_page_number(sec.footer.paragraphs[0])

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = BLACK

    # Cover
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("课程设计（Python）")
    set_run_font(run, 22, True, name="黑体")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("实践报告")
    set_run_font(run, 22, True, name="黑体")
    for _ in range(5):
        doc.add_paragraph()
    grade = doc.add_table(rows=2, cols=2)
    grade.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_style(grade)
    set_cell_text(grade.cell(1, 0), "成  绩", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
    set_cell_text(grade.cell(1, 1), "                ", size=12)
    doc.add_paragraph()
    cover_table = doc.add_table(rows=3, cols=2)
    cover_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_style(cover_table)
    cover_rows = [("题   目", TITLE), ("学   号", "【请填写】"), ("姓   名", "【请填写】")]
    for idx, (label, value) in enumerate(cover_rows):
        set_cell_text(cover_table.cell(idx, 0), label, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
        set_cell_text(cover_table.cell(idx, 1), value, align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
    for _ in range(5):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("2026 年 6 月")
    set_run_font(run, 12)
    doc.add_page_break()

    add_heading(doc, "一、前言", 1)
    add_para(
        doc,
        "本次课程设计为《Python 程序设计与数据分析》课程的综合实践环节，课程要求学生以真实公开数据集为基础，完成从数据获取、数据清洗、探索性分析、机器学习建模、模型评估到前端可视化展示和模型预测调用的完整项目流程。本项目选题为“基于机器学习的肥胖风险等级预测与生活习惯可视化分析系统”，以 UCI Machine Learning Repository 发布的 Obesity Levels 数据集为研究对象，围绕个人身体指标、饮食习惯、运动情况、交通方式等变量，分析其与肥胖风险等级之间的关系，并建立可用于肥胖等级预测的分类模型。",
    )
    add_para(
        doc,
        "肥胖问题是现代公共健康管理中的重要议题。随着生活节奏加快、久坐行为增加和高热量饮食普遍化，肥胖已不再只是单一体重指标问题，而是与饮食结构、运动频率、家族史、日常出行方式、电子设备使用时间等因素共同相关的综合健康风险。传统肥胖评估主要依赖 BMI 指数和人工判断，虽然计算简单，但难以充分利用多维生活习惯数据。机器学习方法能够从多因素数据中学习非线性关系，并通过模型输出不同风险等级，为个人健康管理、生活方式干预和数据化健康评估提供参考。",
    )
    add_para(
        doc,
        "本系统采用 Python 数据分析与 Web 前后端分离开发方案。后端基于 Pandas、NumPy、Scikit-learn 和 Flask 完成数据处理、特征工程、模型训练、模型保存和 API 服务；前端基于 Vue3、Vite 和 ECharts 实现数据概览、交互式可视化、模型对比和肥胖等级预测界面。系统训练了逻辑回归、K 近邻、决策树、随机森林和支持向量机五类模型，并以宏平均 F1 值作为主要比较指标，最终选择测试集综合表现最优的随机森林模型作为预测接口使用。通过本项目，课程要求中的数据预处理、至少三种机器学习模型对比、ECharts 图表展示、交互控件设计和前端调用后端模型预测等目标均得到了完整实现。",
    )

    add_heading(doc, "二、系统概述", 1)
    add_heading(doc, "2.1 现状描述", 2)
    add_para(
        doc,
        "当前肥胖风险评估常见做法是依据 BMI 或医生经验进行判断，但这种方式对生活习惯、运动频率、饮食模式等因素利用不足。随着健康管理数字化发展，利用机器学习模型对多维健康数据进行分类预测，已经成为辅助风险识别的重要方式。相比单一指标判断，机器学习模型可以综合身高、体重、年龄、家族超重史、高热量食物摄入、饮水量、运动频率、交通方式等变量，输出更细粒度的风险等级。",
    )
    add_heading(doc, "2.2 系统目标", 2)
    for item in [
        "完成 UCI 肥胖等级公开数据集的读取、清洗、预处理和特征工程。",
        "实现数据探索性分析，展示肥胖等级分布、交通方式分布、性别与等级交叉分布、数值特征相关性等图表。",
        "构建 5 种机器学习分类模型，完成 Accuracy、Precision、Recall、F1 等指标对比。",
        "保存最佳模型为 joblib 文件，并通过 Flask API 提供模型预测能力。",
        "开发 Vue3 + ECharts 前端界面，实现图表交互和用户输入特征后的肥胖等级预测。",
        "输出系统运行截图、模型评估结果和项目代码说明，为课程设计报告和答辩提供材料。",
    ]:
        add_bullet(doc, item)
    add_heading(doc, "2.3 开发方法", 2)
    add_para(
        doc,
        "本项目采用 Python 数据分析 + Flask 后端 API + Vue3 前端展示的前后端分离方案。后端使用 Pandas 读取 CSV 数据并完成 BMI 衍生特征构造，使用 Scikit-learn 中的 ColumnTransformer、StandardScaler 和 OneHotEncoder 构建预处理流水线，再结合多种分类算法训练模型。前端使用 Vue3 的响应式数据机制和 Fetch API 调用后端接口，使用 ECharts 绘制柱状图、折线图、饼图、热力图和混淆矩阵等图表。系统通过 Vite 代理将 /api 请求转发到 Flask 服务，实现开发阶段的前后端联调。",
    )
    add_heading(doc, "2.4 开发计划（一周日程）", 2)
    add_table(
        doc,
        ["日期", "任务"],
        [
            ["6月1日", "确定选题，下载 UCI 肥胖等级数据集，完成项目目录规划和数据读取验证。"],
            ["6月2日", "完成缺失值检查、BMI 衍生特征构造、类别变量分析和初步 EDA。"],
            ["6月3日", "训练逻辑回归、KNN、决策树、随机森林、SVM 五种模型，保存最佳模型。"],
            ["6月4日", "开发 Flask API 与 Vue3 前端页面，实现 ECharts 图表和交互控件。"],
            ["6月5日", "完成预测表单、API 测试页、系统联调、截图整理和报告撰写。"],
        ],
        [3.0, 12.0],
    )
    add_heading(doc, "2.5 小组分工表", 2)
    add_table(
        doc,
        ["成员姓名", "学号", "主要任务"],
        [
            ["【请填写】", "【请填写】", "数据分析与建模：数据清洗、BMI 特征构造、模型训练与评估、导出 best_model.joblib。"],
            ["【请填写】", "【请填写】", "后端开发：Flask API、模型加载、预测接口、数据预览和模型指标接口。"],
            ["【请填写】", "【请填写】", "前端开发：Vue3 页面、ECharts 图表、交互控件、预测表单和截图整理。"],
        ],
        [3.0, 3.0, 9.0],
    )

    add_heading(doc, "三、系统分析", 1)
    add_heading(doc, "3.1 功能分析", 2)
    modules = [
        ("数据预处理模块", "读取 CSV 数据，检查缺失值，新增 BMI 特征，完成数值和类别变量划分。"),
        ("探索性分析模块", "统计肥胖等级分布、交通方式分布、性别交叉分布、数值特征相关性。"),
        ("模型训练模块", "训练 5 种分类模型，按宏平均 F1 值选择最佳模型并保存。"),
        ("模型评估模块", "输出 Accuracy、Precision、Recall、F1 和混淆矩阵。"),
        ("Web 可视化模块", "通过 ECharts 展示动态图表，支持下拉框和滑块控制图表更新。"),
        ("预测服务模块", "用户输入身体指标和生活习惯后，前端调用 /api/predict 返回预测等级和概率。"),
    ]
    for name, desc in modules:
        add_bullet(doc, f"{name}：{desc}")
    add_heading(doc, "3.2 结构分析", 2)
    add_para(
        doc,
        "项目整体流程为：数据集获取 → 数据读取与清洗 → BMI 衍生特征构造 → 冗余特征筛选 → 数值特征标准化与类别特征 One-Hot 编码 → 多模型训练与评估 → 保存最佳模型 → Flask 后端 API 开发 → Vue3 前端图表展示 → 前端调用后端预测接口 → 系统测试与截图整理。该流程覆盖了数据分析和机器学习项目的主要环节，也符合课程设计对全栈数据分析系统的要求。",
    )
    add_heading(doc, "3.3 数据集分析", 2)
    add_para(
        doc,
        f"本项目使用 UCI Machine Learning Repository 中的 Estimation of Obesity Levels Based On Eating Habits and Physical Condition 数据集。数据文件为 ObesityDataSet_raw_and_data_sinthetic.csv，共 {df.shape[0]} 条样本，原始字段 17 列，其中 16 个输入特征，1 个目标变量 NObeyesdad。数据集中不存在缺失值，适合直接进行特征工程和分类建模。",
    )
    target_counts = df["NObeyesdad"].value_counts()
    zh = {
        "Insufficient_Weight": "体重不足",
        "Normal_Weight": "正常体重",
        "Overweight_Level_I": "超重一级",
        "Overweight_Level_II": "超重二级",
        "Obesity_Type_I": "肥胖一型",
        "Obesity_Type_II": "肥胖二型",
        "Obesity_Type_III": "肥胖三型",
    }
    add_table(
        doc,
        ["目标类别", "中文含义", "样本数"],
        [[k, zh[k], int(target_counts[k])] for k in zh],
        [5.0, 5.0, 3.0],
    )
    add_para(
        doc,
        "核心字段包括 Gender、Age、Height、Weight、family_history_with_overweight、FAVC、FCVC、NCP、CAEC、SMOKE、CH2O、SCC、FAF、TUE、CALC、MTRANS 等。其中 Age、Height、Weight、FCVC、NCP、CH2O、FAF、TUE 为数值型特征，其余为类别型生活习惯或背景变量。",
    )

    add_heading(doc, "四、系统设计", 1)
    add_heading(doc, "4.1 功能模块设计", 2)
    add_table(
        doc,
        ["模块名称", "核心功能", "实现技术"],
        [
            ["数据预处理", "缺失值检查、BMI 构造、相关性筛选、特征划分", "Pandas、NumPy"],
            ["特征工程", "数值标准化、类别 One-Hot 编码、冗余特征剔除", "ColumnTransformer、StandardScaler、OneHotEncoder"],
            ["模型训练", "训练 5 种分类模型并选择最优模型", "Scikit-learn Pipeline"],
            ["模型评估", "计算 Accuracy、Precision、Recall、F1 和混淆矩阵", "sklearn.metrics"],
            ["后端 API", "提供数据、图表、模型、预测等 JSON 接口", "Flask、Flask-CORS、joblib"],
            ["前端交互", "图表展示、控件联动、预测表单、API 测试", "Vue3、Vite、ECharts"],
        ],
        [3.0, 7.0, 5.0],
    )
    add_heading(doc, "4.2 机器学习模型设计", 2)
    model_descriptions = [
        ("逻辑回归 Logistic Regression", "通过线性决策边界和 softmax 概率进行多分类预测，训练速度快，可解释性较好，适合作为基线模型。"),
        ("K 近邻 KNN", "根据样本在特征空间中的距离寻找邻近样本并投票分类，原理直观，但对特征尺度和样本分布较敏感。"),
        ("决策树 Decision Tree", "通过树形规则递归划分特征空间，能够处理非线性关系，解释性较强，但单棵树容易过拟合。"),
        ("随机森林 Random Forest", "由多棵决策树集成投票得到结果，具有较强泛化能力和抗过拟合能力，适合本项目混合特征数据。"),
        ("支持向量机 SVM", "利用核函数在高维空间寻找分类间隔，适合中小规模复杂边界分类问题，但训练和概率输出成本较高。"),
    ]
    for idx, (name, desc) in enumerate(model_descriptions, 1):
        add_para(doc, f"{idx}、{name}：{desc}", first_line=True)
    add_heading(doc, "4.3 特征工程设计", 2)
    add_para(
        doc,
        "本项目首先对原始数据进行缺失值检查，结果显示全表缺失值为 0。随后新增 BMI 衍生特征，计算公式为 BMI = Weight / Height²，用于补充体重与身高之间的组合信息。考虑到 BMI 与 Weight 存在较强相关性，系统使用数值特征相关性矩阵进行冗余特征筛选，当相关系数大于 0.9 时删除冗余特征。当前 Weight 与 BMI 的相关系数为 0.9348，因此训练阶段删除 Weight，保留 BMI 参与建模。",
    )
    add_para(
        doc,
        "模型输入特征经过 ColumnTransformer 统一处理：对 Age、Height、FCVC、NCP、CH2O、FAF、TUE、BMI 等数值特征使用 StandardScaler 标准化；对 Gender、family_history_with_overweight、FAVC、CAEC、SMOKE、SCC、CALC、MTRANS 等类别特征使用 OneHotEncoder 编码。该处理方式避免了不同量纲对模型训练的影响，也保证类别变量能够被机器学习模型正确识别。",
    )
    add_heading(doc, "4.4 前端交互设计", 2)
    add_para(
        doc,
        "前端页面采用 Vue3 单页应用结构，侧边栏提供首页概览、数据预览、数据可视化、模型对比、等级预测和 API 测试六个功能入口。数据可视化页面设置了三个交互控件：类别维度下拉框、最小样本量滑块和数值特征下拉框。用户改变控件后，图表会基于响应式数据自动更新，实现模板要求的交互式图表展示。",
    )
    add_para(
        doc,
        "预测页面根据后端 /api/feature-schema 接口动态生成表单字段，包括年龄、身高、体重、蔬菜摄入频率、主餐次数、饮水量、运动频率、电子设备使用时间以及多个生活习惯类别选项。用户点击“开始预测”后，前端向 /api/predict 发送 POST 请求，后端加载最佳模型 best_model.joblib 返回预测等级、BMI 指数和七类概率分布，前端再以结果卡片和概率柱状图形式展示。",
    )

    add_heading(doc, "五、系统实现", 1)
    add_heading(doc, "5.1 开发工具与环境", 2)
    add_table(
        doc,
        ["类别", "具体环境"],
        [
            ["编程语言", "Python 3.12、JavaScript"],
            ["开发工具", "VS Code / Codex、PowerShell、浏览器"],
            ["后端框架", "Flask 3.0.3、Flask-CORS 4.0.1"],
            ["数据分析与建模", "Pandas 2.2.2、NumPy 1.26.4、Scikit-learn 1.5.1、joblib 1.4.2"],
            ["前端框架", "Vue3、Vite、ECharts、lucide-vue-next"],
            ["运行方式", "后端 127.0.0.1:5000，前端 127.0.0.1:5173，Vite 代理 /api 到 Flask"],
        ],
        [4.0, 11.0],
    )
    add_heading(doc, "5.2 运行结果截图", 2)
    add_image(doc, "01_data_preview.png", "图5-1 数据预处理后的数据表截图", 6.3, page_break_after=True)
    add_image(doc, "02_eda_heatmap.png", "图5-2 探索性分析相关性热力图", 6.3, page_break_after=True)
    add_image(doc, "03_api_test.png", "图5-3 后端 API 测试截图", 6.3, page_break_after=True)
    add_image(doc, "04_interactive_charts.png", "图5-4 前端交互式可视化图表截图", 6.3, page_break_after=True)
    add_image(doc, "05_predict_before.png", "图5-5 模型预测界面（输入特征前）", 6.3, page_break_after=True)
    add_image(doc, "05_predict_after.png", "图5-6 模型预测界面（预测结果后）", 6.3, page_break_after=True)
    add_heading(doc, "5.3 后端 API 实现", 2)
    add_table(
        doc,
        ["接口", "方法", "功能"],
        [
            ["/api/health", "GET", "返回服务状态。"],
            ["/api/overview", "GET", "返回样本量、字段数、缺失值、目标分布和最佳模型摘要。"],
            ["/api/data-preview", "GET", "返回预处理后的前若干行数据，用于数据表格展示。"],
            ["/api/charts", "GET", "返回 ECharts 所需图表数据和交互控件选项。"],
            ["/api/models", "GET", "返回五种模型评估指标和最佳模型混淆矩阵。"],
            ["/api/feature-schema", "GET", "返回预测表单字段、数值范围和类别选项。"],
            ["/api/predict", "POST", "接收用户输入特征，返回肥胖等级预测和概率分布。"],
        ],
        [4.0, 2.0, 9.0],
    )
    add_heading(doc, "5.4 模型准确度对比分析", 2)
    add_heading(doc, "5.4.1 评估指标", 3)
    add_para(
        doc,
        "本次任务为多分类任务，目标变量为 NObeyesdad，共 7 个类别。模型评估采用 Accuracy、Precision macro、Recall macro 和 F1 macro。其中宏平均指标对每个类别同等看待，能够更公平地反映多分类模型在不同肥胖等级上的综合表现。本项目以 F1 macro 作为选择最佳模型的主要依据。",
    )
    add_heading(doc, "5.4.2 模型结果对比表", 3)
    add_table(
        doc,
        ["模型名称", "Accuracy", "Precision macro", "Recall macro", "F1 macro"],
        [
            [m["name"], f'{m["accuracy"]:.4f}', f'{m["precision_macro"]:.4f}', f'{m["recall_macro"]:.4f}', f'{m["f1_macro"]:.4f}']
            for m in metrics["models"]
        ],
        [4.2, 2.6, 3.0, 3.0, 2.6],
    )
    add_image(doc, "06_model_compare.png", "图5-7 模型准确度与 F1 值对比图", 6.3, page_break_after=True)
    add_heading(doc, "5.4.3 结果分析", 3)
    best = metrics["best_model"]
    add_para(
        doc,
        f"从模型评估结果看，随机森林模型综合表现最优，测试集 Accuracy 为 {best['accuracy']:.4f}，Precision macro 为 {best['precision_macro']:.4f}，Recall macro 为 {best['recall_macro']:.4f}，F1 macro 为 {best['f1_macro']:.4f}。决策树和 SVM 的表现也较好，但随机森林通过多棵树集成降低了单棵树过拟合风险，能够更稳定地处理类别变量编码后的高维特征，因此最终被选为预测接口使用的最佳模型。",
    )
    add_para(
        doc,
        "混淆矩阵显示，模型在体重不足、肥胖二型和肥胖三型等类别上的识别效果较好，误判主要集中在正常体重、超重一级、超重二级等相邻等级之间。这种误判具有一定合理性，因为相邻体重等级在身体指标和生活习惯上边界较接近。整体来看，模型已能较准确地学习身体指标、饮食行为和生活方式与肥胖等级之间的关系。",
    )

    add_heading(doc, "六、收获和体会", 1)
    add_para(
        doc,
        "通过本次课程设计，我完成了一个较完整的数据分析与机器学习应用系统。项目从公开数据集入手，经过数据读取、缺失值检查、BMI 衍生特征构造、相关性冗余特征筛选、数值标准化、类别编码、多模型训练、模型评估、模型保存、后端 API 开发和前端可视化展示等环节，最终实现了可运行的肥胖风险等级预测系统。系统训练了 5 种分类模型，并以宏平均 F1 值选择随机森林作为最优模型，测试集 F1 macro 达到 0.9692，说明模型具有较好的分类效果。",
    )
    add_para(
        doc,
        "在开发过程中，我进一步熟悉了 Pandas 在数据处理中的应用，理解了不同类型特征在机器学习模型中的处理方式。数值特征需要标准化以消除量纲影响，类别特征需要 One-Hot 编码才能被模型识别；同时，BMI 这种衍生特征能够把身高和体重之间的组合关系表达得更直接。通过对 Weight 和 BMI 的相关性分析，我也认识到特征工程不仅是增加特征，也包括删除高度冗余特征，以减少多重共线性对模型训练的干扰。",
    )
    add_para(
        doc,
        "前后端联调部分让我理解了数据分析项目从模型到应用的落地过程。后端不仅要训练模型，还需要提供稳定的 JSON 接口、参数校验和模型加载逻辑；前端不仅要展示结果，还要通过交互控件提升用户理解数据的效率。本项目仍有改进空间，例如可以加入网格搜索或交叉验证进一步调参，增加模型解释性分析，或引入更多真实健康数据提高泛化能力。但从课程设计角度看，本系统已经完整覆盖数据分析、机器学习、Web 可视化和模型预测调用的核心要求。",
    )

    add_heading(doc, "七、附录：系统代码", 1)
    add_para(
        doc,
        "说明：个人信息暂未填写，代码命名后缀可在提交前将占位符 xxx 替换为本人学号后三位。完整可运行项目已保存在当前目录，以下列出后端、前端关键文件内容和核心代码。运行方式见 README.md。",
    )
    add_code_block(doc, "附录 A.1 后端训练脚本 train_models.py", "backend/train_models.py", max_lines=150)
    add_code_block(doc, "附录 A.2 后端 API 入口 app.py", "backend/app.py", max_lines=120)
    add_code_block(doc, "附录 A.3 后端数据服务 data_service.py", "backend/data_service.py", max_lines=160)
    add_code_block(doc, "附录 A.4 前端主页面 App.vue（关键片段）", "frontend/src/App.vue", max_lines=170)
    add_code_block(doc, "附录 A.5 Vite 代理配置 vite.config.js", "frontend/vite.config.js", max_lines=80)

    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
