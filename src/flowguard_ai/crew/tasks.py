"""
📋 Tasks - สร้างจาก config/tasks.yaml
ไม่ต้องแก้โค้ดนี้เมื่อต้องการเปลี่ยน Task
แก้ที่ config/tasks.yaml แทน
"""

from crewai import Task, Agent
from ..utils.config_loader import get_tasks_config


def create_all_tasks(agents: dict) -> dict:
    """
    สร้าง Task ทั้งหมดจาก config/tasks.yaml
    
    Args:
        agents: dict ของ Agent (key ตรงกับ agents.yaml)
                เช่น {"health_specialist": Agent, ...}
    
    Returns:
        dict ของ Task (key ตรงกับ tasks.yaml)
    """
    cfg = get_tasks_config()
    tasks = {}

    # รอบแรก: สร้าง Task ที่ไม่มี context ก่อน
    for key, task_cfg in cfg.items():
        agent_key = task_cfg["agent"]

        if agent_key not in agents:
            raise KeyError(
                f"❌ Task '{key}' อ้างถึง Agent '{agent_key}' "
                f"ที่ไม่มีใน agents.yaml"
            )

        # ข้ามตัวที่มี context ไว้รอบสอง
        if "context_from" in task_cfg:
            continue

        print(f"[Tasks] 📋 สร้าง Task: {key}")
        tasks[key] = Task(
            description=task_cfg["description"].strip(),
            expected_output=task_cfg["expected_output"].strip(),
            agent=agents[agent_key],
        )

    # รอบสอง: สร้าง Task ที่มี context (ต้องรอ Task อื่นสร้างก่อน)
    for key, task_cfg in cfg.items():
        if "context_from" not in task_cfg:
            continue

        agent_key = task_cfg["agent"]

        # Resolve context Tasks
        context_keys = task_cfg["context_from"]
        context_tasks = []
        for ctx_key in context_keys:
            if ctx_key not in tasks:
                raise KeyError(
                    f"❌ Task '{key}' อ้างถึง context "
                    f"'{ctx_key}' ที่ยังไม่ได้สร้าง"
                )
            context_tasks.append(tasks[ctx_key])

        print(f"[Tasks] 📋 สร้าง Task: {key} (context: {context_keys})")
        tasks[key] = Task(
            description=task_cfg["description"].strip(),
            expected_output=task_cfg["expected_output"].strip(),
            agent=agents[agent_key],
            context=context_tasks,
        )

    print(f"[Tasks] ✅ สร้าง Task ทั้งหมด {len(tasks)} งาน")
    return tasks