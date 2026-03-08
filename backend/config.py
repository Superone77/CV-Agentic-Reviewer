"""统一读取配置，确保 .env 在需要时被加载。"""
import os
from pathlib import Path

# 项目根目录（cv_agentic_reviewer）
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _ensure_dotenv_loaded():
    """若 DEEPSEEK_API_KEY 未设置，尝试从项目根和 cwd 加载 .env。"""
    if os.environ.get("DEEPSEEK_API_KEY", "").strip():
        return
    try:
        from dotenv import load_dotenv
        load_dotenv(PROJECT_ROOT / ".env")
        load_dotenv(PROJECT_ROOT / "backend" / ".env")
        load_dotenv(Path.cwd() / ".env")
    except Exception:
        pass


def get_deepseek_api_key() -> str:
    """获取 DeepSeek API Key，未设置时抛出 ValueError。"""
    _ensure_dotenv_loaded()
    key = (os.environ.get("DEEPSEEK_API_KEY") or "").strip()
    if not key:
        raise ValueError(
            "环境变量 DEEPSEEK_API_KEY 未设置。"
            f"请在项目根目录 {PROJECT_ROOT} 创建 .env 文件并写入: DEEPSEEK_API_KEY=你的密钥"
        )
    return key
