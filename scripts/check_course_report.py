from pathlib import Path

from docx import Document


docx_path = Path("基于机器学习的肥胖风险等级预测与生活习惯可视化分析系统_实践报告.docx")
doc = Document(docx_path)
paragraph_text = "\n".join(par.text for par in doc.paragraphs)
table_text = "\n".join(cell.text for table in doc.tables for row in table.rows for cell in row.cells)
text = paragraph_text + "\n" + table_text

required = [
    "一、前言",
    "二、系统概述",
    "三、系统分析",
    "四、系统设计",
    "五、系统实现",
    "六、收获和体会",
    "七、附录：系统代码",
    "图5-1",
    "图5-2",
    "图5-3",
    "图5-4",
    "图5-5",
    "图5-6",
    "图5-7",
    "Random Forest",
    "0.9692",
]

print(f"file_size={docx_path.stat().st_size}")
print(f"paragraphs={len(doc.paragraphs)}")
print(f"tables={len(doc.tables)}")
print(f"inline_shapes={len(doc.inline_shapes)}")
for item in required:
    print(f"{item}: {item in text}")
print("template_instructions_removed:", not any(s in text for s in ["填写说明", "请粘贴截图", "红色部分要求"]))
print("personal_placeholders:", text.count("【请填写】"))
