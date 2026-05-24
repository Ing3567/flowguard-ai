"""
🧪 ทดสอบ Sensors แบบ Unit Test
"""

import time
import pytest

from src.flowguard_ai.sensors.hydration_sensor import HydrationSensor


class TestHydrationSensor:

    def test_initial_state(self):
        from src.flowguard_ai.sensors.hydration_sensor import HydrationSensor
        sensor = HydrationSensor(reminder_minutes=1)
        data = sensor.read()

        assert data.total_drinks_today == 0
        assert data.estimated_ml == 0

    def test_log_drink(self):
        from src.flowguard_ai.sensors.hydration_sensor import HydrationSensor
        sensor = HydrationSensor(reminder_minutes=1)
        sensor.log_drink()
        sensor.log_drink()
        data = sensor.read()

        assert data.total_drinks_today == 2
        assert data.estimated_ml == 500

    def test_dehydration_risk(self):
        from src.flowguard_ai.sensors.hydration_sensor import HydrationSensor
        # reminder = 0.01 นาที = 0.6 วินาที (เพื่อทดสอบ)
        sensor = HydrationSensor(reminder_minutes=0.01)
        time.sleep(1)
        data = sensor.read()

        assert data.is_dehydration_risk is True

    def test_reset(self):
        from src.flowguard_ai.sensors.hydration_sensor import HydrationSensor
        sensor = HydrationSensor()
        sensor.log_drink()
        sensor.log_drink()
        sensor.reset()
        data = sensor.read()

        assert data.total_drinks_today == 0


class TestProductivitySensor:

    def test_initial_read(self):
        from src.flowguard_ai.sensors.productivity_sensor import ProductivitySensor
        sensor = ProductivitySensor()
        data = sensor.read()

        assert data.kpm == 0.0  # ยังไม่มีคนพิมพ์
        assert data.kpm_trend == "stable"

    def test_flow_requires_kpm(self):
        from src.flowguard_ai.sensors.productivity_sensor import ProductivitySensor
        sensor = ProductivitySensor(flow_kpm_min=80)
        data = sensor.read()

        # KPM = 0 ไม่ควร Flow
        assert data.is_in_flow is False