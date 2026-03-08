import io
from fastapi import UploadFile, HTTPException
import pdfplumber

MAX_PDF_BYTES = 10 * 1024 * 1024   # 10MB
MAX_PAGES = 50
MAX_PAGES_V2 = 15  # V2 提交仅分析前 15 页

NO_TEXT_MESSAGE = (
    "PDF 未能提取到文字，且 OCR 也未识别到有效内容。请确认文件为可读的简历 PDF（若为扫描件，请在本机安装 Tesseract 以启用 OCR）。"
)


def _extract_with_pdfplumber(raw: bytes, max_pages: int) -> str:
    buf = io.BytesIO(raw)
    with pdfplumber.open(buf) as pdf:
        parts = []
        for page in pdf.pages[:max_pages]:
            text = page.extract_text()
            if text and text.strip():
                parts.append(text.strip())
        return "\n\n".join(parts) if parts else ""


def _extract_with_pymupdf(raw: bytes, max_pages: int) -> str:
    """备用：PyMuPDF 有时能从不规范或部分有文字层的 PDF 中抽出文字。"""
    try:
        import fitz  # pymupdf
    except ImportError:
        return ""
    doc = fitz.open(stream=raw, filetype="pdf")
    try:
        parts = []
        for i in range(min(len(doc), max_pages)):
            page = doc[i]
            text = page.get_text()
            if text and text.strip():
                parts.append(text.strip())
        return "\n\n".join(parts) if parts else ""
    finally:
        doc.close()


def _extract_with_ocr(raw: bytes, max_pages: int) -> str:
    """无文字层时用 OCR：将每页渲染为图片后调用 Tesseract 识别（需本机安装 Tesseract）。"""
    try:
        import fitz  # pymupdf
        import pytesseract
        from PIL import Image
    except ImportError:
        return ""
    try:
        doc = fitz.open(stream=raw, filetype="pdf")
    except Exception:
        return ""
    matrix = fitz.Matrix(2.0, 2.0)
    lang = "chi_sim+eng"
    try:
        # 若未安装中文语言包会抛 TesseractError，改为仅英文
        img = Image.new("RGB", (10, 10), color="white")
        pytesseract.image_to_string(img, lang=lang)
    except pytesseract.TesseractNotFoundError:
        doc.close()
        return ""
    except (pytesseract.TesseractError, Exception):
        lang = "eng"
    parts = []
    try:
        for i in range(min(len(doc), max_pages)):
            page = doc[i]
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            img_bytes = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_bytes))
            text = pytesseract.image_to_string(img, lang=lang)
            if text and text.strip():
                parts.append(text.strip())
    except Exception:
        pass
    finally:
        doc.close()
    return "\n\n".join(parts) if parts else ""


def extract_text_from_pdf(file: UploadFile, max_pages: int = MAX_PAGES) -> str:
    """从上传的 PDF 中提取全文：pdfplumber → PyMuPDF → OCR（需安装 Tesseract）。"""
    raw = file.file.read()
    if len(raw) > MAX_PDF_BYTES:
        raise HTTPException(status_code=400, detail="PDF 超过 10MB 限制")
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="请上传 PDF 文件")

    try:
        text = _extract_with_pdfplumber(raw, max_pages)
        if not text:
            text = _extract_with_pymupdf(raw, max_pages)
        if not text:
            text = _extract_with_ocr(raw, max_pages)
        return text
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"PDF 解析失败: {str(e)}")
