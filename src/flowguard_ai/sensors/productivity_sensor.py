"""
⌨️ Productivity Sensor - วัด KPM + ตรวจ Active App
"""

import time
import platform
import threading
from collections import deque
from dataclasses import dataclass
from typing import Optional, List, Deque

import psutil

try:
    from pynput import keyboard
    PYNPUT_OK = True
except ImportError:
    PYNPUT_OK = False


@dataclass
class ProductivityData:
    current_app: str
    kpm: float
    kpm_avg: float
    kpm_trend: str           # increasing | stable | decreasing
    is_in_flow: bool
    is_fatigued: bool
    is_distracted: bool
    idle_seconds: float


class ProductivitySensor:

    def __init__(
        self,
        kpm_window: int = 60,
        flow_kpm_min: float = 80,
        fatigue_drop: float = 40,
        distraction_apps: Optional[List[str]] = None,
    ):
        self.kpm_window = kpm_window
        self.flow_kpm_min = flow_kpm_min
        self.fatigue_drop = fatigue_drop
        self.distraction_apps = [
            a.lower() for a in (distraction_apps or [])
        ]

        self._keystrokes: Deque[float] = deque()
        self._all_kpm: List[float] = []
        self._kpm_hist: Deque[float] = deque(maxlen=10)
        self._last_key_time: Optional[float] = None
        self._lock = threading.Lock()
        self._listener = None

    def start(self):
        if not PYNPUT_OK:
            print("[Productivity] ⚠️ pynput ไม่พร้อม ใช้โหมดจำลอง")
            return

        self._listener = keyboard.Listener(on_press=self._on_press)
        self._listener.daemon = True
        self._listener.start()
        print("[Productivity] ⌨️ เริ่มฟัง Keyboard")

    def stop(self):
        if self._listener:
            self._listener.stop()

    def _on_press(self, key):
        now = time.time()
        with self._lock:
            self._keystrokes.append(now)
            self._last_key_time = now

    def _calc_kpm(self) -> float:
        now = time.time()
        cutoff = now - self.kpm_window
        with self._lock:
            # ใส่ [0] เพื่อดึง timestamp ตัวแรกออกมาเทียบ
            while self._keystrokes and self._keystrokes[0] < cutoff: 
                self._keystrokes.popleft()
            count = len(self._keystrokes)
        return round((count / self.kpm_window) * 60, 2)

    def _get_trend(self) -> str:
        if len(self._kpm_hist) < 3:
            return "stable"
        vals = list(self._kpm_hist)
        mid = len(vals) // 2
        first = sum(vals[:mid]) / max(mid, 1)
        second = sum(vals[mid:]) / max(len(vals) - mid, 1)
        if first == 0:
            return "stable"
        pct = ((second - first) / first) * 100
        if pct > 15:
            return "increasing"
        elif pct < -15:
            return "decreasing"
        return "stable"

    def _active_window(self) -> str:
        system = platform.system()
        try:
            if system == "Windows":
                import ctypes
                u32 = ctypes.windll.user32
                hwnd = u32.GetForegroundWindow()
                ln = u32.GetWindowTextLengthW(hwnd)
                buf = ctypes.create_unicode_buffer(ln + 1)
                u32.GetWindowTextW(hwnd, buf, ln + 1)
                return buf.value or "Unknown"

            elif system == "Darwin":
                import subprocess
                r = subprocess.run(
                    ["osascript", "-e",
                     'tell application "System Events" to get name of '
                     'first application process whose frontmost is true'],
                    capture_output=True, text=True, timeout=2,
                )
                return r.stdout.strip() or "Unknown"

            elif system == "Linux":
                import subprocess
                r = subprocess.run(
                    ["xdotool", "getactivewindow", "getwindowpid"],
                    capture_output=True, text=True, timeout=2,
                )
                pid = int(r.stdout.strip())
                return psutil.Process(pid).name()
        except Exception:
            pass
        return "Unknown"

    def read(self) -> ProductivityData:
        now = time.time()
        kpm = self._calc_kpm()
        self._kpm_hist.append(kpm)
        self._all_kpm.append(kpm)

        avg = sum(self._all_kpm) / len(self._all_kpm) if self._all_kpm else 0
        trend = self._get_trend()
        app = self._active_window()
        app_lower = app.lower()

        distracted = any(d in app_lower for d in self.distraction_apps)
        in_flow = kpm >= self.flow_kpm_min and not distracted and trend != "decreasing"

        fatigued = False
        if avg > 0 and len(self._all_kpm) > 5:
            drop = ((avg - kpm) / avg) * 100
            fatigued = drop >= self.fatigue_drop

        with self._lock:
            lk = self._last_key_time
        idle = (now - lk) if lk else 0.0

        return ProductivityData(
            current_app=app,
            kpm=kpm,
            kpm_avg=round(avg, 2),
            kpm_trend=trend,
            is_in_flow=in_flow,
            is_fatigued=fatigued,
            is_distracted=distracted,
            idle_seconds=round(idle, 1),
        )