"""把第一版测试 CSV（rag_test_results_175.csv 格式）导入为 test_cases.xlsx。

列映射：question -> 题目；type=拒绝型 -> expect=refuse（其余 answer）；
category|type|difficulty -> 备注；answer -> 参考答案（供后续 groundedness 评测，
跑分脚本忽略此列）。编码默认 GBK（--encoding 可改）。
"""
import argparse
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

HERE = Path(__file__).resolve().parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--encoding", default="gbk")
    args = ap.parse_args()

    with open(args.csv, encoding=args.encoding, newline="") as f:
        rows = list(csv.DictReader(f))

    wb = Workbook()
    ws = wb.active
    ws.title = "题目"
    header = ["编号", "题目", "期望", "备注", "参考答案"]
    widths = [10, 70, 10, 34, 60]
    fill = PatternFill("solid", fgColor="D9E2F3")
    for col, (text, width) in enumerate(zip(header, widths), start=1):
        c = ws.cell(row=1, column=col, value=text)
        c.font = Font(bold=True)
        c.fill = fill
        c.alignment = Alignment(horizontal="center")
        ws.column_dimensions[c.column_letter].width = width

    n_refuse = 0
    for i, r in enumerate(rows, start=2):
        expect = "refuse" if r["type"].strip() == "拒绝型" else "answer"
        n_refuse += expect == "refuse"
        note = f"{r['category']}|{r['type']}|{r['difficulty']}"
        for col, v in enumerate([r["id"], r["question"], expect, note, r["answer"]], start=1):
            cell = ws.cell(row=i, column=col, value=v)
            if col in (2, 5):
                cell.alignment = Alignment(wrap_text=True, vertical="top")

    ws.freeze_panes = "A2"

    ws2 = wb.create_sheet("说明")
    notes = [
        "本文件由 import_csv.py 从第一版测试 CSV 导入（175 题）",
        "",
        "列说明：",
        "编号：原始 CSV 的 Q001..Q175，跑分报告按此对账",
        "题目：用户问题原文",
        "期望：answer（该答）/ refuse（该拒，原 CSV 的 拒绝型）",
        "备注：category|type|difficulty 三元组，便于分桶统计",
        "参考答案：原 CSV 的期望答案，跑分脚本忽略；后续做答案质量（groundedness）评测时启用",
        "",
        "改完本题集请跑：python xlsx_to_jsonl.py（生成 questions.jsonl）",
        "再跑：python run_score.py --base-url http://<服务地址>",
    ]
    for i, text in enumerate(notes, start=1):
        c = ws2.cell(row=i, column=1, value=text)
        if i == 1:
            c.font = Font(bold=True, size=14)
    ws2.column_dimensions["A"].width = 100

    out = HERE / "test_cases.xlsx"
    wb.save(out)
    print(f"导入 {len(rows)} 题（answer={len(rows) - n_refuse}, refuse={n_refuse}）-> {out}")


if __name__ == "__main__":
    main()
