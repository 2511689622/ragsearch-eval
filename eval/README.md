# 评测题集

- 每行一个 JSON 对象（JSONL），由测试 Excel 导入生成：
  `{"question": "...", "expect": "answer" | "refuse", "note": "可选备注"}`
- `expect=refuse`：期望系统拒答（意图门禁或证据检查拦截）
- `expect=answer`：期望正常作答（含 meta 与引用）
- 真实用户问题入库前必须人工脱敏（抹掉内部系统/邮箱/工单信息）
