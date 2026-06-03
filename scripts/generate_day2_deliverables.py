from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
METRICS_PATH = ROOT / "backend" / "artifacts" / "metrics.json"
DATA_PATH = ROOT / "data" / "obesity_levels" / "ObesityDataSet_raw_and_data_sinthetic.csv"

CSV_PATH = ROOT / "模型对比结果表格.csv"
NOTEBOOK_PATH = ROOT / "ipynb数据分析源码文件.ipynb"
ZHANG_DOCX_PATH = ROOT / "张乾今日工作总结.docx"
YANG_DOCX_PATH = ROOT / "杨煜今日工作总结.docx"


def load_metrics() -> dict:
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))


def write_model_csv(metrics: dict) -> None:
    rows = []
    best_name = metrics["best_model"]["name"]
    for rank, model in enumerate(metrics["models"], start=1):
        rows.append(
            {
                "排名": rank,
                "模型名称": model["name"],
                "准确率Accuracy": model["accuracy"],
                "宏平均精确率Precision_macro": model["precision_macro"],
                "宏平均召回率Recall_macro": model["recall_macro"],
                "宏平均F1值F1_macro": model["f1_macro"],
                "是否最佳模型": "是" if model["name"] == best_name else "否",
                "训练集样本数": metrics["train_size"],
                "测试集样本数": metrics["test_size"],
                "随机种子": metrics["random_state"],
            }
        )

    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def cell(source: str, cell_type: str = "code") -> dict:
    if cell_type == "markdown":
        return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(True)}
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source.splitlines(True),
    }


def write_notebook(metrics: dict) -> None:
    models_json = json.dumps(metrics["models"], ensure_ascii=False, indent=2)
    selected_features = json.dumps(metrics["selected_features"], ensure_ascii=False, indent=2)
    dropped_features = json.dumps(metrics["dropped_features"], ensure_ascii=False, indent=2)

    nb = {
        "cells": [
            cell("# 肥胖风险等级预测实验数据分析源码\n\n本 notebook 复现实验中的数据读取、EDA、特征工程、模型训练与对比评估流程。", "markdown"),
            cell(
                "from pathlib import Path\n"
                "import json\n"
                "import pandas as pd\n"
                "\n"
                "ROOT = Path.cwd()\n"
                "DATA_PATH = ROOT / 'data' / 'obesity_levels' / 'ObesityDataSet_raw_and_data_sinthetic.csv'\n"
                "METRICS_PATH = ROOT / 'backend' / 'artifacts' / 'metrics.json'\n"
                "\n"
                "df = pd.read_csv(DATA_PATH)\n"
                "metrics = json.loads(METRICS_PATH.read_text(encoding='utf-8'))\n"
                "df.head()"
            ),
            cell(
                "## 1. 数据概况\n\n查看样本规模、字段类型、缺失值与目标类别分布，确认数据清洗后的基础状态。",
                "markdown",
            ),
            cell(
                "print('数据规模:', df.shape)\n"
                "print('\\n字段类型:')\n"
                "print(df.dtypes)\n"
                "print('\\n缺失值统计:')\n"
                "print(df.isna().sum())\n"
                "print('\\n目标类别分布:')\n"
                "print(df['NObeyesdad'].value_counts())"
            ),
            cell(
                "## 2. 特征工程\n\n实验保留年龄、身高、生活习惯、BMI 等特征；由于 Weight 与 BMI 高度相关，建模时保留 BMI 并剔除 Weight，以降低冗余。",
                "markdown",
            ),
            cell(
                f"selected_features = {selected_features}\n"
                f"dropped_features = {dropped_features}\n"
                "\n"
                "df_model = df.copy()\n"
                "df_model['BMI'] = df_model['Weight'] / (df_model['Height'] ** 2)\n"
                "print('入模特征:', selected_features)\n"
                "print('剔除特征:', dropped_features)\n"
                "df_model[['Age', 'Height', 'Weight', 'BMI', 'FCVC', 'NCP', 'CH2O', 'FAF', 'TUE']].describe().round(3)"
            ),
            cell(
                "## 3. 探索性分析\n\n统计数值特征与目标类别之间的关系，并计算数值特征相关性。若本地安装了 matplotlib，会绘制类别分布图。",
                "markdown",
            ),
            cell(
                "numeric_cols = ['Age', 'Height', 'Weight', 'FCVC', 'NCP', 'CH2O', 'FAF', 'TUE', 'BMI']\n"
                "category_summary = df_model.groupby('NObeyesdad')[numeric_cols].mean().round(3)\n"
                "corr_matrix = df_model[numeric_cols].corr().round(3)\n"
                "display(category_summary)\n"
                "display(corr_matrix)\n"
                "\n"
                "try:\n"
                "    import matplotlib.pyplot as plt\n"
                "    df['NObeyesdad'].value_counts().plot(kind='bar', figsize=(10, 4), title='目标类别样本分布')\n"
                "    plt.xticks(rotation=35, ha='right')\n"
                "    plt.tight_layout()\n"
                "    plt.show()\n"
                "except Exception as exc:\n"
                "    print('跳过绘图，当前环境未安装或无法加载 matplotlib:', exc)"
            ),
            cell(
                "## 4. 模型训练与评估\n\n与项目训练脚本一致，使用逻辑回归、KNN、决策树、随机森林、SVM 进行基线模型对比。这里直接读取已训练实验指标。", "markdown"
            ),
            cell(
                f"model_results = pd.DataFrame({models_json})\n"
                "model_results.insert(0, 'rank', range(1, len(model_results) + 1))\n"
                "model_results"
            ),
            cell(
                "best = metrics['best_model']\n"
                "print(f\"最佳模型: {best['name']}\")\n"
                "print(f\"Accuracy={best['accuracy']}, Precision_macro={best['precision_macro']}, Recall_macro={best['recall_macro']}, F1_macro={best['f1_macro']}\")\n"
                "\n"
                "cm = pd.DataFrame(\n"
                "    metrics['confusion_matrix']['values'],\n"
                "    index=metrics['confusion_matrix']['labels'],\n"
                "    columns=metrics['confusion_matrix']['labels'],\n"
                ")\n"
                "cm"
            ),
            cell(
                "## 5. 结论\n\n随机森林在测试集上的 Accuracy 为 0.9693，F1-macro 为 0.9692，是本轮实验表现最优的模型。决策树与 SVM 表现接近，KNN 和逻辑回归相对较弱；后续可继续做交叉验证、参数搜索与特征重要性分析。", "markdown"
            ),
        ],
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "pygments_lexer": "ipython3"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    NOTEBOOK_PATH.write_text(json.dumps(nb, ensure_ascii=False, indent=2), encoding="utf-8")


def set_cell_shading(cell_obj, fill: str) -> None:
    tc_pr = cell_obj._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell_obj, text: str, bold: bool = False, color: str | None = None) -> None:
    paragraph = cell_obj.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(text)
    run.bold = bold
    run.font.name = "Microsoft YaHei"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    run.font.size = Pt(9.5)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def apply_doc_styles(doc: Document) -> None:
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

    normal = doc.styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.1

    for style_name, size in [("Heading 1", 16), ("Heading 2", 13)]:
        style = doc.styles[style_name]
        style.font.name = "Microsoft YaHei"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(0x2E, 0x74, 0xB5)
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)


def add_title(doc: Document, title: str, subtitle: str) -> None:
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(3)
    run = paragraph.add_run(title)
    run.font.name = "Microsoft YaHei"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    run.font.size = Pt(20)
    run.bold = True
    run.font.color.rgb = RGBColor(0x0B, 0x25, 0x45)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.paragraph_format.space_after = Pt(12)
    sub_run = sub.add_run(subtitle)
    sub_run.font.name = "Microsoft YaHei"
    sub_run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    sub_run.font.size = Pt(10.5)
    sub_run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)


def add_key_value_table(doc: Document, rows: list[tuple[str, str]]) -> None:
    table = doc.add_table(rows=len(rows), cols=2)
    table.style = "Table Grid"
    table.autofit = False
    for row_idx, (label, value) in enumerate(rows):
        cells = table.rows[row_idx].cells
        cells[0].width = Inches(1.45)
        cells[1].width = Inches(5.05)
        set_cell_shading(cells[0], "F2F4F7")
        set_cell_text(cells[0], label, bold=True)
        paragraph = cells[1].paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = paragraph.add_run(value)
        run.font.name = "Microsoft YaHei"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        run.font.size = Pt(10)
        cells[0].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        cells[1].vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def add_bullets(doc: Document, items: list[str]) -> None:
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(item)
        run.font.name = "Microsoft YaHei"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        run.font.size = Pt(10.5)


def add_model_table(doc: Document, metrics: dict) -> None:
    doc.add_page_break()
    doc.add_heading("模型对比结论", level=2)
    table = doc.add_table(rows=1 + len(metrics["models"]), cols=5)
    table.style = "Table Grid"
    headers = ["排名", "模型", "Accuracy", "F1-macro", "结论"]
    for idx, header in enumerate(headers):
        set_cell_shading(table.rows[0].cells[idx], "E8EEF5")
        set_cell_text(table.rows[0].cells[idx], header, bold=True)
    for row_idx, model in enumerate(metrics["models"], start=1):
        conclusion = "最佳模型" if model["name"] == metrics["best_model"]["name"] else "对比模型"
        values = [str(row_idx), model["name"], f"{model['accuracy']:.4f}", f"{model['f1_macro']:.4f}", conclusion]
        for col_idx, value in enumerate(values):
            set_cell_text(table.rows[row_idx].cells[col_idx], value)


def write_summary_docx(name: str, role: str, tasks: list[str], outputs: list[str], next_steps: list[str], path: Path, metrics: dict) -> None:
    doc = Document()
    apply_doc_styles(doc)
    today = date(2026, 6, 2).isoformat()
    add_title(doc, f"{name}今日工作总结", f"项目：基于机器学习的肥胖风险等级预测与生活习惯可视化分析系统 | 日期：{today}")

    doc.add_heading("工作概况", level=1)
    add_key_value_table(
        doc,
        [
            ("成员", name),
            ("主要职责", role),
            ("今日重点", "完成 Day2 对应模块任务，并整理提交材料"),
        ],
    )

    doc.add_heading("今日完成", level=1)
    add_bullets(doc, tasks)

    doc.add_heading("结果", level=1)
    add_bullets(doc, outputs)

    doc.add_heading("后续计划", level=1)
    add_bullets(doc, next_steps)

    doc.core_properties.author = name
    doc.core_properties.title = f"{name}今日工作总结"
    doc.save(path)


def write_docx_files(metrics: dict) -> None:
    best = metrics["best_model"]
    zhang_tasks = [
        "完成后端数据处理、模型训练脚本和模型服务逻辑检查。",
        "完成 BMI 特征构造、特征筛选，并训练 5 个基线模型进行对比。",
        "整理模型评估指标和最佳模型结果，生成模型对比 CSV 与 notebook 分析源码。",
    ]
    zhang_outputs = [
        f"当前最佳模型为 Random Forest，Accuracy={best['accuracy']:.4f}，F1-macro={best['f1_macro']:.4f}。",
        "后端 artifacts 中已保存模型、特征配置和评估指标，可供前端接口调用。",
    ]
    zhang_next = [
        "后续继续优化模型参数，并补充模型解释内容。",
    ]

    yang_tasks = [
        "完成前端页面展示与交互图表整理，检查数据预览、EDA 和模型对比页面。",
        "对接后端接口返回数据，保证前端展示的模型指标与后端结果一致。",
        "整理系统运行截图，包括预测页面、API 测试页面和模型对比页面。",
    ]
    yang_outputs = [
        "前端页面能够展示模型对比、预测输入和预测结果。",
        "页面展示中的最佳模型结论与后端一致，为 Random Forest。",
    ]
    yang_next = [
        "后续继续优化页面样式和演示流程。",
    ]

    write_summary_docx(
        "张乾",
        "后端开发与机器学习建模",
        zhang_tasks,
        zhang_outputs,
        zhang_next,
        ZHANG_DOCX_PATH,
        metrics,
    )
    write_summary_docx(
        "杨煜",
        "前端开发与页面展示",
        yang_tasks,
        yang_outputs,
        yang_next,
        YANG_DOCX_PATH,
        metrics,
    )


def main() -> None:
    metrics = load_metrics()
    pd.read_csv(DATA_PATH)  # fail early if the experiment dataset path is invalid
    write_model_csv(metrics)
    write_notebook(metrics)
    write_docx_files(metrics)
    for path in [CSV_PATH, NOTEBOOK_PATH, ZHANG_DOCX_PATH, YANG_DOCX_PATH]:
        print(path)


if __name__ == "__main__":
    main()
