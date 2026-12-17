"""把 test_cases.xlsx 转换为 questions.jsonl（跑分脚本的输入格式）。

用法：python xlsx_to_jsonl.py [--xlsx test_cases.xlsx]
校验：期望列只能是 answer/refuse；题目列非空。转换后打印桶计数。
"""
import argparse
import json
from pathlib import Path

from openpyxl import load_workbook


def load_cases(xlsx: Path) -> list[dict]:
    wb = load_workbook(xlsx, read_only=True)
    ws = wb["题目"]
    cases: list[dict] = []
    errors: list[str] = []
    for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        num, question, expect, note = (row + (None,) * 4)[:4]
        if question is None or not str(question).strip():
            if expect or note:
                errors.append(f"第{i}行：题目为空")
            continue
        expect = (str(expect).strip().lower() if expect else "")
        if expect not in ("answer", "refuse"):
            errors.append(f"第{i}行：期望列必须是 answer/refuse，当前为 {expect!r}")
            continue
        cases.append({
            "id": str(num).strip() if num not in (None, "") else len(cases) + 1,
            "question": str(question).strip(),
            "expect": expect,
            "note": str(note).strip() if note else "",
        })
    if errors:
        raise SystemExit("Excel 有问题，先修正：\n" + "\n".join(errors))
    return cases


def main() -> None:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", default=str(here / "test_cases.xlsx"))
    args = ap.parse_args()
    cases = load_cases(Path(args.xlsx))
    out = here / "questions.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for c in cases:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    answer = sum(1 for c in cases if c["expect"] == "answer")
    refuse = len(cases) - answer
    print(f"{len(cases)} 题 -> {out.name}（answer={answer}, refuse={refuse}）")


if __name__ == "__main__":
    main()
