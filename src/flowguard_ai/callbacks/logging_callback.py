"""
📝 CrewAI Callback สำหรับ Logging
บันทึกทุก Step ที่ Agent ทำ
"""

import json
from datetime import datetime
from pathlib import Path


class CycleLogger:
    """เก็บ Log แต่ละ Cycle"""

    def __init__(self, log_file: str = "logs/session_log.jsonl"):
        self.log_path = Path(log_file)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, cycle: int, result: str, duration_sec: float):
        entry = {
            "timestamp": datetime.now().isoformat(),
            "cycle": cycle,
            "duration_seconds": round(duration_sec, 2),
            "result": result,
        }
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def get_recent(self, n: int = 20) -> list:
        if not self.log_path.exists():
            return []
        with open(self.log_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        logs = []
        for line in lines[-n:]:
            try:
                logs.append(json.loads(line.strip()))
            except json.JSONDecodeError:
                continue
        return logs