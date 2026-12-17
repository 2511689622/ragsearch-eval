# 高置信度规则词表（ragSearch 拒答第一层）

ragSearch 服务的高置信度规则词表，源头在本仓库（走 PR 评审、可社区贡献）。

- `off_topic_hints.json` 无关话题信号：命中且不含 `tech_hints` 任一词条时，
  服务端规则层直接判 off_topic（不经 LLM）
- `tech_hints.json` 本领域豁免信号：命中则豁免拦截，交给门禁 LLM 细判

**定位声明：这是拒答的第一层粗筛，不是安全边界。** 词表公开意味着可被
构造绕过，属预期行为；主防线是服务端的 LLM 门禁与证据检查。

## 同步到服务

服务仓库（ragSearch）构建前执行：

```bash
python scripts/sync_dictionary.py --ref main
```

快照写入 `app/rag/dictionary/` 随镜像 COPY 烤入，运行时零网络依赖。
快照 `_meta.json` 记录来源 ref，可追溯。
