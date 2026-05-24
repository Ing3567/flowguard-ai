"""
🏠 Sensor Hub - ศูนย์รวม Sensor ทั้งหมด
Agent Tools จะเรียกผ่าน Hub นี้เท่านั้น (Abstracted Pattern)
"""

import time
import json
import threading
from typing import Optional

from .posture_sensor import PostureSensor
from .hydration_sensor import HydrationSensor
from .productivity_sensor import ProductivitySensor
from ..utils.config_loader import get_config, get_env


class SensorHub:
    """Singleton-like hub สำหรับ Sensor ทั้งหมด"""

    _instance: Optional["SensorHub"] = None

    def __init__(self):
        cfg = get_config().get("sensors", {})

        # Posture
        p_cfg = cfg.get("posture", {})
        self.posture = PostureSensor(
            camera_index=int(get_env("CAMERA_INDEX", "0")),
            slouch_threshold=p_cfg.get("slouch_threshold_angle", 25),
        ) if p_cfg.get("enabled", True) else None

        # Hydration
        h_cfg = cfg.get("hydration", {})
        self.hydration = HydrationSensor(
            reminder_minutes=h_cfg.get("reminder_interval_minutes", 45),
        ) if h_cfg.get("enabled", True) else None

        # Productivity
        pr_cfg = cfg.get("productivity", {})
        self.productivity = ProductivitySensor(
            kpm_window=pr_cfg.get("kpm_window_seconds", 60),
            flow_kpm_min=pr_cfg.get("flow_kpm_min", 80),
            fatigue_drop=pr_cfg.get("fatigue_drop_percent", 40),
            distraction_apps=pr_cfg.get("distraction_apps"),
        ) if pr_cfg.get("enabled", True) else None

        self._threads = []
        self._running = False

    @classmethod
    def get_instance(cls) -> "SensorHub":
        """ใช้ Singleton pattern เพื่อให้ Tools ทุกตัวเข้าถึง Hub เดียวกัน"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def start(self):
        self._running = True

        if self.posture:
            self.posture.start()
            interval = get_config().get("sensors", {}).get(
                "posture", {}
            ).get("check_interval_seconds", 10)
            t = threading.Thread(
                target=self._loop,
                args=(self.posture, interval),
                daemon=True,
            )
            t.start()
            self._threads.append(t)

        if self.productivity:
            self.productivity.start()
            t = threading.Thread(
                target=self._loop,
                args=(self.productivity, 5),
                daemon=True,
            )
            t.start()
            self._threads.append(t)

        print("[SensorHub] 🚀 เริ่มทำงานทุก Sensor")

    def stop(self):
        self._running = False
        if self.posture:
            self.posture.stop()
        if self.productivity:
            self.productivity.stop()
        for t in self._threads:
            t.join(timeout=3)
        print("[SensorHub] 🔴 หยุดทำงาน")

    def _loop(self, sensor, interval):
        while self._running:
            try:
                sensor.read()
            except Exception as e:
                print(f"[SensorHub] ⚠️ {e}")
            time.sleep(interval)

    # === API สำหรับ CrewAI Tools ===

    def health_snapshot(self) -> str:
        """JSON สำหรับ Health Agent"""
        result = {}

        if self.posture:
            d = self.posture.last
            if d:
                result["posture"] = {
                    "is_slouching": d.is_slouching,
                    "slouch_angle": d.slouch_angle,
                    "consecutive_slouch_minutes": d.consecutive_slouch_minutes,
                    "shoulder_alignment": d.shoulder_alignment,
                    "confidence": d.confidence,
                }
            else:
                result["posture"] = {"status": "no_data_yet"}
        else:
            result["posture"] = {"status": "disabled"}

        if self.hydration:
            d = self.hydration.read()
            result["hydration"] = {
                "minutes_since_last_drink": d.minutes_since_last_drink,
                "total_drinks_today": d.total_drinks_today,
                "estimated_ml": d.estimated_ml,
                "is_dehydration_risk": d.is_dehydration_risk,
            }
        else:
            result["hydration"] = {"status": "disabled"}

        return json.dumps(result, ensure_ascii=False, indent=2)

    def productivity_snapshot(self) -> str:
        """JSON สำหรับ Productivity Agent"""
        if not self.productivity:
            return json.dumps({"status": "disabled"})

        d = self.productivity.read()
        return json.dumps({
            "current_app": d.current_app,
            "kpm": d.kpm,
            "kpm_avg": d.kpm_avg,
            "kpm_trend": d.kpm_trend,
            "is_in_flow": d.is_in_flow,
            "is_fatigued": d.is_fatigued,
            "is_distracted": d.is_distracted,
            "idle_seconds": d.idle_seconds,
        }, ensure_ascii=False, indent=2)