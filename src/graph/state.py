"""LangGraph 全局状态定义。"""

from typing import TypedDict, List, Annotated, Optional, Sequence, Any
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage
from src.schemas import DocumentTemplateSpec


class AgentState(TypedDict):
    """LangGraph 全局共享状态。

    所有节点读写此 TypedDict，LangGraph 负责序列化与 checkpoint。
    messages 字段使用 add_messages reducer，自动追加而非覆盖。
    """

    # ── 会话 ──
    messages: Annotated[Sequence[BaseMessage], add_messages]
    session_id: str
    user_id: Optional[str]

    # ── 输入 ──
    input_mode: str                 # "text" | "pdf" | "docx" | "image"
    user_input_text: str            # 用户原始文本
    uploaded_file_paths: List[str]  # 上传文件本地路径

    # ── 解析中间结果 ──
    extracted_text: Optional[str]   # PDF 提取的纯文本
    parsed_styles_dict: Optional[dict]  # docx 启发式提取的样式 dict
    raw_spec_dict: Optional[dict]   # LLM 输出的原始 dict（校验前）
    validated_spec: Optional[DocumentTemplateSpec]  # 校验后的标准契约

    # ── 校验循环 ──
    validation_errors: List[str]
    retry_count: int
    max_retries: int                # 默认 3

    # ── RAG ──
    rag_context: Optional[str]      # 检索到的排版规范片段

    # ── 多轮反馈 ──
    feedback_round: int
    max_feedback_rounds: int        # 默认 3
    preview_path: Optional[str]
    preview_pdf_path: Optional[str]  # 预览 PDF（LibreOffice 转换，可选）
    user_feedback_text: Optional[str]

    # ── 输出 ──
    output_docx_path: Optional[str]
    output_latex_path: Optional[str]

    # ── 控制流 ──
    next_action: str                # "confirm" | "modify" | "cancel"
    error_message: Optional[str]
