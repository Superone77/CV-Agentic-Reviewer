"""报告就绪邮件发送。若未配置 SMTP 则仅打印链接与 Token 到控制台。"""
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr
from pathlib import Path

# 确保读取到项目根 .env 中的 SMTP 配置
def _ensure_dotenv():
    if os.environ.get("SMTP_HOST", "").strip():
        return
    try:
        from dotenv import load_dotenv
        root = Path(__file__).resolve().parent.parent.parent
        load_dotenv(root / ".env")
        load_dotenv(root / "backend" / ".env")
        load_dotenv(Path.cwd() / ".env")
    except Exception:
        pass

# 可选环境变量：SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM, SMTP_FROM_NAME, BASE_URL
def send_report_ready_email(to_email: str, token: str, base_url: str = "") -> bool:
    _ensure_dotenv()
    base_url = (base_url or os.environ.get("BASE_URL", "http://127.0.0.1:8000")).rstrip("/")
    report_url = f"{base_url}/report?token={token}"

    subject = "您的简历报告已就绪 / Your CV Review is Ready"
    body_plain = f"""
您的简历报告已就绪。

查看报告（请点击或复制到浏览器）：
{report_url}

备用方式：访问 {base_url}/report 并手动输入您的 Token。

您的 Access Token：
{token}

本报告由 AI 生成，仅供参考，请结合自身判断使用。
"""
    body_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>简历报告已就绪</title>
</head>
<body style="margin:0; padding:0; background:#E8EAED; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; font-size: 16px; line-height: 1.6; color: #1F2937;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#E8EAED;">
    <tr>
      <td style="padding: 32px 16px;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width: 520px; margin: 0 auto;">
          <tr>
            <td style="padding-bottom: 24px; font-size: 14px; color: #6B7280; font-weight: 500;">CV Agentic Reviewer</td>
          </tr>
          <tr>
            <td style="background:#FFFFFF; border-radius: 12px; padding: 32px 28px; border: 1px solid #E5E7EB;">
              <h1 style="margin:0 0 8px; font-size: 20px; font-weight: 600; color: #1F2937;">您的简历报告已就绪</h1>
              <p style="margin:0 0 24px; font-size: 15px; color: #6B7280;">分析已完成，点击下方按钮查看报告。</p>
              <table role="presentation" cellspacing="0" cellpadding="0">
                <tr>
                  <td style="border-radius: 8px; background: #059669;">
                    <a href="{report_url}" style="display: inline-block; padding: 12px 24px; color: #FFFFFF; text-decoration: none; font-size: 15px; font-weight: 600;">查看报告</a>
                  </td>
                </tr>
              </table>
              <p style="margin: 24px 0 0; font-size: 14px; color: #6B7280;">若按钮无效，请复制以下链接到浏览器打开：</p>
              <p style="margin: 6px 0 0;"><a href="{report_url}" style="color: #4B5563; word-break: break-all;">{report_url}</a></p>
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top: 24px; padding-top: 20px; border-top: 1px solid #E5E7EB;">
                <tr>
                  <td>
                    <p style="margin:0; font-size: 13px; color: #6B7280;">备用方式：打开 <a href="{base_url}/report" style="color: #4B5563;">{base_url}/report</a>，手动输入 Token：</p>
                    <p style="margin: 8px 0 0; padding: 10px 12px; background: #F3F4F6; border-radius: 6px; font-family: ui-monospace, monospace; font-size: 13px; word-break: break-all; color: #374151;">{token}</p>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <tr>
            <td style="padding-top: 20px; font-size: 12px; color: #9CA3AF;">本报告由 AI 生成，仅供参考，请结合自身判断使用。</td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""
    host = os.environ.get("SMTP_HOST")
    if not host:
        print("[Email] 未配置 SMTP，请保存以下链接与 Token：")
        print(f"  报告链接: {report_url}")
        print(f"  Token: {token}")
        return True
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER", "")
    password = os.environ.get("SMTP_PASSWORD", "")
    from_addr = os.environ.get("SMTP_FROM", user)
    from_name = (os.environ.get("SMTP_FROM_NAME") or "CV Agentic Reviewer").strip()
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = formataddr((from_name, from_addr))
    msg["To"] = to_email
    msg.attach(MIMEText(body_plain, "plain", "utf-8"))
    msg.attach(MIMEText(body_html, "html", "utf-8"))
    try:
        if port == 465:
            with smtplib.SMTP_SSL(host, port) as server:
                if user and password:
                    server.login(user, password)
                server.sendmail(from_addr, [to_email], msg.as_string())
        else:
            with smtplib.SMTP(host, port) as server:
                if port == 587:
                    server.starttls()
                if user and password:
                    server.login(user, password)
                server.sendmail(from_addr, [to_email], msg.as_string())
        print(f"[Email] 已发送至 {to_email}")
        return True
    except Exception as e:
        print(f"[Email] 发送失败: {e}")
        print(f"  报告链接: {report_url}\n  Token: {token}")
        return False
