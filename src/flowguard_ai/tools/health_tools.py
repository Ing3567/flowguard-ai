"""
🛠️ Health Tools
"""

import json
from crewai.tools import tool
from src.flowguard_ai.sensors.sensor_hub import SensorHub
from src.flowguard_ai.security import secure_tool_call
from src.flowguard_ai.security.sanitizer import get_sanitizer

_current_agent_role = "Ergonomics & Health Specialist"


@tool("Get Health State")
def get_health_state(query: str = "health") -> str:
    """
    ดึงข้อมูลสุขภาพปัจจุบัน (posture + hydration) จาก Sensor
    Args:
        query: ใส่ "health" เพื่อดึงข้อมูลสุขภาพ
    Returns:
        JSON string ข้อมูลสุขภาพ
    """
    allowed, reason, _ = secure_tool_call(
        tool_name="Get Health State",
        agent_role=_current_agent_role,
    )
    if not allowed:
        return json.dumps({"error": reason})

    hub = SensorHub.get_instance()
    raw_data = hub.health_snapshot()

    sanitizer = get_sanitizer()
    clean_data = sanitizer.sanitize_json(raw_data)

    return clean_data


@tool("Log Water Intake")
def log_water_intake(confirm: str = "yes") -> str:
    """
    บันทึกว่าผู้ใช้ดื่มน้ำ 1 แก้ว (~250ml)
    Args:
        confirm: ใส่ "yes" เพื่อยืนยันบันทึก
    Returns:
        ผลลัพธ์การบันทึก
    """
    allowed, reason, _ = secure_tool_call(
        tool_name="Log Water Intake",
        agent_role=_current_agent_role,
    )
    if not allowed:
        return f"❌ {reason}"

    hub = SensorHub.get_instance()
    if hub.hydration:
        hub.hydration.log_drink()
        return "✅ บันทึกดื่มน้ำ 1 แก้วเรียบร้อย"
    return "❌ Hydration Sensor ไม่ได้เปิด"