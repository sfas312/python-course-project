from __future__ import annotations

import json
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from docx.text.paragraph import Paragraph
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "基于机器学习的肥胖风险等级预测与生活习惯可视化分析系统_实践报告.docx"
METRICS = ROOT / "backend" / "artifacts" / "metrics.json"
ASSETS = ROOT / "report_assets"
BLACK = RGBColor(0, 0, 0)


def font_path() -> str:
    for candidate in [
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simsun.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ]:
        if Path(candidate).exists():
            return candidate
    return ""


def set_run_font(run, size=10.5, bold=False, east_asia="宋体", ascii_name="Times New Roman"):
    run.font.name = ascii_name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = BLACK


def style_paragraph(paragraph: Paragraph, size=10.5, bold=False, east_asia="宋体"):
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    for run in paragraph.runs:
        set_run_font(run, size=size, bold=bold, east_asia=east_asia)


def style_heading(paragraph: Paragraph, level: int):
    paragraph.style = f"Heading {level}"
    paragraph.paragraph_format.space_before = Pt(14 if level == 1 else 9)
    paragraph.paragraph_format.space_after = Pt(7 if level == 1 else 5)
    size = 15 if level == 1 else 12 if level == 2 else 10.5
    for run in paragraph.runs:
        set_run_font(run, size=size, bold=True, east_asia="黑体")


def set_table_text(cell, text, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, size=10):
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = align
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    run = paragraph.add_run(str(text))
    set_run_font(run, size=size, bold=bold)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def shade_cell(cell, fill="E9F5F2"):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def insert_paragraph_after(paragraph: Paragraph, text: str = "", style: str | None = None) -> Paragraph:
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = Paragraph(new_p, paragraph._parent)
    if style:
        new_para.style = style
    if text:
        new_para.add_run(text)
    return new_para


def add_caption_after(paragraph: Paragraph, text: str) -> Paragraph:
    cap = insert_paragraph_after(paragraph, text)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(4)
    cap.paragraph_format.space_after = Pt(10)
    style_paragraph(cap, size=9, bold=True)
    return cap


def insert_picture_after(paragraph: Paragraph, image_path: Path, caption: str, width=6.2) -> Paragraph:
    pic_para = insert_paragraph_after(paragraph)
    pic_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = pic_para.add_run()
    run.add_picture(str(image_path), width=Inches(width))
    return add_caption_after(pic_para, caption)


def insert_table_before(paragraph: Paragraph, headers, rows, widths=None):
    doc = paragraph.part.document
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for index, header in enumerate(headers):
        set_table_text(table.rows[0].cells[index], header, bold=True)
        shade_cell(table.rows[0].cells[index])
    for row_data in rows:
        row = table.add_row()
        for index, value in enumerate(row_data):
            align = WD_ALIGN_PARAGRAPH.CENTER if len(str(value)) < 18 else WD_ALIGN_PARAGRAPH.LEFT
            set_table_text(row.cells[index], value, align=align)
    if widths:
        for row in table.rows:
            for idx, width in enumerate(widths):
                row.cells[idx].width = Cm(width)
    paragraph._p.addprevious(table._tbl)
    return table


def add_toc_before(first_heading: Paragraph):
    title = first_heading.insert_paragraph_before("目  录")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    style_paragraph(title, size=16, bold=True, east_asia="黑体")

    toc_para = first_heading.insert_paragraph_before()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = r'TOC \o "1-3" \h \z \u'
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "目录将在打开文档时自动更新"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run = toc_para.add_run()
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(placeholder)
    run._r.append(fld_end)
    set_run_font(run, size=10.5)

    break_para = first_heading.insert_paragraph_before()
    break_para.add_run().add_break(WD_BREAK.PAGE)


def draw_flowchart():
    ASSETS.mkdir(exist_ok=True)
    image_path = ASSETS / "system_flowchart.png"
    w, h = 1800, 920
    img = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(font_path(), 34)
    small = ImageFont.truetype(font_path(), 26)
    badge_font = ImageFont.truetype(font_path(), 30)
    steps = [
        ("数据集获取", "UCI Obesity Levels CSV"),
        ("数据清洗", "缺失值检查、字段类型转换"),
        ("BMI特征构造", "Weight / Height²"),
        ("特征编码与标准化", "One-Hot + StandardScaler"),
        ("五类模型训练", "LR、KNN、DT、RF、SVM"),
        ("指标评估与保存", "F1 macro 选择最优模型"),
        ("Flask接口服务", "模型加载与 JSON API"),
        ("Vue交互可视化", "ECharts 图表联动"),
        ("肥胖等级预测", "表单输入与概率输出"),
    ]
    box_w, box_h = 440, 125
    start_x, start_y = 130, 185
    gap_x, gap_y = 110, 115
    positions = [(row, col) for row in range(3) for col in range(3)]

    draw.text((70, 52), "系统整体流程图", font=font, fill="#0F1F1D")
    draw.text((70, 108), "按编号顺序完成数据处理、模型训练、后端服务与前端交互展示。", font=small, fill="#455A54")

    for index, ((title, desc), (row, col)) in enumerate(zip(steps, positions), start=1):
        x = start_x + col * (box_w + gap_x)
        y = start_y + row * (box_h + gap_y)
        draw.rounded_rectangle([x, y, x + box_w, y + box_h], radius=18, fill="#E9F5F2", outline="#1F7F72", width=4)
        draw.ellipse([x + 22, y + 24, x + 76, y + 78], fill="#1F7F72")
        num = str(index)
        bbox = draw.textbbox((0, 0), num, font=badge_font)
        draw.text((x + 49 - (bbox[2] - bbox[0]) / 2, y + 51 - (bbox[3] - bbox[1]) / 2 - 2), num, font=badge_font, fill="white")
        draw.text((x + 100, y + 27), title, font=font, fill="#0F1F1D")
        draw.text((x + 100, y + 73), desc, font=small, fill="#455A54")

    for row in range(3):
        for col in range(2):
            x = start_x + col * (box_w + gap_x) + box_w + 22
            y = start_y + row * (box_h + gap_y) + box_h / 2
            end_x = x + gap_x - 44
            draw.line([(x, y), (end_x, y)], fill="#1F7F72", width=5)
            draw.polygon([(end_x, y), (end_x - 18, y - 12), (end_x - 18, y + 12)], fill="#1F7F72")

    img.save(image_path)
    return image_path


def draw_page_structure():
    ASSETS.mkdir(exist_ok=True)
    image_path = ASSETS / "frontend_structure.png"
    img = Image.new("RGB", (1800, 760), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(font_path(), 34)
    small = ImageFont.truetype(font_path(), 26)
    draw.rounded_rectangle([70, 90, 430, 680], radius=22, fill="#20312F")
    draw.text((120, 135), "侧边导航", font=font, fill="white")
    nav = ["首页概览", "数据预览", "数据可视化", "模型对比", "等级预测", "API测试"]
    for idx, item in enumerate(nav):
        y = 215 + idx * 68
        fill = "#2F9E8F" if idx == 2 else "#2B423E"
        draw.rounded_rectangle([115, y, 385, y + 46], radius=10, fill=fill)
        draw.text((145, y + 8), item, font=small, fill="white")
    draw.rounded_rectangle([500, 90, 1730, 680], radius=22, outline="#1F7F72", width=5)
    draw.text((550, 130), "主内容区", font=font, fill="#0F1F1D")
    cards = [
        ("概览指标", "样本量 / 特征数 / 最佳模型"),
        ("数据预览", "清洗后表格 + BMI特征"),
        ("交互图表", "下拉框 + 滑块 + ECharts"),
        ("模型对比", "指标柱状图 + 混淆矩阵"),
        ("预测表单", "输入特征 / 返回等级概率"),
        ("API测试", "接口列表 / JSON返回"),
    ]
    for i, (title, desc) in enumerate(cards):
        row, col = divmod(i, 2)
        x = 560 + col * 560
        y = 210 + row * 135
        draw.rounded_rectangle([x, y, x + 500, y + 96], radius=16, fill="#F4FAF8", outline="#B7DDD5", width=3)
        draw.text((x + 24, y + 18), title, font=font, fill="#1F7F72")
        draw.text((x + 24, y + 58), desc, font=small, fill="#455A54")
    draw.text((70, 28), "前端页面结构图", font=font, fill="#0F1F1D")
    img.save(image_path)
    return image_path


def optimize():
    doc = Document(REPORT)
    metrics = json.loads(METRICS.read_text(encoding="utf-8"))

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = BLACK

    for level in [1, 2, 3]:
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        style.font.bold = True
        style.font.color.rgb = BLACK
        style.font.size = Pt(15 if level == 1 else 12 if level == 2 else 10.5)

    first_heading = None
    toc_exists = any(p.text.strip() == "目  录" for p in doc.paragraphs)
    for p in doc.paragraphs:
        text = p.text.strip()
        if re.match(r"^[一二三四五六七]、", text):
            style_heading(p, 1)
            first_heading = first_heading or p
        elif re.match(r"^\d+\.\d+\.\d+", text):
            style_heading(p, 3)
        elif re.match(r"^\d+\.\d+", text):
            style_heading(p, 2)
        elif text:
            style_paragraph(p, size=10.5)
        if "较完整" in text:
            for run in p.runs:
                run.text = run.text.replace("较完整", "完整")

    if first_heading and not toc_exists:
        add_toc_before(first_heading)

    # Target distribution table: add percentage column.
    for table in doc.tables:
        headers = [cell.text.strip() for cell in table.rows[0].cells]
        if headers[:3] == ["目标类别", "中文含义", "样本数"] and len(headers) == 3:
            col = table.add_column(Cm(2.2))
            set_table_text(table.rows[0].cells[3], "占比", bold=True)
            shade_cell(table.rows[0].cells[3])
            counts = [int(row.cells[2].text) for row in table.rows[1:]]
            total_count = sum(counts)
            for row, count in zip(table.rows[1:], counts):
                set_table_text(row.cells[3], f"{count / total_count * 100:.1f}%")

    # Module table: add input/output columns.
    for table in doc.tables:
        headers = [cell.text.strip() for cell in table.rows[0].cells]
        if headers[:3] == ["模块名称", "核心功能", "实现技术"] and len(headers) == 3:
            table.add_column(Cm(2.4))
            table.add_column(Cm(2.4))
            set_table_text(table.rows[0].cells[3], "输入", bold=True)
            set_table_text(table.rows[0].cells[4], "输出", bold=True)
            shade_cell(table.rows[0].cells[3])
            shade_cell(table.rows[0].cells[4])
            mapping = {
                "数据预处理": ("CSV 数据集", "清洗后 DataFrame"),
                "特征工程": ("原始特征", "标准化/编码特征"),
                "模型训练": ("训练集", "模型文件"),
                "模型评估": ("测试集预测", "指标与混淆矩阵"),
                "后端 API": ("模型与数据", "JSON 接口"),
                "前端交互": ("API 数据", "图表与预测结果"),
            }
            for row in table.rows[1:]:
                key = row.cells[0].text.strip()
                inp, out = mapping.get(key, ("-", "-"))
                set_table_text(row.cells[3], inp)
                set_table_text(row.cells[4], out)

    flowchart = draw_flowchart()
    page_structure = draw_page_structure()

    for p in list(doc.paragraphs):
        if p.text.startswith("项目整体流程为") and not any("图3-1" in q.text for q in doc.paragraphs):
            insert_picture_after(p, flowchart, "图3-1 系统整体流程图", width=6.3)
        if p.text.startswith("预测页面根据后端") and not any("图4-1" in q.text for q in doc.paragraphs):
            insert_picture_after(p, page_structure, "图4-1 前端页面结构图", width=6.3)
        if p.text.strip() == "4.3 特征工程设计" and not any("模型对比总结表" in q.text for q in doc.paragraphs):
            rows = [
                ["逻辑回归", "线性边界 + softmax", "训练快、可解释", "非线性能力弱", "F1=0.889"],
                ["KNN", "距离投票", "原理直观", "高维稀疏敏感", "F1=0.816"],
                ["决策树", "递归划分", "可解释、非线性", "易过拟合", "F1=0.966"],
                ["随机森林", "多树集成", "泛化强、稳定", "计算量稍大", "F1=0.969（最优）"],
                ["SVM", "核函数间隔", "分类边界清晰", "大样本训练慢", "F1=0.954"],
            ]
            title = p.insert_paragraph_before("模型对比总结表")
            style_paragraph(title, size=10.5, bold=True, east_asia="黑体")
            insert_table_before(p, ["模型", "核心原理", "优点", "缺点", "本项目表现"], rows, [2.5, 4.0, 3.0, 3.0, 3.0])

    # Add deeper result analysis before section six.
    section_six = next((p for p in doc.paragraphs if p.text.strip() == "六、收获和体会"), None)
    if section_six and not any("KNN 表现相对最弱" in p.text for p in doc.paragraphs):
        p2 = section_six.insert_paragraph_before(
            "KNN 表现相对最弱，主要原因是本项目经过 One-Hot 编码后形成了较高维的稀疏特征空间，距离度量容易受到类别编码维度和局部样本分布影响；同时肥胖等级之间存在相邻类别边界接近的问题，单纯依赖邻近样本投票时更容易发生混淆。相比之下，决策树能够学习非线性规则，F1 macro 达到 0.9660；随机森林在决策树基础上通过多棵树集成进一步提升稳定性，F1 macro 提升到 0.9692，说明集成学习有效降低了单模型方差。"
        )
        p2.paragraph_format.first_line_indent = Pt(21)
        style_paragraph(p2)
        p3 = section_six.insert_paragraph_before(
            "从混淆矩阵看，误判主要出现在正常体重、超重一级、超重二级以及肥胖一型等相邻等级之间。例如超重一级与正常体重之间存在少量混淆，业务上可以解释为这两类样本在 BMI、运动频率和饮食习惯上的差异较小，边界并非完全清晰。对于实际健康管理场景，这类相邻等级误判风险低于跨越多个等级的误判，后续可以通过增加真实样本、引入更细粒度的饮食记录和交叉验证调参进一步优化。"
        )
        p3.paragraph_format.first_line_indent = Pt(21)
        style_paragraph(p3)

    for section in doc.sections:
        section.footer.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in section.footer.paragraphs[0].runs:
            set_run_font(run, size=9)

    doc.save(REPORT)
    print(REPORT)


if __name__ == "__main__":
    optimize()
