"""
🔐 Security Module
ให้เรียกใช้ผ่าน secure_tool_wrapper
"""

from .sanitizer import get_sanitizer
from .rate_limiter import get_rate_limiter
from .tool_guard import get_tool_guard
from .audit_log import get_audit_logger


def secure_tool_call(
    tool_name: str,
    agent_role: str,
    input_data: str = "",
) -> tuple:
    """
    ★ Security Pipeline ★
    ตรวจสอบทุกขั้นตอนก่อนอนุญาตให้เรียก Tool
    
    Flow:
    1. Sanitize Input (ล้าง Prompt Injection)
    2. Check Permission (Agent มีสิทธิ์ไหม)
    3. Check Rate Limit (เรียกถี่เกินไหม)
    4. Log ทุกอย่าง
    
    Returns:
        (allowed: bool, reason: str, sanitized_input: str)
    """
    sanitizer = get_sanitizer()
    guard = get_tool_guard()
    limiter = get_rate_limiter()
    audit = get_audit_logger()

    # ขั้น 1: Sanitize Input
    is_safe, injection_match = sanitizer.check_injection(input_data)
    if not is_safe:
        audit.log_blocked(
            event_type="PROMPT_INJECTION",
            details=f"Matched pattern: '{injection_match}'",
            agent_role=agent_role,
            tool_name=tool_name,
        )
        return False, f"🚫 Blocked: Prompt injection detected", ""

    sanitized = sanitizer.sanitize_string(input_data)

    # ขั้น 2: Check Permission
    perm_ok, perm_reason = guard.check_permission(agent_role, tool_name)
    if not perm_ok:
        audit.log_blocked(
            event_type="PERMISSION_DENIED",
            details=perm_reason,
            agent_role=agent_role,
            tool_name=tool_name,
        )
        return False, f"🚫 {perm_reason}", ""

    # ขั้น 3: Check Rate Limit
    rate_ok, rate_reason = limiter.check(tool_name)
    if not rate_ok:
        audit.log_blocked(
            event_type="RATE_LIMITED",
            details=rate_reason,
            agent_role=agent_role,
            tool_name=tool_name,
        )
        return False, f"🚫 {rate_reason}", ""

    # ผ่านทุกด่าน → บันทึก
    limiter.record(tool_name)
    audit.log_tool_call(
        tool_name=tool_name,
        agent_role=agent_role,
        allowed=True,
        reason="All checks passed",
        input_data=sanitized,
    )

    return True, "OK", sanitized