"""
🛠️ Productivity Tools
"""

import json
from crewai.tools import tool
from src.flowguard_ai.sensors.sensor_hub import SensorHub
from src.flowguard_ai.security import secure_tool_call
from src.flowguard_ai.security.sanitizer import get_sanitizer

_current_agent_role = "Productivity & Flow State Analyst"


@tool("Get Productivity State")
def get_productivity_state(query: str = "productivity") -> str:
    """
    ดึงข้อมูลการทำงานปัจจุบัน (KPM, App, Flow State) จาก Sensor
    Args:
        query: ใส่ "productivity" เพื่อดึงข้อมูลการทำงาน
    Returns:
        JSON string ข้อมูลการทำงาน
    """
    allowed, reason, _ = secure_tool_call(
        tool_name="Get Productivity State",
        agent_role=_current_agent_role,
    )
    if not allowed:
        return json.dumps({"error": reason})

    hub = SensorHub.get_instance()
    raw_data = hub.productivity_snapshot()

    sanitizer = get_sanitizer()
    clean_data = sanitizer.sanitize_json(raw_data)

    return clean_data