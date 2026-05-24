"""
🏁 Main
"""

# ★★★ PATCH ก่อนทุกอย่าง (บรรทัดแรกสุด) ★★★
import os
os.environ["LITELLM_DROP_PARAMS"] = "true"

from src.flowguard_ai.llm.patch_litellm import apply as patch_litellm
patch_litellm()

# import ที่เหลือ
import sys
import time
from datetime import datetime

from rich.console import Console

from src.flowguard_ai.utils.config_loader import get_config
from src.flowguard_ai.sensors.sensor_hub import SensorHub
from src.flowguard_ai.crew.guardian_crew import GuardianCrew
from src.flowguard_ai.callbacks.logging_callback import CycleLogger
from src.flowguard_ai.security.audit_log import get_audit_logger
from src.flowguard_ai.ui.startup_notice import (
    notify_system_start,
    notify_system_stop,
    notify_system_pause,
    notify_system_resume,
    notify_privacy_info,
)
from src.flowguard_ai.ui.tray_icon import TrayIcon
from src.flowguard_ai.ui.live_display import LiveDisplay
from src.flowguard_ai.ui.hotkeys import HotkeyManager
from src.flowguard_ai.ui.sound_player import (
    play_startup_sound,
    play_water_logged_sound,
    play_pause_sound,
    play_resume_sound,
)

console = Console()


class GuardianApp:
    """
    แอปหลักที่ประกอบทุกชิ้นส่วน
    ผู้ใช้จะรู้ตัวตลอดเวลาผ่าน:
    1. System Tray Icon (Taskbar)
    2. Terminal Live Display
    3. Desktop Notifications
    4. Sound Effects
    5. Global Hotkeys
    """

    def __init__(self):
        self.config = get_config()
        self._is_paused = False
        self._is_running = True
        self._notification_count = 0

        # Components
        self.hub: SensorHub = None
        self.crew: GuardianCrew = None
        self.logger: CycleLogger = None
        self.display = LiveDisplay()
        self.tray: TrayIcon = None
        self.hotkeys: HotkeyManager = None

    # ================================
    # Hotkey / Tray Callbacks
    # ================================

    def _on_log_water(self):
        """Callback: ผู้ใช้กด Ctrl+Shift+W"""
        if self.hub and self.hub.hydration:
            self.hub.hydration.log_drink()
            play_water_logged_sound()
            self.display.update_sensors(
                hydration="💧 เพิ่งดื่มน้ำ! ✅"
            )
            console.print(
                "[bright_blue]💧 บันทึกดื่มน้ำแล้ว![/bright_blue]"
            )

    def _on_pause_resume(self, is_paused: bool = None):
        """Callback: ผู้ใช้กด Ctrl+Shift+P"""
        if is_paused is None:
            self._is_paused = not self._is_paused
        else:
            self._is_paused = is_paused

        if self._is_paused:
            play_pause_sound()
            notify_system_pause()
            self.display.set_paused(True)
            self.display.show_paused()
            if self.tray:
                self.tray.update_status(
                    status="หยุดชั่วคราว",
                    color="gray",
                )
        else:
            play_resume_sound()
            notify_system_resume()
            self.display.set_paused(False)
            self.display.show_resumed()
            if self.tray:
                self.tray.update_status(
                    status="กำลังทำงาน...",
                    color="green",
                )

    def _on_quit(self):
        """Callback: ผู้ใช้กด Ctrl+Shift+Q"""
        console.print("[yellow]⚡ กำลังปิดระบบ...[/yellow]")
        self._is_running = False

    # ================================
    # Setup
    # ================================

    def setup(self):
        """ตั้งค่าทุกอย่าง"""

        # 1. แสดงหน้าจอต้อนรับ
        self.display.show_welcome()

        # 2. Privacy Notice (แจ้งผู้ใช้ว่าเก็บอะไร)
        notify_privacy_info()
        time.sleep(2)

        # 3. Sensors
        console.print("[cyan]📡 กำลังเริ่ม Sensors...[/cyan]")
        self.hub = SensorHub.get_instance()
        self.hub.start()

        self.display.update_sensors(
            posture="🟢 พร้อม" if self.hub.posture else "❌ ปิด",
            hydration="🟢 พร้อม" if self.hub.hydration else "❌ ปิด",
            productivity="🟢 พร้อม" if self.hub.productivity else "❌ ปิด",
        )

        # 4. CrewAI
        console.print(
            "[cyan]🤖 สร้าง Agent Crew "
            "(Manager=Gemini, Workers=Groq)...[/cyan]"
        )
        try:
            self.crew = GuardianCrew()
        except ValueError as e:
            console.print(f"[red]{e}[/red]")
            self.hub.stop()
            sys.exit(1)

        # 5. Logger
        log_cfg = self.config.get("logging", {})
        self.logger = CycleLogger(
            log_cfg.get("file", "logs/session_log.jsonl")
        )

        # 6. ★ System Tray Icon ★
        self.tray = TrayIcon(
            on_pause_resume=lambda paused: self._on_pause_resume(paused),
            on_log_water=self._on_log_water,
            on_quit=self._on_quit,
        )
        self.tray.start()

        # 7. ★ Global Hotkeys ★
        self.hotkeys = HotkeyManager(
            on_log_water=self._on_log_water,
            on_pause_resume=self._on_pause_resume,
            on_quit=self._on_quit,
        )
        self.hotkeys.start()

        # 8. Warmup
        warmup = self.config.get("cycle", {}).get(
            "sensor_warmup_seconds", 5
        )
        console.print(f"[dim]⏳ Sensor warmup {warmup}s...[/dim]")
        time.sleep(warmup)

        # 9. ★ แจ้งเตือนเริ่มระบบ ★
        play_startup_sound()
        notify_system_start()

        console.print(
            "[bright_green]"
            "✅ ระบบพร้อม! ดูแลสุขภาพให้คุณแล้ว"
            "[/bright_green]\n"
        )

        # แสดง Status ครั้งแรก
        self.display.print_status()

    # ================================
    # Main Loop
    # ================================

    def run_cycle(self, cycle: int) -> dict:
        """รัน 1 รอบ Team Discussion"""

        # อัปเดตสถานะ
        self.display.update_cycle(cycle)
        if self.tray:
            self.tray.update_status(
                status="🤝 กำลังประชุม...",
                cycle=cycle,
                color="yellow",
            )
        self.display.show_meeting_start(cycle)

        start = time.time()

        try:
            # ★ CrewAI kickoff ★
            result = self.crew.run()
            duration = time.time() - start

            # แสดงผล
            self.display.show_meeting_result(result, duration)

            # อัปเดต Display
            tasks = result.get("tasks_output", [])
            for t in tasks:
                role = t.get("agent", "")
                output = t.get("output", "")[:100]
                if "Health" in role:
                    self.display.update_results(health=output)
                elif "Productivity" in role or "Flow" in role:
                    self.display.update_results(productivity=output)

            self.display.update_results(
                decision=result.get("final_output", "")[:100]
            )

            # นับ Notification
            final = result.get("final_output", "")
            if "SEND_NOTIFICATION" in final or "ส่งสำเร็จ" in final:
                self._notification_count += 1
                self.display.update_notification_count(
                    self._notification_count
                )

            # Log
            self.logger.log(cycle, result, duration)

            # Tray กลับเป็นสีเขียว
            if self.tray:
                self.tray.update_status(
                    status="กำลังทำงาน...",
                    cycle=cycle,
                    color="green",
                )

            # Security Summary
            audit = get_audit_logger()
            alerts = audit.get_recent_alerts(3)
            if alerts:
                console.print(
                    f"[red]🔒 Security Alerts: "
                    f"{len(alerts)} recent[/red]"
                )
        # ★★★ เพิ่มตรงนี้ ★★★
            # แสดงว่าใช้ Fallback หรือเปล่า

            if result.get("fallback_used"):
                console.print(
                    f"[yellow]⚠️ ใช้ Fallback LLM "
                    f"(Attempt #{result.get('attempt', '?')})"
                    f"[/yellow]"
                )

            # แสดง LLM Stats
            stats = self.crew.get_llm_stats()
            if any(
                s.get("total_fallbacks", 0) > 0
                for s in stats.values()
            ):
                console.print("[dim]📊 LLM Provider Stats:[/dim]")
                for name, s in stats.items():
                    emoji = "🟢" if s["healthy"] else "🔴"
                    console.print(
                        f"[dim]  {emoji} {name}: "
                        f"calls={s['total_calls']} "
                        f"errors={s['total_errors']} "
                        f"fallbacks={s['total_fallbacks']}"
                        f"[/dim]"
                    )

            return result

        except Exception as e:
            duration = time.time() - start
            err = f"❌ Error: {e}"
            console.print(f"[red]{err}[/red]")

            if self.config.get("system", {}).get("debug"):
                import traceback
                traceback.print_exc()

            self.logger.log(
                cycle,
                {"final_output": err, "tasks_output": []},
                duration,
            )

            if self.tray:
                self.tray.update_status(
                    status="⚠️ Error",
                    color="red",
                )

            return {"final_output": err}

    def run(self):
        """Main Loop"""
        self.setup()

        cycle_cfg = self.config.get("cycle", {})
        interval_min = cycle_cfg.get("interval_minutes", 5)
        interval_sec = interval_min * 60
        max_cycles = cycle_cfg.get("max_per_session", 96)

        try:
            for cycle in range(1, max_cycles + 1):
                # ★ เช็คว่า Pause อยู่ไหม ★
                while self._is_paused and self._is_running:
                    time.sleep(1)

                if not self._is_running:
                    break

                # รัน Cycle
                self.run_cycle(cycle)

                if not self._is_running:
                    break

                # ★ Countdown ก่อนรอบถัดไป ★
                if cycle < max_cycles:
                    self.display.show_countdown(interval_min)

                    if self.tray:
                        self.tray.update_status(
                            next_min=interval_min,
                        )

                    # แสดง Status ทุกรอบ
                    self.display.print_status()

                    # รอ (แต่เช็ค Pause/Quit ทุกวินาที)
                    for _ in range(interval_sec):
                        if not self._is_running:
                            break
                        while self._is_paused and self._is_running:
                            time.sleep(1)
                        time.sleep(1)

        except KeyboardInterrupt:
            console.print("\n[yellow]⚡ หยุดโดยผู้ใช้[/yellow]")

        finally:
            self.shutdown()

    def shutdown(self):
        """ปิดระบบทั้งหมด"""
        console.print("[cyan]🔄 กำลังปิดระบบ...[/cyan]")

        if self.hotkeys:
            self.hotkeys.stop()
        if self.tray:
            self.tray.stop()
        if self.hub:
            self.hub.stop()

        # ★ แจ้งผู้ใช้ว่าปิดแล้ว ★
        notify_system_stop()

        # Security Summary ตอนปิด
        audit = get_audit_logger()
        alerts = audit.get_recent_alerts(5)
        if alerts:
            console.print(
                f"[dim]🔒 Security Events วันนี้: "
                f"{len(alerts)}[/dim]"
            )

        console.print(
            "[bright_green]"
            "👋 ระบบปิดเรียบร้อย ดูแลสุขภาพด้วยนะ!"
            "[/bright_green]"
        )


def main():
    app = GuardianApp()
    app.run()


if __name__ == "__main__":
    main()