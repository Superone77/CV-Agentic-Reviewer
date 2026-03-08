import os
import re
import socket
import uuid
from pathlib import Path

from dotenv import load_dotenv


def _get_lan_ip() -> str | None:
    """获取本机局域网 IP（用于输出可访问地址）。"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return None

# 加载 .env
_project_root = Path(__file__).resolve().parent.parent
_backend_dir = Path(__file__).resolve().parent
load_dotenv(_project_root / ".env")
load_dotenv(_backend_dir / ".env")
load_dotenv(Path.cwd() / ".env")

from fastapi import FastAPI, UploadFile, HTTPException, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.services.pdf_parser import extract_text_from_pdf, NO_TEXT_MESSAGE
from backend.services.llm_phase1 import run_phase1
from backend.services.llm_phase2 import run_phase2
from backend.schemas.review import Phase1Response
from backend.schemas.phase2 import Phase2Response
from backend.services.storage import save_task, load_task, get_report
from backend.services.background_task import enqueue_report_task

app = FastAPI(title="Resume Reviewer API", version="0.1.0")


@app.on_event("startup")
def startup():
    try:
        from backend.config import get_deepseek_api_key
        get_deepseek_api_key()
    except ValueError as e:
        import sys
        print("警告:", e, file=sys.stderr)
    port = os.environ.get("PORT", "8000")
    print("---")
    print("可访问的地址：")
    print(f"  本机:    http://127.0.0.1:{port}")
    lan = _get_lan_ip()
    if lan:
        print(f"  局域网:  http://{lan}:{port}")
    print("---")
    print("（若使用其他端口启动，可设置环境变量 PORT=端口号 使上述地址正确）")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ReviewRequestBody(BaseModel):
    text: str


class Phase2RequestBody(BaseModel):
    project_text: str
    summary: str = ""


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/parse-pdf")
async def parse_pdf(file: UploadFile):
    """上传 PDF，返回提取的全文。"""
    text = extract_text_from_pdf(file)
    return {"text": text}


@app.post("/api/review", response_model=Phase1Response)
async def review(body: ReviewRequestBody):
    """根据简历全文执行 Phase 1 全局分析。"""
    if not body.text or not body.text.strip():
        raise HTTPException(status_code=400, detail="简历文本不能为空")
    try:
        return run_phase1(body.text.strip())
    except ValueError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.post("/api/projects/{project_id}/analyze", response_model=Phase2Response)
async def project_analyze(project_id: str, body: Phase2RequestBody):
    """针对单个项目生成追问链与 STAR 故事（Phase 2）。"""
    if not body.project_text or not body.project_text.strip():
        raise HTTPException(status_code=400, detail="项目文本不能为空")
    try:
        return run_phase2(
            project_text=body.project_text.strip(),
            extracted_skills=body.summary.strip(),
        )
    except ValueError as e:
        raise HTTPException(status_code=502, detail=str(e))


def _is_valid_email(s: str) -> bool:
    return bool(s and re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", s.strip()))


@app.post("/api/submit")
async def submit_resume(
    file: UploadFile,
    email: str = Form(...),
    position_description: str = Form(""),
):
    """V2 提交：上传简历 + 邮箱 + 可选岗位描述，返回 Token；后台异步生成报告并发邮件。"""
    if not _is_valid_email(email):
        raise HTTPException(status_code=400, detail="请填写有效的邮箱地址")
    try:
        text = extract_text_from_pdf(file, max_pages=15)
    except HTTPException:
        raise
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail=NO_TEXT_MESSAGE)
    token = str(uuid.uuid4()).replace("-", "")[:24]
    save_task(token, email.strip(), text.strip(), (position_description or "").strip())
    base_url = os.environ.get("BASE_URL", "http://127.0.0.1:8000")
    enqueue_report_task(token, base_url)
    return {
        "token": token,
        "message": "请保存您的 Token。分析在后台进行，完成后将向您的邮箱发送报告链接；您也可通过 Token 直接访问报告页。",
    }


@app.get("/report")
def report_page(request: Request):
    """重定向到报告页前端，保留 URL 查询参数（如 token）以便邮件链接直接打开报告。"""
    query = request.url.query
    redirect_url = f"/report.html?{query}" if query else "/report.html"
    return RedirectResponse(url=redirect_url, status_code=302)


@app.get("/api/report")
async def get_report_by_token(token: str):
    """根据 Token 获取报告状态与内容。"""
    if not token or not token.strip():
        raise HTTPException(status_code=400, detail="缺少 token 参数")
    task = load_task(token.strip())
    if not task:
        raise HTTPException(status_code=404, detail="报告不存在或 Token 无效")
    status = task.get("status", "pending")
    if status == "completed":
        report = task.get("report")
        if report:
            return {"status": "completed", "report": report}
    if status == "failed":
        return {"status": "failed", "error": task.get("error", "生成失败")}
    return {"status": "pending", "message": "报告正在生成中，请稍后刷新或查收邮件"}


# Static frontend (mounted after routes so /api takes precedence)
_frontend = Path(__file__).resolve().parent.parent / "frontend"
if _frontend.exists():
    app.mount("/", StaticFiles(directory=str(_frontend), html=True), name="frontend")
