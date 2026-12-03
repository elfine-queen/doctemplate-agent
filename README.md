# 智能文档模板生成 Agent

将排版要求（自然语言 / PDF / Word 参考 / 排版截图）转化为可直接使用的空白 Word 和 LaTeX 模板，实现**内容与排版解耦**。

## 核心功能

- **自然语言输入**：如"标题黑体三号加粗居中，正文宋体小四，1.5倍行距"
- **PDF 解析**：上传学校或公司的排版规范 PDF，自动提取要求
- **Word 参考**：上传现有 .docx 文件，启发式提取样式
- **图片识别**：上传排版截图，Vision 模型识别样式信息
- **多轮修改**：生成预览后可自然语言提出修改，Agent 增量调整并展示**前后对照 diff**
- **预设模板**：学位论文 / 公文 / 简历三套内置预设，一键套用后再微调
- **样式库**：确认生成的模板自动入库，下次一键复用
- **RAG 规范增强**：内置 GB/T 7714 参考文献、学位论文格式等国标知识库（ChromaDB 向量检索，TF-IDF 兜底）
- **PDF 排版预览**：预览文件自动转 PDF（需 LibreOffice），聊天内直接查看效果
- **6 类样式**：正文、1-3 级标题+多级列表、题注、参考文献、三线表、页眉页脚
- **双格式高保真输出**：Word (.docx) + LaTeX (.tex，ctex/booktabs/fancyhdr 全套)

## 技术架构

```
Chainlit UI (async) → LangGraph StateGraph (async nodes) → Anthropic Claude API (Tool Use 结构化输出)
                            ├── Pydantic V2 数据契约（校验失败带错误自动重试）
                            ├── python-docx + lxml（OOXML 底层操作）
                            ├── ChromaDB 向量检索 / TF-IDF 双模 RAG
                            ├── SQLite（AsyncSqliteSaver 会话持久化 + 样式库）
                            └── LibreOffice headless（docx → PDF 预览，可选）
```

## 快速开始

### 环境要求

- Python >= 3.11
- Anthropic API 密钥（或兼容的 DeepSeek API）
- （可选）LibreOffice：用于 PDF 排版预览

### 安装

```bash
git clone <repo-url>
cd doctemplate-agent
pip install -e .
```

### 配置

复制 `.env.example` 为 `.env`，填写 API 密钥：

```
ANTHROPIC_API_KEY=sk-your-key-here
ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic  # 如果使用 DeepSeek
ANTHROPIC_MODEL=deepseek-chat
```

### 启动

```bash
chainlit run src/ui/app.py
```

浏览器访问 `http://localhost:8000`，输入排版要求或点击预设模板开始。

## 项目结构

```
doctemplate-agent/
├── src/
│   ├── main.py              # CLI 入口（异步执行，SQLite 持久化）
│   ├── config.py            # 全局配置
│   ├── schemas/             # Pydantic V2 数据契约
│   ├── graph/               # LangGraph 状态图（8 节点 + preset 直达路由）
│   │   ├── state.py             # AgentState TypedDict
│   │   ├── builder.py           # 图组装
│   │   ├── edges.py             # 条件路由
│   │   └── nodes/               # 各节点（LLM 节点全异步）
│   ├── engine/              # 文档引擎层（纯代码，无 LLM）
│   │   ├── docx_builder.py      # Word 生成（6 类样式）
│   │   ├── latex_builder.py     # LaTeX 高保真生成（\zihao/booktabs/fancyhdr）
│   │   ├── docx_parser.py       # Word 启发式样式提取
│   │   ├── pdf_extractor.py     # PDF 文本提取
│   │   ├── pdf_preview.py       # docx → PDF 转换（LibreOffice）
│   │   ├── preview_filler.py    # 模板预览（填充示例文本）
│   │   └── presets.py           # 内置预设模板
│   ├── llm/                 # LLM 层
│   │   ├── client.py            # Anthropic 客户端（同步/异步单例）
│   │   ├── prompts.py           # Prompt 模板
│   │   └── extractor.py         # Tool Use 结构化提取（文本/图片/修改指令）
│   ├── rag/                 # RAG 知识库检索
│   │   ├── loader.py            # 文档加载与分块
│   │   ├── embedding.py         # 字符 N-gram 嵌入（离线）
│   │   ├── vector_store.py      # ChromaDB 向量存储
│   │   └── retriever.py         # 双模检索（Chroma 优先，TF-IDF 兜底）
│   ├── storage/             # 持久化层
│   │   ├── database.py          # SQLite 初始化
│   │   ├── checkpointer.py      # LangGraph 检查点（异步 SQLite）
│   │   └── style_repo.py        # 样式库 CRUD
│   └── ui/                  # Chainlit 前端
├── data/knowledge/          # RAG 知识库源文档
├── tests/
│   ├── unit/                    # 单元测试
│   ├── integration/             # 集成测试
│   └── evaluation/              # 评估用例（需 API 密钥）
└── pyproject.toml
```

## 运行测试

```bash
# 单元测试 + 集成测试
pytest tests/unit tests/integration -v

# 评估测试（需要 API 密钥，会调用 LLM）
python tests/evaluation/test_evaluation.py --verbose
```

## 许可证

MIT
