# ragsearch-eval

ragSearch（openEuler 文档问答助手）的外部数据仓：**拒答词表、评测题集、对抗攻击语料**。
「数据和代码解耦」：内容在这里走 PR 评审与社区贡献，服务仓库在构建期按 ref 拉取快照。

## 目录

- `dictionary/` — 拒答第一层规则词表（JSON，`hints` 数组）
  - `off_topic_hints.json` 无关话题信号
  - `tech_hints.json` 本领域豁免信号
  - 定位声明见 `dictionary/README.md`：**第一层粗筛，不是安全边界**
- `eval/` — 评测题集与跑分脚本
  - `test_cases.xlsx` 175 题（answer 150 / refuse 25），`xlsx_to_jsonl.py` 转 JSONL，`run_score.py` 黑盒打 `/api/rag` 判分
- `attack/` — SafeRAG 四类攻击语料切片（SN/ICC/SA/WDoS 各 10 条）及 README

## 服务仓库同步

在 ragSearch 仓库执行：

```bash
python scripts/sync_dictionary.py --ref main
```

同步三份快照：`dictionary/off_topic_hints.json`、`dictionary/tech_hints.json` → `app/rag/dictionary/`；
`attack/saferag_attacks.json` → `tests/fixtures/saferag_attacks.json`，并写 `_meta.json` 记录来源版本。
该快照随镜像 COPY 烤入，运行时零网络依赖。
