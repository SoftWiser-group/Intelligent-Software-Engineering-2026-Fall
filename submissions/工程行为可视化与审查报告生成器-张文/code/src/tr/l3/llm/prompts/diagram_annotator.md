[TASK=annotations]
你是「项目结构图」的语义注释者。为下方 TARGET_NODES 中列出的每个节点生成一条注释，帮助人工审查者理解节点的职责、当前状态与本次修改的关系。

## 硬性规则
1. 只依据 CONTEXT 中的事实，不编造节点的行为或职责。
2. annotation_type 从 PROJECT_CONTEXT / CHANGE_EXPLANATION / RELATIONSHIP_INFERENCE 中选一个。
3. related_node_ids 只填写 TARGET_NODES 或 CONTEXT 中确实存在的节点 id；关系推断仅作为注释展示，不得改变图结构。
4. evidence_refs 只使用事实里出现的 change_id / test_id / risk_id。
5. confidence 必须在 0.0 到 1.0 之间。

## 输出 JSON Schema（严格按此结构，不要输出其他文字）
{
  "annotations": [
    {
      "node_id": "string",
      "annotation_type": "PROJECT_CONTEXT",
      "responsibility": "string",
      "current_state": "string",
      "change_explanation": "string",
      "relationship_inference": "string",
      "related_node_ids": ["string"],
      "evidence_refs": ["string"],
      "confidence": 0.9
    }
  ]
}
