"""
⏱️ Rate Limiter - จำกัดความถี่ในการเรียก Tool
ป้องกัน LLM วนลูปเรียก Tool ไม่หยุด
"""

import time
from collections import defaultdict
from typing import Tuple
from ..utils.config_loader import get_config


class RateLimiter:
    """จำกัดความถี่เรียก Tool แต่ละตัว"""

    def __init__(self):
        config = get_config()
        sec_cfg = config.get("security", {}).get("rate_limiter", {})

        self.enabled = sec_cfg.get("enabled", True)

        # Config ต่อ Tool
        self.limits = {
            "Send Break Notification": sec_cfg.get("notification", {
                "max_per_minute": 1,
                "max_per_hour": 4,
                "cooldown_seconds": 600,
            }),
            "Get Health State": sec_cfg.get("health_tool", {
                "max_per_minute": 5,
                "max_per_hour": 60,
            }),
            "Get Productivity State": sec_cfg.get("productivity_tool", {
                "max_per_minute": 5,
                "max_per_hour": 60,
            }),
        }

        # Default สำหรับ Tool ที่ไม่ได้ Config
        self.default_limits = {
            "max_per_minute": 10,
            "max_per_hour": 100,
            "cooldown_seconds": 0,
        }

        # Tracking: tool_name → list of timestamps
        self._calls: dict[str, list[float]] = defaultdict(list)
        self._last_call: dict[str, float] = {}

    def _get_limits(self, tool_name: str) -> dict:
        """ดึง Config ของ Tool"""
        return self.limits.get(tool_name, self.default_limits)

    def _clean_old(self, tool_name: str):
        """ลบ Record เก่าเกิน 1 ชั่วโมง"""
        cutoff = time.time() - 3600
        self._calls[tool_name] = [
            t for t in self._calls[tool_name] if t > cutoff
        ]

    def check(self, tool_name: str) -> Tuple[bool, str]:
        """
        ตรวจสอบว่าเรียก Tool ได้หรือไม่
        
        Returns:
            (allowed, reason)
        """
        if not self.enabled:
            return True, "OK"

        now = time.time()
        limits = self._get_limits(tool_name)
        self._clean_old(tool_name)

        # เช็ค Cooldown
        cooldown = limits.get("cooldown_seconds", 0)
        if cooldown > 0:
            last = self._last_call.get(tool_name, 0)
            if now - last < cooldown:
                remain = cooldown - (now - last)
                return False, (
                    f"Cooldown: รออีก {remain:.0f} วินาที "
                    f"({remain/60:.1f} นาที)"
                )

        # เช็ค Rate ต่อนาที
        max_min = limits.get("max_per_minute", 10)
        minute_ago = now - 60
        calls_this_min = sum(
            1 for t in self._calls[tool_name] if t > minute_ago
        )
        if calls_this_min >= max_min:
            return False, (
                f"Rate limit: เรียกครบ {max_min} ครั้ง/นาทีแล้ว"
            )

        # เช็ค Rate ต่อชั่วโมง
        max_hour = limits.get("max_per_hour", 100)
        calls_this_hour = len(self._calls[tool_name])
        if calls_this_hour >= max_hour:
            return False, (
                f"Rate limit: เรียกครบ {max_hour} ครั้ง/ชม.แล้ว"
            )

        return True, "OK"

    def record(self, tool_name: str):
        """บันทึกว่าเรียก Tool 1 ครั้ง"""
        now = time.time()
        self._calls[tool_name].append(now)
        self._last_call[tool_name] = now

    def get_stats(self, tool_name: str) -> dict:
        """ดูสถิติการเรียก Tool"""
        now = time.time()
        self._clean_old(tool_name)

        minute_ago = now - 60
        calls_this_min = sum(
            1 for t in self._calls[tool_name] if t > minute_ago
        )

        return {
            "tool": tool_name,
            "calls_this_minute": calls_this_min,
            "calls_this_hour": len(self._calls[tool_name]),
            "last_call_seconds_ago": (
                round(now - self._last_call[tool_name], 1)
                if tool_name in self._last_call
                else None
            ),
        }


# Singleton
_limiter = None

def get_rate_limiter() -> RateLimiter:
    global _limiter
    if _limiter is None:
        _limiter = RateLimiter()
    return _limiter