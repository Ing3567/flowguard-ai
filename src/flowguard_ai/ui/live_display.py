"""
📺 Live Display - แสดงสถานะ Real-time ใน Terminal
ใช้ Rich Library สร้าง Live Dashboard
"""

import time
from datetime import datetime, timedelta
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.live import Live
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()


class LiveDisplay:
    """Terminal Dashboard แสดงสถานะ Real-time"""

    def __init__(self):
        self._is_paused = False
        self._cycle_count = 0
        self._next_cycle_time: Optional[datetime] = None
        self._last_health = "รอข้อมูล..."
        self._last_productivity = "รอข้อมูล..."
        self._last_decision = "ยังไม่มี"
        self._total_notifications = 0
        self._manager_provider = ""
        self._worker_provider = ""
        self._sensor_status = {
            "posture": "⏳",
            "hydration": "⏳",
            "productivity": "⏳",
        }

    def show_welcome(self):
        """แสดงหน้าจอต้อนรับ"""
        console.print()
        console.print(
            Panel(
                "[bold bright_cyan]"
                "🛡️ AI Productivity Guardian\n"
                "[/bold bright_cyan]"
                "[dim]ระบบกำลังดูแลสุขภาพและประสิทธิภาพการทำงานของคุณ[/dim]\n"
                "\n"
                "[bright_green]📷 ตรวจท่าทางนั่ง[/bright_green]  "
                "[bright_blue]💧 ติดตามการดื่มน้ำ[/bright_blue]  "
                "[bright_yellow]⌨️ วิเคราะห์ Flow State[/bright_yellow]\n"
                "\n"
                "[dim]Hotkeys:[/dim]\n"
                "  [cyan]Ctrl+Shift+W[/cyan]  บันทึกดื่มน้ำ\n"
                "  [cyan]Ctrl+Shift+P[/cyan]  หยุดชั่วคราว/เริ่มต่อ\n"
                "  [cyan]Ctrl+Shift+Q[/cyan]  ปิดระบบ\n"
                "\n"
                "[dim]🔒 ข้อมูลทุกอย่างประมวลผลใน Local เท่านั้น[/dim]",
                border_style="bright_blue",
                title="Welcome",
                subtitle="กด Ctrl+C เพื่อหยุด",
            )
        )
        console.print()

    def build_status_table(self) -> Table:
        """สร้างตาราง Status"""
        table = Table(
            show_header=True,
            header_style="bold cyan",
            border_style="dim",
            title="📊 System Status",
            title_style="bold",
        )

        table.add_column("항목", style="bright_white", width=20)
        table.add_column("สถานะ", style="white", width=50)

        # ระบบ
        status_emoji = "⏸️ หยุดชั่วคราว" if self._is_paused else "🟢 กำลังทำงาน"
        table.add_row("ระบบ", status_emoji)

        # Cycle
        table.add_row("รอบที่", str(self._cycle_count))

        # Countdown
        if self._next_cycle_time and not self._is_paused:
            remaining = self._next_cycle_time - datetime.now()
            if remaining.total_seconds() > 0:
                mins = int(remaining.total_seconds() // 60)
                secs = int(remaining.total_seconds() % 60)
                table.add_row(
                    "รอบถัดไป",
                    f"⏳ {mins} นาที {secs} วินาที",
                )
            else:
                table.add_row("รอบถัดไป", "🔄 กำลังประชุม...")
        else:
            table.add_row("รอบถัดไป", "—")

        # Sensors
        table.add_row("", "")
        table.add_row(
            "📷 Posture Sensor",
            self._sensor_status["posture"],
        )
        table.add_row(
            "💧 Hydration Sensor",
            self._sensor_status["hydration"],
        )
        table.add_row(
            "⌨️ Productivity Sensor",
            self._sensor_status["productivity"],
        )

        # แจ้งเตือน
        table.add_row("", "")
        table.add_row(
            "🔔 แจ้งเตือนวันนี้",
            f"{self._total_notifications} ครั้ง",
        )
        # ★★★ เพิ่มตรงนี้ ★★★
        table.add_row("", "")
        table.add_row(
            "🧠 Manager LLM",
            self._manager_provider or "กำลังเชื่อมต่อ...",
        )
        table.add_row(
            "⚡ Worker LLM",
            self._worker_provider or "กำลังเชื่อมต่อ...",
        )

        return table

    def build_latest_panel(self) -> Panel:
        """สร้าง Panel แสดงผลล่าสุด"""
        text = (
            f"[bright_green]🧑‍⚕️ Health:[/bright_green] "
            f"{self._last_health}\n\n"
            f"[bright_cyan]📈 Productivity:[/bright_cyan] "
            f"{self._last_productivity}\n\n"
            f"[bright_yellow]👔 Decision:[/bright_yellow] "
            f"{self._last_decision}"
        )

        return Panel(
            text,
            title="📋 ผลการประชุมล่าสุด",
            border_style="bright_yellow",
        )

    def print_status(self):
        """พิมพ์ Status 1 ครั้ง (ไม่ใช่ Live)"""
        console.print(self.build_status_table())
        console.print(self.build_latest_panel())
        console.print()

    def update_sensors(
        self,
        posture: str = "",
        hydration: str = "",
        productivity: str = "",
    ):
        """อัปเดตสถานะ Sensor"""
        if posture:
            self._sensor_status["posture"] = posture
        if hydration:
            self._sensor_status["hydration"] = hydration
        if productivity:
            self._sensor_status["productivity"] = productivity

    def update_cycle(
        self,
        cycle: int,
        next_cycle_time: Optional[datetime] = None,
    ):
        """อัปเดตรอบ"""
        self._cycle_count = cycle
        self._next_cycle_time = next_cycle_time

    def update_results(
        self,
        health: str = "",
        productivity: str = "",
        decision: str = "",
    ):
        """อัปเดตผลลัพธ์"""
        if health:
            self._last_health = health[:100]
        if productivity:
            self._last_productivity = productivity[:100]
        if decision:
            self._last_decision = decision[:100]

    def update_notification_count(self, count: int):
        self._total_notifications = count

    def set_paused(self, paused: bool):
        self._is_paused = paused

    def show_meeting_start(self, cycle: int):
        """แสดงว่ากำลังเริ่มประชุม"""
        console.print(
            f"\n[bright_magenta]{'━'*20} "
            f"🤝 Team Meeting #{cycle} "
            f"@ {datetime.now().strftime('%H:%M:%S')} "
            f"{'━'*20}[/bright_magenta]"
        )

    def show_meeting_result(self, result: dict, duration: float):
        """แสดงผลการประชุม"""
        # แสดง Output แต่ละ Agent
        tasks = result.get("tasks_output", [])
        for i, task_info in enumerate(tasks, 1):
            role = task_info.get("agent", "Unknown")
            output = task_info.get("output", "N/A")

            if "Health" in role:
                style, icon, llm = "bright_green", "🧑‍⚕️", "[Groq]"
            elif "Productivity" in role or "Flow" in role:
                style, icon, llm = "bright_cyan", "📈", "[Groq]"
            else:
                style, icon, llm = "bright_yellow", "👔", "[Gemini]"

            console.print(Panel(
                output,
                title=f"{icon} {role} {llm}",
                border_style=style,
            ))

        # ผลตัดสินใจ
        console.print(Panel(
            result.get("final_output", "No output"),
            title="🏁 Final Team Decision",
            border_style="bright_red",
        ))

        console.print(f"[dim]⏱️ ใช้เวลา {duration:.1f} วินาที[/dim]")

    def show_countdown(self, minutes: int):
        """แสดง Countdown ก่อนรอบถัดไป"""
        self._next_cycle_time = datetime.now() + timedelta(minutes=minutes)
        console.print(
            f"[dim]⏳ ประชุมครั้งถัดไปใน {minutes} นาที[/dim]"
        )

    def show_paused(self):
        console.print(
            "\n[bright_yellow]⏸️ ระบบหยุดชั่วคราว "
            "กด Ctrl+Shift+P เพื่อเริ่มต่อ[/bright_yellow]\n"
        )

    def show_resumed(self):
        console.print(
            "\n[bright_green]▶️ ระบบกลับมาทำงานแล้ว[/bright_green]\n"
        )
def update_llm_providers(
    self,
    manager: str = "",
    worker: str = "",
):
    if manager:
        self._manager_provider = manager
    if worker:
        self._worker_provider = worker