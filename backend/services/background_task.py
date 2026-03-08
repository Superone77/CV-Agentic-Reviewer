"""提交后异步执行：运行 V2 流水线 → 存报告 → 发邮件。"""
import threading
from backend.services.storage import load_task, save_report, set_failed
from backend.services.llm_pipeline_v2 import run_pipeline_v2
from backend.schemas.report_v2 import ReportV2
from backend.services.email_sender import send_report_ready_email


def run_report_task(token: str, base_url: str = "") -> None:
    """在后台线程中执行：加载任务 → 跑流水线 → 存报告 → 发邮件。"""
    try:
        task = load_task(token)
        if not task or task.get("status") != "pending":
            return
        resume_text = task.get("resume_text", "")
        position_description = task.get("position_description", "")
        email = task.get("email", "")
        if not resume_text:
            set_failed(token, "简历文本为空")
            return
        report = run_pipeline_v2(resume_text, position_description)
        save_report(token, report.model_dump())
        if email:
            send_report_ready_email(email, token, base_url)
    except Exception as e:
        set_failed(token, str(e))
        raise


def enqueue_report_task(token: str, base_url: str = "") -> None:
    """非阻塞：启动后台线程执行报告任务。"""
    def _run():
        run_report_task(token, base_url)
    t = threading.Thread(target=_run, daemon=True)
    t.start()
