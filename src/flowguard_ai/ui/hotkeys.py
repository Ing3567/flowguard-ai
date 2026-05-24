"""
⌨️ Global Hotkeys - ให้ผู้ใช้ควบคุมระบบด้วยคีย์ลัด
"""

import threading
from typing import Callable, Optional

try:
    from pynput import keyboard
    HOTKEY_AVAILABLE = True
except ImportError:
    HOTKEY_AVAILABLE = False


class HotkeyManager:
    """จัดการ Global Hotkeys"""

    def __init__(
        self,
        on_log_water: Optional[Callable] = None,
        on_pause_resume: Optional[Callable] = None,
        on_quit: Optional[Callable] = None,
    ):
        self.on_log_water = on_log_water
        self.on_pause_resume = on_pause_resume
        self.on_quit = on_quit

        self._listener = None
        self._current_keys = set()

    def start(self):
        """เริ่มฟัง Hotkeys"""
        if not HOTKEY_AVAILABLE:
            print("[Hotkeys] ⚠️ pynput ไม่พร้อม ข้าม Hotkeys")
            return

        self._listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=self._on_release,
        )
        self._listener.daemon = True
        self._listener.start()

        print("[Hotkeys] ⌨️ Hotkeys พร้อมใช้:")
        print("  Ctrl+Shift+W = บันทึกดื่มน้ำ 💧")
        print("  Ctrl+Shift+P = หยุดชั่วคราว/เริ่มต่อ ⏸️")
        print("  Ctrl+Shift+Q = ปิดระบบ ❌")

    def stop(self):
        if self._listener:
            self._listener.stop()

    def _on_press(self, key):
        """เมื่อกดปุ่ม"""
        self._current_keys.add(self._normalize(key))
        self._check_combos()

    def _on_release(self, key):
        """เมื่อปล่อยปุ่ม"""
        normalized = self._normalize(key)
        self._current_keys.discard(normalized)

    def _normalize(self, key) -> str:
        """แปลง Key เป็น String"""
        if isinstance(key, keyboard.Key):
            return key.name  # "ctrl_l", "shift", etc.
        elif hasattr(key, "char") and key.char:
            return key.char.lower()
        return str(key)

    def _check_combos(self):
        """ตรวจสอบ Key Combinations"""
        keys = self._current_keys

        has_ctrl = "ctrl_l" in keys or "ctrl_r" in keys
        has_shift = "shift" in keys or "shift_r" in keys

        if has_ctrl and has_shift:
            # Ctrl+Shift+W = ดื่มน้ำ
            if "w" in keys:
                self._current_keys.clear()
                if self.on_log_water:
                    threading.Thread(
                        target=self.on_log_water,
                        daemon=True,
                    ).start()

            # Ctrl+Shift+P = Pause/Resume
            elif "p" in keys:
                self._current_keys.clear()
                if self.on_pause_resume:
                    threading.Thread(
                        target=self.on_pause_resume,
                        daemon=True,
                    ).start()

            # Ctrl+Shift+Q = Quit
            elif "q" in keys:
                self._current_keys.clear()
                if self.on_quit:
                    threading.Thread(
                        target=self.on_quit,
                        daemon=True,
                    ).start()