"""
🖥️ System Tray Icon - ไอคอนใน Taskbar/Menu Bar
ให้ผู้ใช้เห็นตลอดว่าระบบทำงานอยู่
คลิกขวาเพื่อดู Menu
"""

import threading
from typing import Callable, Optional

try:
    import pystray
    from PIL import Image, ImageDraw, ImageFont
    TRAY_AVAILABLE = True
except ImportError:
    TRAY_AVAILABLE = False
    print("[TrayIcon] ⚠️ pystray/Pillow ไม่พร้อม ข้าม Tray Icon")


class TrayIcon:
    """System Tray Icon ที่แสดงสถานะระบบ"""

    def __init__(
        self,
        on_pause_resume: Optional[Callable] = None,
        on_log_water: Optional[Callable] = None,
        on_quit: Optional[Callable] = None,
    ):
        self.on_pause_resume = on_pause_resume
        self.on_log_water = on_log_water
        self.on_quit = on_quit

        self._icon = None
        self._is_paused = False
        self._thread = None
        self._status_text = "กำลังทำงาน..."
        self._cycle_count = 0
        self._next_cycle_min = 0

    def _create_icon_image(self, color: str = "green") -> "Image":
        """สร้าง Icon รูปวงกลมสี"""
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # วงกลมพื้นหลัง
        colors = {
            "green": (76, 175, 80, 255),      # กำลังทำงาน
            "yellow": (255, 193, 7, 255),      # กำลังประชุม
            "red": (244, 67, 54, 255),         # มีปัญหา
            "gray": (158, 158, 158, 255),      # หยุดชั่วคราว
        }
        fill = colors.get(color, colors["green"])
        draw.ellipse([4, 4, 60, 60], fill=fill)

        # ตัวอักษร "G" ตรงกลาง
        try:
            font = ImageFont.truetype("arial.ttf", 30)
        except (OSError, IOError):
            font = ImageFont.load_default()

        draw.text((20, 12), "G", fill=(255, 255, 255, 255), font=font)

        return img

    def _build_menu(self) -> "pystray.Menu":
        """สร้าง Right-click Menu"""
        pause_text = "▶️ เริ่มต่อ" if self._is_paused else "⏸️ หยุดชั่วคราว"

        return pystray.Menu(
            pystray.MenuItem(
                f"🛡️ AI Productivity Guardian",
                None,
                enabled=False,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                f"📊 สถานะ: {self._status_text}",
                None,
                enabled=False,
            ),
            pystray.MenuItem(
                f"🔄 รอบที่: {self._cycle_count}",
                None,
                enabled=False,
            ),
            pystray.MenuItem(
                f"⏳ รอบถัดไป: {self._next_cycle_min} นาที",
                None,
                enabled=False,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "💧 บันทึกดื่มน้ำ (Ctrl+Shift+W)",
                self._on_water_click,
            ),
            pystray.MenuItem(
                pause_text,
                self._on_pause_click,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "❌ ปิดระบบ",
                self._on_quit_click,
            ),
        )

    def _on_water_click(self, icon, item):
        if self.on_log_water:
            self.on_log_water()

    def _on_pause_click(self, icon, item):
        self._is_paused = not self._is_paused
        if self.on_pause_resume:
            self.on_pause_resume(self._is_paused)
        self.update_status(
            "หยุดชั่วคราว" if self._is_paused else "กำลังทำงาน..."
        )

    def _on_quit_click(self, icon, item):
        if self.on_quit:
            self.on_quit()
        self.stop()

    def start(self):
        """เริ่ม Tray Icon ใน Background Thread"""
        if not TRAY_AVAILABLE:
            print("[TrayIcon] ⚠️ ข้าม (ไม่มี pystray)")
            return

        def _run():
            self._icon = pystray.Icon(
                name="ai-guardian",
                icon=self._create_icon_image("green"),
                title="AI Productivity Guardian - กำลังทำงาน",
                menu=self._build_menu(),
            )
            self._icon.run()

        self._thread = threading.Thread(target=_run, daemon=True)
        self._thread.start()
        print("[TrayIcon] ✅ แสดง System Tray Icon แล้ว")

    def stop(self):
        """ปิด Tray Icon"""
        if self._icon:
            self._icon.stop()
        print("[TrayIcon] 🔴 ปิด Tray Icon")

    def update_status(
        self,
        status: str = "",
        cycle: int = 0,
        next_min: int = 0,
        color: str = "green",
    ):
        """อัปเดตสถานะที่แสดงใน Menu"""
        if status:
            self._status_text = status
        if cycle:
            self._cycle_count = cycle
        self._next_cycle_min = next_min

        if not self._icon:
            return

        # อัปเดต Icon สี
        if self._is_paused:
            color = "gray"

        self._icon.icon = self._create_icon_image(color)
        self._icon.title = f"AI Guardian - {self._status_text}"
        self._icon.menu = self._build_menu()

    @property
    def is_paused(self) -> bool:
        return self._is_paused