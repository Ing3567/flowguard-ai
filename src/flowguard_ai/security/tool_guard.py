"""
🛡️ Tool Guard - ตรวจสอบว่า Agent มีสิทธิ์เรียก Tool หรือไม่
ป้องกัน Agent เรียก Tool ที่ไม่ได้รับอนุญาต

ตัวอย่างภัย:
  Health Agent ถูก Prompt Inject ให้เรียก send_notification
  → Tool Guard จะบล็อกทันที
"""

from typing import Optional, Tuple
from ..utils.config_loader import get_config


class ToolGuard:
    """ตรวจสอบสิทธิ์ก่อนให้ Agent เรียก Tool"""

    def __init__(self):
        config = get_config()
        self.permissions = config.get(
            "security", {}
        ).get("tool_permissions", {})

        # Notification Content Guard
        notif_cfg = config.get(
            "security", {}
        ).get("notification_guard", {})

        self.max_msg_length = notif_cfg.get("max_message_length", 200)
        self.blocked_content = [
            w.lower() for w in notif_cfg.get("blocked_content", [])
        ]
        self.must_thai = notif_cfg.get("must_contain_thai", True)

    def check_permission(
        self,
        agent_role: str,
        tool_name: str,
    ) -> Tuple[bool, str]:
        """
        ตรวจสอบว่า Agent มีสิทธิ์เรียก Tool นี้หรือไม่
        
        Returns:
            (allowed, reason)
        """
        perms = self.permissions.get(agent_role)

        if perms is None:
            # ไม่มี Config = อนุญาตทุก Tool (unsafe)
            return True, "No permission config found (default allow)"

        # เช็ค Denied List ก่อน (ชนะ Allowed)
        denied = perms.get("denied", [])
        if tool_name in denied:
            return False, (
                f"DENIED: Agent '{agent_role}' "
                f"ไม่มีสิทธิ์ใช้ '{tool_name}'"
            )

        # เช็ค Allowed List
        allowed = perms.get("allowed", [])
        if tool_name in allowed:
            return True, "OK"

        # ไม่อยู่ใน Allowed = ไม่ให้ (default deny)
        return False, (
            f"NOT_ALLOWED: '{tool_name}' ไม่อยู่ใน "
            f"allowed list ของ '{agent_role}'"
        )

    def validate_notification_content(
        self,
        message: str,
    ) -> Tuple[bool, str]:
        """
        ตรวจสอบเนื้อหา Notification ก่อนส่ง
        ป้องกัน Data Exfiltration
        """
        # เช็คความยาว
        if len(message) > self.max_msg_length:
            return False, (
                f"ข้อความยาวเกิน {self.max_msg_length} ตัวอักษร "
                f"(ได้ {len(message)})"
            )

        # เช็ค Blocked Content
        msg_lower = message.lower()
        for blocked in self.blocked_content:
            if blocked in msg_lower:
                return False, (
                    f"ข้อความมีคำต้องห้าม: '{blocked}'"
                )

        # เช็คว่ามีภาษาไทย
        if self.must_thai:
            thai_chars = [
                c for c in message
                if "\u0e00" <= c <= "\u0e7f"
            ]
            if len(thai_chars) == 0:
                return False, (
                    "ข้อความต้องมีภาษาไทยอย่างน้อย 1 ตัวอักษร"
                )

        return True, "OK"


# Singleton
_guard = None

def get_tool_guard() -> ToolGuard:
    global _guard
    if _guard is None:
        _guard = ToolGuard()
    return _guard