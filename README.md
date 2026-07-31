# 智能文档模板生成 Agent

将排版要求（自然语言 / PDF / Word 参考）转化为可直接使用的空白 Word 和 LaTeX 模板，实现**内容与排版解耦**。

## 核心功能

- **自然语言输入**：如"标题黑体三号加粗居中，正文宋体小四，1.5倍行距"
- **PDF 解析**：上传学校或公司的排版规范 PDF，自动提取要求
- **Word 参考**：上传现有 .docx 文件，启发式提取样式
- **图片识别**：上传排版截图，Claude Vision 识别样式信息
- **多轮修改**：生成预览后可自然语言提出修改，Agent 增量调整
- **RAG 规范增强**：内置 GB/T 7714 参考文献、学位论文格式等国标知识库
- **6 类样式**：正文、1-3 级标题+多级列表、题注、参考文献、三线表、页眉页脚
- **双格式输出**：Word (.docx) + LaTeX (.cls)

## 技术架构

```
Chainlit UI → LangGraph StateGraph → Anthropic Claude API
                  ├── Pydantic V2 数据契约（防幻觉防火墙）
                  ├── python-docx + lxml（OOXML 底层操作）
                  ├── ChromaDB / TF-IDF 双模 RAG 检索
                  ├── LangSmith（追踪与评估）
                  └── SQLite（MemorySaver 检查点）
```

## 快速开始

### 环境要求

- Python >= 3.11
- Anthropic API 密钥（或兼容的 DeepSeek API）

### 安装

```bash
git clone <repo-url>
cd agent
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
chainlit run src/main.py
```

浏览器访问 `http://localhost:8000`，输入排版要求即可开始。

## 项目结构

```
agent/
├── src/
│   ├── main.py              # Chainlit 启动入口
│   ├── config.py             # 全局配置
│   ├── schemas/              # Pydantic V2 数据契约
│   │   ├── style_primitives.py   # FontConfig, ParagraphFormatConfig
│   │   ├── style_definitions.py  # StyleDefinition, TableStyleConfig
│   │   ├── document_spec.py      # DocumentTemplateSpec 顶级契约
│   │   └── feedback.py           # UserFeedbackRequest 修改模型
│   ├── graph/                # LangGraph 状态图
│   │   ├── state.py              # AgentState TypedDict
│   │   ├── builder.py            # 12 节点 + 条件路由
│   │   └── nodes/                # 各节点实现
│   ├── engine/               # 文档引擎层（纯代码，无 LLM）
│   │   ├── docx_builder.py       # Word 生成（6 类样式）
│   │   ├── docx_parser.py        # Word 启发式样式提取
│   │   ├── latex_builder.py      # LaTeX 模板生成
│   │   ├── pdf_extractor.py      # PDF 文本提取
│   │   └── preview_filler.py     # 模板预览（填充示例文本）
│   ├── llm/                  # LLM 层
│   │   ├── client.py             # Anthropic 客户端
│   │   ├── prompts.py            # Prompt 模板（含字号对照表）
│   │   └── extractor.py          # LLM 样式提取 + 自修正重试
│   ├── rag/                  # RAG 知识库检索
│   │   ├── loader.py             # 文档加载与分块
│   │   └── retriever.py          # TF-IDF 关键词检索
│   ├── storage/              # 持久化层
│   │   ├── database.py           # SQLite 初始化
│   │   └── checkpointer.py       # LangGraph 检查点
│   └── ui/                   # Chainlit 前端
│       ├── app.py                # 消息/回调处理
│       ├── handlers.py           # Chainlit 生命周期
│       └── components.py         # 可复用 UI 组件
├── data/
│   └── knowledge/            # RAG 知识库源文档
│       ├── gb7714.txt            # GB/T 7714-2015 参考文献标准
│       └── thesis_format.txt     # 学位论文格式通用规范
├── tests/
│   ├── unit/                     # 单元测试（55 个）
│   ├── integration/              # 集成测试
│   └── evaluation/               # 评估用例（20 个）
└── pyproject.toml
```

## 支持的样式类型

| 样式 | 说明 |
|------|------|
| Normal | 正文：字体、字号、行距、首行缩进、对齐方式 |
| Heading 1-3 | 多级标题 + 自动编号（中文/数字/罗马） |
| Caption | 图表题注格式 |
| Reference | 参考文献格式（悬挂缩进） |
| 三线表 | 顶线 1.5pt + 底线 1.5pt + 栏目线 0.75pt |
| 页眉页脚 | 奇偶页不同、首页不同、页码位置 |

## 已知问题

- **MS Word 样式识别**：生成的 .docx 在 WPS 中样式可正常识别，但在 MS Word 中部分样式可能不被识别。初步排查为 OOXML 合规性问题，待进一步修复。详见项目记忆。

## 运行测试

```bash
# 单元测试 + 集成测试
pytest tests/unit tests/integration -v

# 评估测试（需要 API 密钥，会调用 LLM）
python tests/evaluation/test_evaluation.py --verbose
```

## 许可证

MIT
