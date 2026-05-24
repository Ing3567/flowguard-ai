"""
🤖 Agents - ส่ง model string ให้ CrewAI จัดการเอง
"""

from crewai import Agent
from src.flowguard_ai.utils.config_loader import get_agents_config
from src.flowguard_ai.tools.health_tools import get_health_state, log_water_intake
from src.flowguard_ai.tools.productivity_tools import get_productivity_state
from src.flowguard_ai.tools.notification_tools import (
    send_break_notification,
    check_notification_status,
)

TOOL_REGISTRY = {
    "get_health_state": get_health_state,
    "log_water_intake": log_water_intake,
    "get_productivity_state": get_productivity_state,
    "send_break_notification": send_break_notification,
    "check_notification_status": check_notification_status,
}


def _resolve_tools(tool_names: list) -> list:
    tools = []
    for name in tool_names:
        if name in TOOL_REGISTRY:
            tools.append(TOOL_REGISTRY[name])
    return tools


def _build_agent(key: str, llm_map: dict) -> Agent:
    cfg = get_agents_config()
    agent_cfg = cfg[key]

    llm_type = agent_cfg.get("llm_type", "worker")

    # ★★★ llm_map ตอนนี้เก็บ String เช่น "groq/llama-3.3-70b-versatile" ★★★
    llm_string = llm_map.get(llm_type)

    tools = _resolve_tools(agent_cfg.get("tools", []))

    # ★★★ ส่ง String ตรงๆ ★★★
    return Agent(
        role=agent_cfg["role"],
        goal=agent_cfg["goal"].strip(),
        backstory=agent_cfg["backstory"].strip(),
        tools=tools,
        llm=llm_string,           # ★ String เช่น "groq/llama-3.3-70b-versatile"
        allow_delegation=agent_cfg.get("allow_delegation", True),
        max_iter=agent_cfg.get("max_iter", 5),
    )


def create_all_agents(llm_map: dict) -> dict:
    cfg = get_agents_config()
    agents = {}
    for key in cfg:
        print(f"[Agents] 🤖 สร้าง {cfg[key]['role']}...")
        agents[key] = _build_agent(key, llm_map)
    print(f"[Agents] ✅ สร้าง Agent ทั้งหมด {len(agents)} ตัว")
    return agents