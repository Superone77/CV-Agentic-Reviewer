"""简单文件存储：按 Token 存任务与报告。"""
import json
from pathlib import Path
from typing import Optional, Any

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"


def _path(token: str) -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    # 只用 token 中安全字符做文件名
    safe = "".join(c for c in token if c.isalnum() or c in "-_")
    return DATA_DIR / f"{safe}.json"


def save_task(token: str, email: str, resume_text: str, position_description: str = "") -> None:
    data = {
        "status": "pending",
        "email": email,
        "resume_text": resume_text,
        "position_description": position_description or "",
    }
    _path(token).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_task(token: str) -> Optional[dict]:
    p = _path(token)
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def save_report(token: str, report: dict) -> None:
    data = load_task(token) or {}
    data["status"] = "completed"
    data["report"] = report
    _path(token).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def set_failed(token: str, error: str) -> None:
    data = load_task(token) or {}
    data["status"] = "failed"
    data["error"] = error
    _path(token).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def get_report(token: str) -> Optional[dict]:
    data = load_task(token)
    if not data or data.get("status") != "completed":
        return None
    return data.get("report")
