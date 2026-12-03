"""Prompt 模板 — System Prompt 与 Few-shot 示例。"""

from src.schemas import DocumentTemplateSpec

# ── 中文排版常识 ──────────────────────────────────────────
TYPOGRAPHY_KNOWLEDGE = """
## 中文排版常识
### 字号磅值对照
| 字号 | 磅值(pt) |
|------|----------|
| 初号 | 42       |
| 小初 | 36       |
| 一号 | 26       |
| 小一 | 24       |
| 二号 | 22       |
| 小二 | 18       |
| 三号 | 16       |
| 小三 | 15       |
| 四号 | 14       |
| 小四 | 12       |
| 五号 | 10.5     |
| 小五 | 9        |

### 常用排版规范
- 正文：宋体小四(12pt)，Times New Roman英文，1.5倍行距，首行缩进2字符(小四下约0.74cm)
- 一级标题：黑体三号(16pt)，加粗，居中，段前12pt段后6pt
- 二级标题：黑体小三(15pt)，加粗，左对齐，段前6pt段后3pt
- 三级标题：黑体四号(14pt)，加粗，左对齐
- 页边距（学术论文）：上下2.54cm，左3.18cm，右3.18cm
- 页边距（公文）：上3.7cm，下3.5cm，左2.8cm，右2.6cm
- 悬挂缩进：参考文献常用0.74cm（小四字号下约2字符）
- 三线表：顶线1.5pt，底线1.5pt，栏目线0.75pt，无竖线
"""

# ── 严禁事项 ──────────────────────────────────────────────
GUARDRAILS = """
## 严禁事项（一旦违反，输出将被拒绝）
1. 禁止编造不存在的字体名。中文常用字体：宋体、黑体、仿宋、楷体、隶书、幼圆；西文：Times New Roman, Arial, Calibri
2. 字号必须在 1-72pt 范围内
3. 行距倍数必须在 1.0-5.0 之间
4. 页边距不得为负值
5. 编号模板中的 %1, %2 等占位符不得遗漏
6. 标题编号的 level 必须与标题级别一致（Heading1->level=1）
7. 颜色必须使用六位十六进制格式（如 #FF0000）
8. 所有长度单位使用厘米(cm)或磅(pt)，不得混用
"""


def build_system_prompt() -> str:
    """构建完整的 System Prompt，注入 JSON Schema 和排版常识。"""
    json_schema = DocumentTemplateSpec.model_json_schema()

    return f"""你是一个专业的文档排版专家。你的任务是将用户的排版要求转换为精确的 Word 样式参数，输出结构化的 JSON 数据。

## 输出格式
你必须输出一个符合以下 JSON Schema 的 JSON 对象。不要输出任何 JSON 之外的文字。

```json
{json_schema}
```

{TYPOGRAPHY_KNOWLEDGE}

{GUARDRAILS}

## 注意事项
- 如果用户没有明确指定某个样式，使用上述排版常识中的默认值
- 如果用户提供的是 PDF 文本内容，请仔细提取其中的排版规范描述
- 生成 spec_version 固定为 "1.0.0"
- source_description 字段填入对用户需求的简短摘要（一两句话）
"""


def build_error_correction_prompt(
    original_text: str,
    previous_response: str,
    errors: list[str],
) -> str:
    """构建错误修正 Prompt — 用于校验失败后的重试。"""
    error_detail = "\n".join(f"- {e}" for e in errors)

    return f"""你之前的 JSON 输出存在以下校验错误：

{error_detail}

原始用户要求：
{original_text}

你之前的输出：
{previous_response}

请修正上述错误，重新输出完整的、符合 JSON Schema 的 JSON 对象。
只输出 JSON，不要输出其他内容。"""


def build_feedback_parsing_prompt(current_spec_json: str) -> str:
    """构建用户反馈解析 Prompt — 将自然语言修改转为结构化指令。"""
    return f"""你是一个排版参数修改助手。用户将对当前文档模板提出修改意见。
请将用户的自然语言修改指令转换为结构化的修改列表。

## 当前模板规格（JSON）
{current_spec_json}

## 修改指令格式
输出一个修改列表，每个元素包含：
- target_style_id: 要修改的目标样式，必须是以下之一：
  - "Normal"（正文/全局样式）
  - "Heading1" / "Heading2" / "Heading3"（仅当当前规格中存在该标题样式时）
  - "Caption"（题注，仅当规格中存在时）
  - "Reference"（参考文献，仅当规格中存在时）
  - "TableStyle"（三线表，仅当规格中存在时）
  - "HeaderFooter"（页眉页脚，仅当规格中存在时）
  - "PageSetup"（页面设置：页边距、纸张方向）
- property_path: 相对于该目标的属性路径（如 "font.size_pt"，不要带目标样式前缀）
- new_value: 新值（字符串形式）
- reason: 修改理由（简短中文说明）

## 属性路径参考（相对于目标样式）
- 字体大小: font.size_pt
- 中文字体: font.name_east_asian
- 西文字体: font.name_ascii
- 加粗: font.bold
- 斜体: font.italic
- 颜色: font.color_hex
- 行距: paragraph_format.line_spacing
- 首行缩进: paragraph_format.first_line_indent_cm
- 悬挂缩进: paragraph_format.hanging_indent_cm
- 对齐方式: paragraph_format.alignment（LEFT/CENTER/RIGHT/JUSTIFY）
- 段前间距: paragraph_format.space_before_pt
- 段后间距: paragraph_format.space_after_pt
- 页边距（target 为 PageSetup）: margin_top_cm / margin_bottom_cm / margin_left_cm / margin_right_cm

## 注意
- 用户说"标题"时通常指 Heading1；"正文"指 Normal
- 不要修改用户没有提到的属性
- 用户要求与当前值相同时，不要生成该修改项"""
