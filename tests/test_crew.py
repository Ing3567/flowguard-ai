"""
🧪 ทดสอบ CrewAI Crew แบบไม่ต้องเปิดกล้อง/คีย์บอร์ด
ใช้ Mock Sensor Data
"""

import os
import json
import pytest

# ตั้ง env ก่อน import
os.environ.setdefault("GEMINI_API_KEY", "test_key")


class TestCrewStructure:
    """ทดสอบว่า Crew ประกอบร่างได้ถูกต้อง"""

    def test_health_tool_returns_json(self):
        """Health tool ต้องคืน JSON ที่ parse ได้"""
        from ..src.flowguard_ai.tools.health_tools import get_health_state
        result = get_health_state.run()
        data = json.loads(result)
        assert "posture" in data
        assert "hydration" in data

    def test_productivity_tool_returns_json(self):
        """Productivity tool ต้องคืน JSON ที่ parse ได้"""
        from ..src.flowguard_ai.tools.productivity_tools import get_productivity_state
        result = get_productivity_state.run()
        data = json.loads(result)
        assert "current_app" in data or "status" in data

    def test_notification_cooldown(self):
        """ทดสอบระบบ Cooldown ของ Notification"""
        from ..src.flowguard_ai.tools.notification_tools import (
            send_break_notification,
            check_notification_status,
            configure,
        )

        # ตั้ง cooldown สั้นเพื่อทดสอบ
        configure(cooldown=0.01, max_per_hour=2)

        # ส่งครั้งแรก - ต้องสำเร็จ
        r1 = send_break_notification.run(message="ทดสอบ 1")
        assert "✅" in r1

        # ส่งครั้งที่สอง - ต้องสำเร็จ
        import time
        time.sleep(1)
        r2 = send_break_notification.run(message="ทดสอบ 2")
        assert "✅" in r2

        # ส่งครั้งที่สาม - ต้องถูกบล็อก (เกิน max)
        time.sleep(1)
        r3 = send_break_notification.run(message="ทดสอบ 3")
        assert "❌" in r3

    def test_notification_status_json(self):
        """Check Notification Status ต้องคืน JSON"""
        from ..src.flowguard_ai.tools.notification_tools import check_notification_status
        result = check_notification_status.run()
        data = json.loads(result)
        assert "can_send" in data
        assert "max_per_hour" in data


class TestSensorHub:
    """ทดสอบ Sensor Hub"""

    def test_singleton(self):
        """Hub ต้องเป็น Singleton"""
        from ..src.flowguard_ai.sensors.sensor_hub import SensorHub
        h1 = SensorHub.get_instance()
        h2 = SensorHub.get_instance()
        assert h1 is h2

    def test_health_snapshot_format(self):
        """Health snapshot ต้องเป็น valid JSON"""
        from ..src.flowguard_ai.sensors.sensor_hub import SensorHub
        hub = SensorHub.get_instance()
        result = hub.health_snapshot()
        data = json.loads(result)
        assert isinstance(data, dict)

    def test_productivity_snapshot_format(self):
        """Productivity snapshot ต้องเป็น valid JSON"""
        from ..src.flowguard_ai.sensors.sensor_hub import SensorHub
        hub = SensorHub.get_instance()
        result = hub.productivity_snapshot()
        data = json.loads(result)
        assert isinstance(data, dict)