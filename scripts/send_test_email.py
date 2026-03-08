"""一次性脚本：向指定邮箱发一封测试邮件，验证 SMTP 配置。"""
import sys
from pathlib import Path

# 让 backend 可被导入
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.services.email_sender import send_report_ready_email

if __name__ == "__main__":
    to = sys.argv[1] if len(sys.argv) > 1 else "your_email@example.com"
    token = sys.argv[2] if len(sys.argv) > 2 else "test-token-123"
    base_url = sys.argv[3] if len(sys.argv) > 3 else "http://127.0.0.1:8000"
    ok = send_report_ready_email(to, token, base_url)
    sys.exit(0 if ok else 1)
