# doctemplate-agent 项目指南

## 项目是什么

智能文档模板生成 Agent：输入排版要求（自然语言 / PDF / Word / 排版截图），输出样式完备的 Word (.docx) 和 LaTeX (.tex) 空白模板。

## 架构骨架

```
Chainlit UI (async) → LangGraph StateGraph (8 节点, async) → Anthropic Claude API (Tool Use 结构化输出)
```

核心边界（改动时必须遵守）：

1. **Pydantic 契约是唯一接口**：`src/schemas/` 的 `DocumentTemplateSpec` 是 LLM 层与引擎层之间的唯一数据通道。LLM 只产出 raw dict，Pydantic 校验只在 `validate_spec` 节点执行；引擎层（`src/engine/`）只消费校验后的 spec，永不直接调用 LLM。
2. **校验重试循环**：解析节点（parse_nl/parse_pdf/parse_image）失败时，图会把 `validation_errors` 和上次输出注入纠错 Prompt 回退重试（≤3 次）。不要在解析节点内部自己做 Pydantic 校验，那会绕过重试循环。
3. **LLM 节点全异步**：所有调用 LLM 的节点必须是 `async def`，走 `extract_raw_from_text_async` / `parse_user_modifications_async` / `extract_raw_from_image_async`。同步阻塞调用会卡死 Chainlit 事件循环。
4. **RAG 双模**：ChromaDB（字符 N-gram 嵌入，离线）优先，TF-IDF 兜底。嵌入切换用环境变量 `RAG_EMBEDDING=sentence-transformers`。
5. **preset 直达路由**：预设模板/样式库加载的 spec 通过 `input_mode="preset"` 跳过解析直达校验，不得触发 LLM 调用（有集成测试守卫）。

## 目录速查

| 目录 | 职责 |
|---|---|
| `src/schemas/` | Pydantic 数据契约（防幻觉防火墙） |
| `src/graph/` | LangGraph 状态图（state/builder/edges/nodes） |
| `src/engine/` | 纯代码文档引擎，无 LLM（docx/latex/pdf/预览/预设） |
| `src/llm/` | Anthropic 客户端、Prompt、Tool Use 提取器 |
| `src/rag/` | 知识库加载、嵌入、Chroma 存储、双模检索 |
| `src/storage/` | SQLite、异步 checkpointer、样式库 CRUD |
| `src/ui/` | Chainlit 前端 |
