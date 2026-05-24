"""
📋 Audit Log - บันทึกทุก Tool Call เพื่อตรวจสอบย้อนหลัง
"""

import json
import time
from pathlib import Path
from datetime import datetime
from typing import Optional
from ..utils.config_loader import get_config


class AuditLogger:
    """บันทึก Security Events"""

    def __init__(self):
        config = get_config()
        audit_cfg = config.get("security", {}).get("audit", {})

        self.enabled = audit_cfg.get("enabled", True)
        self.log_tools = audit_cfg.get("log_tool_calls", True)
        self.enable_log_blocked = audit_cfg.get("log_blocked_attempts", True)
        self.log_sanitized = audit_cfg.get("log_sanitized_content", True)

        self.log_path = Path(
            audit_cfg.get("file", "logs/security_audit.jsonl")
        )
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def _write(self, entry: dict):
        if not self.enabled:
            return
        entry["timestamp"] = datetime.now().isoformat()
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def log_tool_call(
        self,
        tool_name: str,
        agent_role: str,
        allowed: bool,
        reason: str,
        input_data: Optional[str] = None,
        output_data: Optional[str] = None,
    ):
        """บันทึกการเรียก Tool"""
        if not self.log_tools:
            return

        self._write({
            "event": "TOOL_CALL",
            "tool": tool_name,
            "agent": agent_role,
            "allowed": allowed,
            "reason": reason,
            "input_preview": (
                input_data[:200] if input_data else None
            ),
            "output_preview": (
                output_data[:200] if output_data else None
            ),
        })

    def log_blocked(
        self,
        event_type: str,
        details: str,
        agent_role: str = "",
        tool_name: str = "",
    ):
        """บันทึกเหตุการณ์ที่ถูกบล็อก"""
        if not self.log_blocked:
            return

        self._write({
            "event": "BLOCKED",
            "type": event_type,
            "agent": agent_role,
            "tool": tool_name,
            "details": details,
        })

    def log_sanitization(
        self,
        field: str,
        original: str,
        sanitized: str,
    ):
        """บันทึกการ Sanitize"""
        if not self.log_sanitized:
            return

        if original != sanitized:
            self._write({
                "event": "SANITIZED",
                "field": field,
                "original_preview": original[:100],
                "sanitized_preview": sanitized[:100],
            })

    def get_recent_alerts(self, n: int = 50) -> list:
        """ดึง Blocked Events ล่าสุด"""
        if not self.log_path.exists():
            return []

        alerts = []
        with open(self.log_path, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    entry = json.loads(line.strip())
                    if entry.get("event") == "BLOCKED":
                        alerts.append(entry)
                except json.JSONDecodeError:
                    continue

        return alerts[-n:]


# Singleton
_audit = None

def get_audit_logger() -> AuditLogger:
    global _audit
    if _audit is None:
        _audit = AuditLogger()
    return _audit