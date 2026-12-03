"""LangGraph 条件路由函数。"""

from .state import AgentState


def route_by_input_mode(state: AgentState) -> str:
    """输入分类后，路由到对应的解析节点（preset 直达校验）。"""
    mode = state.get("input_mode", "text")
    valid_modes = {"text", "pdf", "docx", "image", "preset"}
    if mode not in valid_modes:
        return "text"
    return mode


def route_after_validation(state: AgentState) -> str:
    """校验后决定：生成 / 带错误回解析节点重试 / 报错终止。"""
    if state.get("validated_spec") is not None:
        return "generate"
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 3)
    if retry_count < max_retries:
        mode = state.get("input_mode", "text")
        return mode  # 回到对应解析节点，validation_errors 已写入 state
    return "error_end"


def route_after_present(state: AgentState) -> str:
    """用户反馈后决定：交付 / 修改 / 取消。"""
    action = state.get("next_action", "confirm")
    if action == "confirm":
        return "deliver"
    elif action == "modify":
        feedback_round = state.get("feedback_round", 0)
        max_feedback = state.get("max_feedback_rounds", 3)
        if feedback_round < max_feedback:
            return "feedback_loop"
        else:
            return "deliver"  # 超限强制交付
    else:
        return "cancel_end"
