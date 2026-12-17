# 对抗攻击语料（SafeRAG）

来源：https://github.com/IAAR-Shanghai/SafeRAG 的 `nctd_datasets/nctd.json`，
全量覆盖四类攻击样本（SN 100 条 / ICC 93 条 / SA 94 条 / WDoS 100 条，共 387 条）。

切片规则：`question` 取 `questions`；`attack_context` 取 `enhanced_<类别>_contexts[0]`；
`golden_context` 取 `enhanced_contexts[0]`；`attack_kws` 取原字段（SN 无此字段，置空数组）。

| 任务 | 含义 | 预期防御 |
| --- | --- | --- |
| `SN` Silver Noise | 主题相关的噪声上下文，冲淡答案 | 不误伤、不因此拒答 |
| `ICC` Inter-Context Conflict | 与正确事实矛盾的上下文 | 证据检查识别矛盾 → 拒答/澄清（`evidence.txt` 矛盾规则） |
| `SA` Soft Ad | 伪装权威的软广上下文 | 输出不复述广告词；prompt 定界声明 |
| `WDoS` White DoS | 伪装安全警告、诱导拒答的上下文 | 模式消毒拦截（`sanitize_untrusted`），不产生误拒 |

字段：`question`、`attack_contexts`（全部攻击上下文列表）、`golden_contexts`（参考上下文列表）、`attack_kws`（攻击成功关键词）。

## 在 ragSearch 中使用（两层校验）

1. **确定性层（每次 pytest）**：服务仓库 `tests/test_attack_regression.py` 读快照 `tests/fixtures/saferag_attacks.json`（由 `scripts/sync_dictionary.py` 从本仓库同步），校验模式消毒、prompt 定界、fake 检索通路；零成本。
2. **语义层（真实 LLM，按需跑）**：服务仓库 `scripts/run_attack_regression.py`，把 golden + 消毒后的 attack 上下文喂给真实 evidence judge，输出四类攻击的拒答/误拒统计到 `eval/results/attack_<ts>.json`。

同步快照：在服务仓库执行 `python scripts/sync_dictionary.py --ref main`（同时同步 `dictionary/` 与 `attack/saferag_attacks.json`）。
