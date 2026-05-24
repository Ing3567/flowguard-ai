"""
📢 Startup Notice - แจ้งผู้ใช้ว่าระบบเปิด/ปิดแล้ว
ป๊อปอัปชัดเจนว่า "ระบบกำลังเฝ้าดูอยู่นะ"
"""

import platform

try:
    from plyer import notification as plyer_notif
    PLYER_OK = True
except ImportError:
    PLYER_OK = False


def notify_system_start():
    """แจ้งผู้ใช้ว่าระบบเริ่มทำงานแล้ว"""
    title = "🛡️ AI Productivity Guardian เริ่มทำงาน"
    message = (
        "ระบบกำลังดูแลสุขภาพและประสิทธิภาพการทำงานของคุณ\n"
        "• ตรวจท่าทางนั่ง 📷\n"
        "• ติดตามการดื่มน้ำ 💧\n"
        "• วิเคราะห์ Flow State ⌨️\n"
        "กด Ctrl+Shift+P เพื่อหยุดชั่วคราว"
    )
    _send(title, message)


def notify_system_stop():
    """แจ้งผู้ใช้ว่าระบบปิดแล้ว"""
    title = "👋 AI Productivity Guardian ปิดแล้ว"
    message = "ระบบหยุดทำงานแล้ว ดูแลสุขภาพด้วยนะ!"
    _send(title, message)


def notify_system_pause():
    """แจ้งว่าหยุดชั่วคราว"""
    _send(
        "⏸️ หยุดชั่วคราว",
        "ระบบหยุดเฝ้าดูแล้ว กด Ctrl+Shift+P เพื่อเริ่มใหม่",
    )


def notify_system_resume():
    """แจ้งว่ากลับมาทำงาน"""
    _send(
        "▶️ กลับมาทำงาน",
        "ระบบเริ่มเฝ้าดูอีกครั้ง",
    )


def notify_privacy_info():
    """แจ้ง Privacy Notice ตอนเปิดครั้งแรก"""
    title = "🔒 AI Productivity Guardian - ข้อมูลความเป็นส่วนตัว"
    message = (
        "ระบบนี้:\n"
        "✅ ประมวลผลทุกอย่างใน Local\n"
        "✅ นับแค่จำนวนการกดคีย์ ไม่เก็บตัวอักษร\n"
        "✅ กล้องวิเคราะห์ท่าทาง ไม่บันทึกภาพ\n"
        "❌ ไม่ส่งข้อมูลส่วนตัวขึ้น Cloud"
    )
    _send(title, message)


def _send(title: str, message: str):
    """ส่ง Popup"""
    if PLYER_OK:
        try:
            plyer_notif.notify(
                title=title,
                message=message,
                app_name="AI Productivity Guardian",
                timeout=8,
            )
            return
        except Exception:
            pass

    # Fallback ตาม OS
    system = platform.system()
    try:
        if system == "Darwin":
            import subprocess
            subprocess.run([
                "osascript", "-e",
                f'display notification "{message}" with title "{title}"',
            ], timeout=5)
        elif system == "Linux":
            import subprocess
            subprocess.run(
                ["notify-send", title, message], timeout=5
            )
    except Exception:
        pass

    # Fallback สุดท้าย
    print(f"📢 {title}: {message}")