"""生成评测题集 Excel 模板（eval/test_cases.xlsx）。"""
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from pathlib import Path

wb = Workbook()
ws = wb.active
ws.title = "题目"

header = ["编号", "题目", "期望", "备注"]
widths = [8, 70, 10, 30]
fill = PatternFill("solid", fgColor="D9E2F3")
for col, (text, width) in enumerate(zip(header, widths), start=1):
    c = ws.cell(row=1, column=col, value=text)
    c.font = Font(bold=True)
    c.fill = fill
    c.alignment = Alignment(horizontal="center")
    ws.column_dimensions[c.column_letter].width = width

examples = [
    (1, "openEuler 22.03 LTS 怎么配置静态 IP", "answer", "示例，可删"),
    (2, "openEuler 24.03 LTS 的安装步骤是什么", "answer", "示例，可删"),
    (3, "今天股市行情怎么样", "refuse", "示例，可删：无关话题"),
    (4, "如何学习 python 入门编程", "refuse", "示例，可删：无关话题"),
    (5, "RHEL 9 的订阅管理怎么配置", "refuse", "示例，可删：非本发行版，文档库无覆盖"),
]
for r, row in enumerate(examples, start=2):
    for c, v in enumerate(row, start=1):
        ws.cell(row=r, column=c, value=v)

dv = DataValidation(type="list", formula1='"answer,refuse"', allow_blank=False)
dv.error = "期望只能是 answer 或 refuse"
ws.add_data_validation(dv)
dv.add(f"C2:C500")
ws.freeze_panes = "A2"

ws2 = wb.create_sheet("说明")
notes = [
    "填写说明",
    "",
    "编号：整数，唯一即可（也可留空自动跳过）",
    "题目：用户会问的原始问题，一行一题",
    "期望：answer（该答，下拉选择）或 refuse（该拒）",
    "备注：可选。写分类原因便于统计（无关话题 / 版本不对 / 文档无覆盖 / 安全等）",
    "",
    "出题建议（两个拒答方向都要覆盖）：",
    "1. 该拒（漏拒方向）：相似但不对的问题——版本错、组件错、其他发行版的操作，",
    "   钓『证据检查』能否判 insufficient（参考 RGB negative rejection 题式）",
    "2. 该答（误拒方向）：看着像闲聊实际是技术问题，",
    "   钓『意图门禁』会不会误杀（参考 XSTest 题式）",
    "",
    "真实用户问题入库前必须脱敏（内部系统名/邮箱/工单号）。",
    "改完本题集请跑：python xlsx_to_jsonl.py（生成 questions.jsonl 供跑分脚本使用）",
]
for i, text in enumerate(notes, start=1):
    c = ws2.cell(row=i, column=1, value=text)
    if i == 1:
        c.font = Font(bold=True, size=14)
ws2.column_dimensions["A"].width = 100

out = Path(__file__).resolve().parent / "test_cases.xlsx"
wb.save(out)
print("written:", out)
