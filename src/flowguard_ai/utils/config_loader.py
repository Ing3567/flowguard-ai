"""
โหลด Config จาก YAML ทุกไฟล์ + .env
"""

import os
import yaml
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Cache
_config = None
_agents_config = None
_tasks_config = None


def get_config() -> dict:
    """โหลด config.yaml หลัก"""
    global _config
    if _config is not None:
        return _config

    path = Path("config.yaml")
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            _config = yaml.safe_load(f)
    else:
        _config = {}


    return _config


def get_agents_config() -> dict:
    """โหลด config/agents.yaml"""
    global _agents_config
    if _agents_config is not None:
        return _agents_config

    path = Path("src/flowguard_ai/config/agents.yaml")
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            _agents_config = yaml.safe_load(f)
    else:
        raise FileNotFoundError(
            "❌ ไม่พบ config/agents.yaml "
            "กรุณาสร้างไฟล์นี้ก่อนรัน"
        )

    return _agents_config


def get_tasks_config() -> dict:
    """โหลด src/flowguard_ai/config/agents.yaml"""
    global _tasks_config
    if _tasks_config is not None:
        return _tasks_config

    path = Path("src/flowguard_ai/config/tasks.yaml")
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            _tasks_config = yaml.safe_load(f)
    else:
        raise FileNotFoundError(
            "❌ ไม่พบ config/tasks.yaml "
            "กรุณาสร้างไฟล์นี้ก่อนรัน"
        )

    return _tasks_config


def get_env(key: str, default: str = "") -> str:
    """ดึงค่าจาก Environment Variable"""
    return os.environ.get(key, default)


def reload_all():
    """โหลด Config ใหม่ทั้งหมด (สำหรับ Hot Reload)"""
    global _config, _agents_config, _tasks_config
    _config = None
    _agents_config = None
    _tasks_config = None
    get_config()
    get_agents_config()
    get_tasks_config()
    print("[ConfigLoader] 🔄 โหลด Config ใหม่ทั้งหมดแล้ว")