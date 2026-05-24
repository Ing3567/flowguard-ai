"""
🔊 Sound Player - เล่นเสียงเมื่อมี Event สำคัญ
"""

import platform
from pathlib import Path


def play_startup_sound():
    """เสียงตอนเริ่มระบบ"""
    _beep(frequency=800, duration=200)
    _beep(frequency=1000, duration=200)


def play_notification_sound():
    """เสียงตอนส่ง Notification"""
    _beep(frequency=1200, duration=300)


def play_water_logged_sound():
    """เสียงตอนบันทึกดื่มน้ำ"""
    _beep(frequency=600, duration=150)
    _beep(frequency=900, duration=150)


def play_pause_sound():
    """เสียงตอน Pause"""
    _beep(frequency=500, duration=400)


def play_resume_sound():
    """เสียงตอน Resume"""
    _beep(frequency=700, duration=200)
    _beep(frequency=900, duration=200)


def _beep(frequency: int = 800, duration: int = 200):
    """เล่นเสียง Beep ตาม OS"""
    system = platform.system()

    try:
        if system == "Windows":
            import winsound
            winsound.Beep(frequency, duration)

        elif system == "Darwin":  # macOS
            import subprocess
            subprocess.run(
                ["afplay", "/System/Library/Sounds/Tink.aiff"],
                timeout=2,
                capture_output=True,
            )

        elif system == "Linux":
            import subprocess
            # ลอง paplay ก่อน
            try:
                subprocess.run(
                    [
                        "paplay",
                        "/usr/share/sounds/freedesktop/stereo/message.oga",
                    ],
                    timeout=2,
                    capture_output=True,
                )
            except FileNotFoundError:
                # Fallback: terminal bell
                print("\a", end="", flush=True)

    except Exception:
        # Silent fallback
        pass