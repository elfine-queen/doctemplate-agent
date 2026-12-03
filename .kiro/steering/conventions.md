# 开发约定与已解决的坑

## 环境

- 虚拟环境：`.venv\Scripts\python.exe`（已装全部依赖，含 dev）
- 不要在系统 Python 上装包，一律用 venv

## 常用命令

```powershell
# 测试（单元 + 集成，应全绿，当前 80 个）
.\.venv\Scripts\python.exe -m pytest tests/unit tests/integration -q

# 启动 UI
.\.venv\Scripts\python.exe -m chainlit run src/ui/app.py

# CLI 单次生成
.\.venv\Scripts\python.exe -m src.main -t "标题黑体三号，正文宋体小四，1.5倍行距"
```

## 测试约定

- 测试中**禁止真实 LLM 调用**：mock 目标为 `src.graph.nodes.<节点>.extract_raw_from_text_async`（注意是 async 版本）。
- LangGraph 1.2+：`graph.invoke()` 不能执行 async 节点，集成测试一律用 `asyncio.run(graph.ainvoke(...))`。
- `classify_input` 在无上传文件时会把 `input_mode` 回退为 `text`；测试 docx/preset 流程时要么给 `uploaded_file_paths`，要么预置 `validated_spec`。

## 已解决的坑（别再踩）

1. **sqlite checkpointer 是独立包**：`langgraph.checkpoint.sqlite` 在 `langgraph-checkpoint-sqlite` 包里，不在 langgraph 主包。异步用法：`AsyncSqliteSaver(aiosqlite.connect(path))`，首次使用前 `await checkpointer.setup()`。
2. **pip 假安装**：本机 pip 偶尔只写 dist-info 不落包文件（literalai/syncer 中过招）。症状是 `pip show` 有记录但 import 失败。修法：`pip uninstall` 后重装并 `Test-Path` 验证包目录真实存在。
3. **pip --force-reinstall 会卸载依赖不装回**：对 chainlit 这类包慎用，会弄丢 literalai。
4. **反馈修改的类型转换**：永远不要手工 `type(existing)(new_value)` 转换 LLM 给的字符串值（`bool("False")==True`）。把字符串写回 dict，交给 Pydantic 重新校验统一强转；bool 和枚举用 `feedback_loop._normalize_value` 显式处理。
5. **Word 样式 OOXML 合规**：MS Word 严格校验 `w:rPr`——字体属性必须是子元素（`w:rFonts`/`w:sz`/`w:b`），不能是 rPr 的直接属性，且要清除主题引用（`w:asciiTheme` 等），否则 MS Word 不识别样式（WPS 宽松所以看不出来）。
6. **终端输出捕获**：本环境 PowerShell 回显有干扰，长输出用 `| .\.venv\Scripts\python.exe -c "import sys; open('x.log','w',encoding='utf-8').write(sys.stdin.read())"` 落盘后用 read_file 读。

## 代码风格

- 中文注释和 docstring，函数级说明写清"职责边界"
- 新功能必须带测试：schema 逻辑 → `tests/unit/`，图流程 → `tests/integration/`
- 常亮原则：宁可静默降级（如 LibreOffice 缺失跳过 PDF 预览），不让可选功能拖垮主流程
