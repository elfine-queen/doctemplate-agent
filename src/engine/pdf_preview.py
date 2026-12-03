"""docx → PDF 预览转换 — LibreOffice headless。

未安装 LibreOffice 时静默降级（返回 None），不影响主流程。
"""

import logging
import shutil
import subprocess
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

_SOFFICE_CANDIDATES = [
    "soffice",  # PATH 中
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    "/usr/bin/soffice",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
]

CONVERT_TIMEOUT = 120


def find_soffice() -> Optional[str]:
    """查找 LibreOffice 可执行文件。"""
    for candidate in _SOFFICE_CANDIDATES:
        if Path(candidate).is_absolute():
            if Path(candidate).exists():
                return candidate
        else:
            found = shutil.which(candidate)
            if found:
                return found
    return None


def convert_docx_to_pdf(docx_path: str, output_dir: str) -> Optional[str]:
    """将 docx 转为 PDF，返回 PDF 路径；不可用或失败时返回 None。"""
    soffice = find_soffice()
    if not soffice:
        logger.info("未找到 LibreOffice，跳过 PDF 预览转换")
        return None

    try:
        subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf",
             "--outdir", output_dir, docx_path],
            check=True,
            capture_output=True,
            timeout=CONVERT_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        logger.warning("PDF 转换超时（%ds）", CONVERT_TIMEOUT)
        return None
    except Exception as e:
        logger.warning("PDF 转换失败: %s", e)
        return None

    pdf_path = Path(output_dir) / (Path(docx_path).stem + ".pdf")
    if pdf_path.exists():
        logger.info("PDF 预览已生成: %s", pdf_path)
        return str(pdf_path)

    logger.warning("PDF 转换命令执行成功但未找到输出文件")
    return None
