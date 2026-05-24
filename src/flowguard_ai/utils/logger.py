"""
Logger เก็บประวัติทุกรอบลง JSONL
"""

import json
from pathlib import Path
from datetime import datetime
from .config_loader import get_config


def log_cycle_result(
    cycle_number: int,
    health_report: str,
    productivity_report: str,
    manager_decision: str,
    notification_sent: bool
):
    """บันทึกผลลัพธ์ของแต่ละ Cycle"""
    config = get_config()
    log_cfg = config.get("logging", {})

    if not log_cfg.get("enabled", True):
        return

    log_path = Path(log_cfg.get("file", "logs/session_log.jsonl"))
    log_path.parent.mkdir(parents=True, exist_ok=True)

    entry = {
        "timestamp": datetime.now().isoformat(),
        "cycle": cycle_number,
        "health_report": health_report,
        "productivity_report": productivity_report,
        "manager_decision": manager_decision,
        "notification_sent": notification_sent,
    }

    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")