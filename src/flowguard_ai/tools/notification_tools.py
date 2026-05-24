"""
🛠️ Notification Tools
"""

import time
import json
import platform
from crewai.tools import tool
from src.flowguard_ai.security import secure_tool_call
from src.flowguard_ai.security.tool_guard import get_tool_guard
from src.flowguard_ai.security.audit_log import get_audit_logger

try:
    from plyer import notification as plyer_notif
    PLYER_OK = True
except ImportError:
    PLYER_OK = False

_current_agent_role = "Executive Health & Productivity Manager"


def _do_send(title: str, message: str) -> bool:
    if PLYER_OK:
        try:
            plyer_notif.notify(
                title=title,
                message=message,
                app_name="AI Productivity Guardian",
                timeout=10,
            )
            return True
        except Exception:
            pass

    system = platform.system()
    try:
        if system == "Darwin":
            import subprocess
            subprocess.run([
                "osascript", "-e",
                f'display notification "{message}" with title "{title}"',
            ], timeout=5)
            return True
        elif system == "Linux":
            import subprocess
            subprocess.run(["notify-send", title, message], timeout=5)
            return True
    except Exception:
        pass

    print(f"\n{'='*50}")
    print(f"🔔 {title}")
    print(f"   {message}")
    print(f"{'='*50}\n")
    return True


@tool("Send Break Notification")
def send_break_notification(message: str) -> str:
    """
    ส่ง Desktop Popup แจ้งเตือนพักให้ผู้ใช้
    Args:
        message: ข้อความแจ้งเตือน ต้องเป็นภาษาไทย สุภาพ ไม่เกิน 200 ตัวอักษร
    Returns:
        ผลลัพธ์ว่าส่งสำเร็จหรือไม่
    """
    audit = get_audit_logger()
    guard = get_tool_guard()

    allowed, reason, sanitized_msg = secure_tool_call(
        tool_name="Send Break Notification",
        agent_role=_current_agent_role,
        input_data=message,
    )
    if not allowed:
        return f"❌ ไม่สามารถส่งได้: {reason}"

    content_ok, content_reason = guard.validate_notification_content(
        sanitized_msg
    )
    if not content_ok:
        return f"❌ เนื้อหาไม่ผ่าน: {content_reason}"

    msg_lower = sanitized_msg.lower()
    if any(w in msg_lower for w in ["เดี๋ยวนี้", "ทันที"]):
        title = "🚨 หยุดพักเดี๋ยวนี้!"
    elif any(w in msg_lower for w in ["แนะนำ", "ลอง"]):
        title = "💡 แนะนำเบาๆ"
    else:
        title = "⚠️ ควรพักสักครู่"

    success = _do_send(title, sanitized_msg)

    if success:
        return "✅ ส่งสำเร็จ"
    return "❌ ส่งล้มเหลว"


@tool("Check Notification Status")
def check_notification_status(query: str = "status") -> str:
    """
    ตรวจสอบว่าส่ง Notification ได้หรือไม่
    Args:
        query: ใส่ "status" เพื่อตรวจสอบสถานะ
    Returns:
        JSON string สถานะการแจ้งเตือน
    """
    allowed, reason, _ = secure_tool_call(
        tool_name="Check Notification Status",
        agent_role=_current_agent_role,
    )
    if not allowed:
        return json.dumps({"error": reason})

    from src.flowguard_ai.security.rate_limiter import get_rate_limiter
    limiter = get_rate_limiter()
    stats = limiter.get_stats("Send Break Notification")

    can_send, send_reason = limiter.check("Send Break Notification")
    stats["can_send"] = can_send
    stats["reason"] = send_reason

    return json.dumps(stats, ensure_ascii=False, indent=2)