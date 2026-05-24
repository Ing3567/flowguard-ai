"""
💧 Hydration Sensor - ติดตามการดื่มน้ำ (Timer-based)
"""

import time
import threading
from dataclasses import dataclass
from typing import Optional, List


@dataclass
class HydrationData:
    minutes_since_last_drink: float
    total_drinks_today: int
    estimated_ml: float
    is_dehydration_risk: bool


class HydrationSensor:
    GLASS_ML = 250

    def __init__(self, reminder_minutes: float = 45.0):
        self.reminder_minutes = reminder_minutes
        self._drinks: List[float] = []
        self._session_start = time.time()
        self._lock = threading.Lock()

    def log_drink(self):
        with self._lock:
            self._drinks.append(time.time())
        print(f"[Hydration] 💧 +1 แก้ว (รวม {len(self._drinks)})")

    def read(self) -> HydrationData:
        now = time.time()
        with self._lock:
            total = len(self._drinks)
            last_ts = self._drinks[-1] if self._drinks else None

        if last_ts:
            mins = (now - last_ts) / 60
        else:
            mins = (now - self._session_start) / 60

        return HydrationData(
            minutes_since_last_drink=round(mins, 1),
            total_drinks_today=total,
            estimated_ml=total * self.GLASS_ML,
            is_dehydration_risk=mins >= self.reminder_minutes,
        )

    def reset(self):
        with self._lock:
            self._drinks.clear()
            self._session_start = time.time()