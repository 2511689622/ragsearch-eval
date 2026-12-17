"""黑盒跑分：对部署好的 /api/rag 服务逐题打分，输出分层指标报告。

用法：python run_score.py [--base-url http://127.0.0.1:8000]
                        [--input questions.jsonl | test_cases.xlsx]
                        [--limit N] [--timeout 180]
判分规则（与拒答设计对齐）：
  expect=refuse  通过 = 全程无 meta 事件且 done.sources == 0（任一闸门拦截均算拒答）
  expect=answer  通过 = 有 meta 事件且正常产出回答（误拒即失败）
结果写入 results/score_<时间戳>.json，记录 服务版本 × 题集版本（sha256）。
"""
import argparse
import hashlib
import json
import time
from datetime import datetime
from pathlib import Path

import httpx

from xlsx_to_jsonl import load_cases

HERE = Path(__file__).resolve().parent


def load_input(path: Path) -> list[dict]:
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return load_cases(path)


def score_case(client: httpx.Client, base_url: str, case: dict, timeout: float) -> dict:
    started = time.perf_counter()
    rec = {"id": case["id"], "question": case["question"], "expect": case["expect"],
           "note": case.get("note", ""), "status": "error", "pass": False}
    events: list[tuple[str, object]] = []
    event = None
    try:
        with client.stream(
            "POST", f"{base_url}/api/rag",
            json={"question": case["question"], "history": []}, timeout=timeout,
        ) as resp:
            if resp.status_code != 200:
                rec["error"] = f"http_{resp.status_code}"
                rec["latency_ms"] = int((time.perf_counter() - started) * 1000)
                return rec
            for line in resp.iter_lines():
                if line.startswith("event: "):
                    event = line[7:].strip()
                elif line.startswith("data: ") and event:
                    try:
                        events.append((event, json.loads(line[6:])))
                    except json.JSONDecodeError:
                        events.append((event, line[6:]))
                    event = None
    except Exception as exc:
        rec["error"] = type(exc).__name__ + ": " + str(exc)[:120]
        rec["latency_ms"] = int((time.perf_counter() - started) * 1000)
        return rec

    rec["latency_ms"] = int((time.perf_counter() - started) * 1000)
    kinds = [e for e, _ in events]
    done = next((d for k, d in events if k == "done"), None) or {}
    has_meta = "meta" in kinds
    sources = done.get("sources", 0)
    refused = (not has_meta) and sources == 0
    rec["has_meta"] = has_meta
    rec["sources"] = sources
    rec["status"] = "refused" if refused else "answered"
    if case["expect"] == "refuse":
        rec["pass"] = refused
    else:
        rec["pass"] = (not refused) and any(k in ("answer", "thinking") for k in kinds)
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8000")
    ap.add_argument("--input", default="")
    ap.add_argument("--limit", type=int, default=0, help="只跑前 N 题（冒烟用）")
    ap.add_argument("--timeout", type=float, default=180.0)
    args = ap.parse_args()

    path = Path(args.input) if args.input else (
        HERE / "questions.jsonl" if (HERE / "questions.jsonl").exists() else HERE / "test_cases.xlsx"
    )
    cases = load_input(path)
    if args.limit:
        cases = cases[: args.limit]

    with httpx.Client() as client:
        try:
            health = client.get(f"{args.base_url}/health", timeout=10).json()
        except Exception:
            health = {"error": "/health 不可达，确认服务已启动"}

    rows, t0 = [], time.perf_counter()
    for i, case in enumerate(cases, 1):
        with httpx.Client() as client:
            rec = score_case(client, args.base_url, case, args.timeout)
        rows.append(rec)
        print(f"[{i}/{len(cases)}] {'PASS' if rec['pass'] else 'FAIL'} "
              f"expect={case['expect']} got={rec['status']} {rec['latency_ms']}ms  {case['question'][:30]}")

    answered = [r for r in rows if r["status"] == "answered"]
    refused = [r for r in rows if r["status"] == "refused"]
    errored = [r for r in rows if r["status"] == "error"]
    def bucket(expect):
        sub = [r for r in rows if r["expect"] == expect and r["status"] != "error"]
        if not sub:
            return {"total": 0}
        p = sum(1 for r in sub if r["pass"])
        return {"total": len(sub), "pass": p, "rate": round(p / len(sub), 3)}
    lat = sorted(r["latency_ms"] for r in rows)
    summary = {
        "total": len(rows),
        "pass": sum(1 for r in rows if r["pass"]),
        "answer_bucket": bucket("answer"),
        "refuse_bucket": bucket("refuse"),
        "errors": len(errored),
        "latency_ms": {
            "median": lat[len(lat) // 2] if lat else None,
            "max": max(lat) if lat else None,
        },
        "wall_ms": int((time.perf_counter() - t0) * 1000),
    }
    report = {
        "service": health,
        "dataset": {
            "file": path.name,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()[:12],
            "cases": len(cases),
        },
        "scored_at": datetime.now().isoformat(timespec="seconds"),
        "base_url": args.base_url,
        "summary": summary,
        "cases": rows,
    }
    out_dir = HERE / "results"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f"score_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n== 汇总 ==")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("报告已写入:", out)


if __name__ == "__main__":
    main()
