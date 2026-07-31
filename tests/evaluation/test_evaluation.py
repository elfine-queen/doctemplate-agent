"""端到端评估脚本 — 对每个测试用例验证生成结果的样式正确性。

用法:
    python tests/evaluation/test_evaluation.py
    python tests/evaluation/test_evaluation.py --verbose
    python tests/evaluation/test_evaluation.py --case eval-001
"""

import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import pytest

# 添加项目根目录
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.llm.extractor import extract_spec_from_text
from src.engine.docx_builder import build_document
from src.schemas import DocumentTemplateSpec
from src.config import OUTPUT_DIR

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

CASE_FILE = Path(__file__).parent / "test_cases.json"


def load_test_cases(case_id: Optional[str] = None) -> List[dict]:
    """加载测试用例。"""
    with open(CASE_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    cases = data["test_cases"]
    if case_id:
        cases = [c for c in cases if c["id"] == case_id]
        if not cases:
            raise ValueError(f"未找到测试用例: {case_id}")

    return cases


def _get_nested_value(obj: Any, path: str) -> Any:
    """从对象中按路径获取值，如 'normal_style.font_name_east_asian'。"""
    parts = path.split(".")
    current = obj

    if isinstance(current, DocumentTemplateSpec):
        # 顶层特殊映射
        spec = current
        top = parts[0]

        if top == "normal_style":
            current = spec.global_style
        elif top == "heading1":
            current = spec.heading_styles[0] if len(spec.heading_styles) > 0 else None
        elif top == "heading2":
            current = spec.heading_styles[1] if len(spec.heading_styles) > 1 else None
        elif top == "heading3":
            current = spec.heading_styles[2] if len(spec.heading_styles) > 2 else None
        elif top == "heading4":
            current = spec.heading_styles[3] if len(spec.heading_styles) > 3 else None
        elif top == "reference_style":
            current = spec.reference_style
        elif top == "table_style":
            current = spec.table_style
        elif top == "header_footer":
            current = spec.header_footer
        elif top == "page_setup":
            current = spec.page_setup
        else:
            return None

        if current is None:
            return None
        parts = parts[1:]

    for part in parts:
        if current is None:
            return None
        if isinstance(current, dict):
            current = current.get(part)
        elif hasattr(current, "value") and not callable(getattr(current, "value", None)):
            # Enum
            if part == "value":
                current = current.value
            else:
                return None
        else:
            current = getattr(current, part, None)
    return current


def _check_field(spec: DocumentTemplateSpec, path: str, expected_value: Any) -> tuple[bool, str]:
    """检查 spec 中某个字段的值是否匹配期望。"""
    actual = _get_nested_value(spec, path)

    if actual is None and expected_value is not None:
        return False, f"  [{path}] 期望 {expected_value!r}, 实际为 None（样式可能未生成）"

    if isinstance(expected_value, dict):
        # 递归检查子字段
        for sub_key, sub_val in expected_value.items():
            sub_path = f"{path}.{sub_key}"
            sub_ok, sub_msg = _check_field(spec, sub_path, sub_val)
            if not sub_ok:
                return False, sub_msg
        return True, ""

    # 浮点数比较（允许 5% 误差）
    if isinstance(expected_value, (int, float)) and isinstance(actual, (int, float)):
        if isinstance(expected_value, float) or isinstance(actual, float):
            if abs(actual - expected_value) < max(abs(expected_value) * 0.05, 0.1):
                return True, ""
            return False, f"  [{path}] 期望 {expected_value}, 实际 {actual} (偏差 {abs(actual - expected_value):.2f})"

    # 字符串比较
    if isinstance(expected_value, str) and isinstance(actual, str):
        if expected_value.lower() == actual.lower():
            return True, ""

    # 精确比较
    if actual == expected_value:
        return True, ""

    return False, f"  [{path}] 期望 {expected_value!r}, 实际 {actual!r}"


def evaluate_case(case: dict, verbose: bool = False) -> tuple[bool, int, int, list[str]]:
    """评估单个测试用例。

    Returns:
        (passed, num_checks, num_pass, errors)
    """
    case_id = case["id"]
    case_name = case["name"]
    input_text = case["input_text"]
    expected = case["expected"]

    if verbose:
        print(f"\n{'='*60}")
        print(f"用例: {case_id} — {case_name}")
        print(f"输入: {input_text[:100]}...")
        print(f"{'='*60}")

    # 1. LLM 提取
    try:
        spec = extract_spec_from_text(input_text)
    except Exception as e:
        return False, 0, 0, [f"LLM 提取失败: {e}"]

    if verbose:
        print(f"提取成功: {spec.source_description}")

    # 2. 检查所有期望字段
    errors: list[str] = []
    num_checks = 0
    num_pass = 0

    for top_key, expected_fields in expected.items():
        if isinstance(expected_fields, dict):
            for sub_key, sub_val in expected_fields.items():
                path = f"{top_key}.{sub_key}"
                num_checks += 1
                ok, msg = _check_field(spec, path, sub_val)
                if ok:
                    num_pass += 1
                else:
                    errors.append(msg)

    # 3. 验证 Word 模板生成（代码级验证，不调用 LLM）
    try:
        output_path = build_document(spec, output_dir=OUTPUT_DIR)
        if output_path and Path(output_path).exists():
            num_checks += 1
            num_pass += 1
            if verbose:
                print(f"  [生成] Word 模板: {output_path}")
        else:
            errors.append("  [生成] Word 模板文件未创建")
            num_checks += 1
    except Exception as e:
        errors.append(f"  [生成] Word 模板生成失败: {e}")
        num_checks += 1

    passed = len(errors) == 0
    if verbose:
        print(f"结果: {'通过' if passed else '失败'} ({num_pass}/{num_checks})")
        for err in errors:
            print(err)

    return passed, num_checks, num_pass, errors


def run_evaluation(case_id: Optional[str] = None, verbose: bool = False) -> dict:
    """运行全部测试用例评估。

    Returns:
        {"total": int, "passed": int, "checks": int, "results": [...]}
    """
    cases = load_test_cases(case_id)
    results = []

    total_passed = 0
    total_checks = 0
    total_pass = 0

    print(f"\n{'='*60}")
    print(f"文档模板 Agent 评估 — {len(cases)} 个测试用例")
    print(f"{'='*60}")

    for case in cases:
        passed, checks, passes, errors = evaluate_case(case, verbose=verbose)
        results.append({
            "id": case["id"],
            "name": case["name"],
            "passed": passed,
            "checks": checks,
            "passes": passes,
            "errors": errors,
        })

        status = "通过" if passed else "失败"
        if not verbose:
            print(f"  {case['id']} {case['name']}: {status} ({passes}/{checks})")
            if not passed and errors:
                for err in errors[:3]:  # 最多显示3条错误
                    print(err)

        if passed:
            total_passed += 1
        total_checks += checks
        total_pass += passes

    print(f"\n{'='*60}")
    print(f"总计: {total_passed}/{len(cases)} 用例通过, {total_pass}/{total_checks} 检查项通过")
    print(f"{'='*60}\n")

    return {
        "total": len(cases),
        "passed": total_passed,
        "checks": total_checks,
        "passes": total_pass,
        "results": results,
    }


# ── pytest 集成 ──────────────────────────────────────────────

@pytest.fixture(scope="module")
def all_cases():
    return load_test_cases()


def _make_test_func(case: dict):
    """为每个测试用例动态生成 pytest 测试函数。"""
    def test_func():
        passed, checks, passes, errors = evaluate_case(case, verbose=False)
        assert passed, f"评估失败 ({passes}/{checks}):\n" + "\n".join(errors)
    test_func.__name__ = f"test_{case['id']}"
    return test_func


# 动态生成 pytest 测试函数
for _case in load_test_cases():
    _test = _make_test_func(_case)
    globals()[_test.__name__] = _test


# ── 命令行入口 ────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="文档模板 Agent 评估脚本")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")
    parser.add_argument("--case", type=str, default=None, help="仅运行指定用例（如 eval-001）")
    args = parser.parse_args()

    run_evaluation(case_id=args.case, verbose=args.verbose)
