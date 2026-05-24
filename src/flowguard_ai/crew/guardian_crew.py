"""
🛡️ Guardian Crew
"""

import logging
import os
os.environ["LITELLM_DROP_PARAMS"] = "true"

# ★★★ Patch ก่อน import crewai ★★★
from src.flowguard_ai.llm.patch_litellm import apply as patch_litellm
patch_litellm()

import time
from crewai import Crew, Process
from src.flowguard_ai.crew.agents import create_all_agents
from src.flowguard_ai.crew.tasks import create_all_tasks
from src.flowguard_ai.utils.config_loader import get_config
from src.flowguard_ai.llm.fallback_llm import get_llm_factory

from rich.console import Console

console = Console()


class GuardianCrew:

    def __init__(self):
        self.config = get_config()
        self.factory = get_llm_factory()

        
        self.manager_llm = self.factory.create_llm_with_fallback("manager")
        self.worker_llm = self.factory.create_llm_with_fallback("worker")

        self.llm_map = {
            "manager": self.manager_llm,
            "worker": self.worker_llm,
        }

        self.agents = create_all_agents(self.llm_map)
        self.tasks = create_all_tasks(self.agents)
        self.crew = self._build_crew()


    def _build_crew(self) -> Crew:
        agent_list = list(self.agents.values())
        task_list = list(self.tasks.values())

        
        try:
            crew = Crew(
                agents=agent_list,
                tasks=task_list,
                process=Process.hierarchical,
                manager_llm=self.manager_llm,   # ★ String OK
            )
            console.print("[green]✅ Crew Hierarchical[/green]")
            return crew
        except Exception as e:
            console.print(f"[yellow]⚠️ {e}[/yellow]")

        
        try:
            crew = Crew(
                agents=agent_list,
                tasks=task_list,
                process=Process.sequential,
            )
            console.print("[green]✅ Crew Sequential[/green]")
            return crew
        except Exception as e:
            console.print(f"[yellow]⚠️ {e}[/yellow]")

        
        crew = Crew(agents=agent_list, tasks=task_list)
        console.print("[green]✅ Crew Minimal[/green]")
        return crew

    def run(self) -> dict:
        max_retries = 3
        last_error = None

        for attempt in range(1, max_retries + 1):
            try:
                if attempt > 1:
                    console.print(f"[yellow]🔄 Retry #{attempt}[/yellow]")

                logging.disable(logging.ERROR)

                
                result = self.crew.kickoff()
                
                
                logging.disable(logging.NOTSET)
                return {
                    "final_output": str(result),
                    "tasks_output": self._safe_get_tasks_output(),
                    "fallback_used": attempt > 1,
                    "attempt": attempt,
                }

            except Exception as e:
                last_error = e
                error_str = str(e).lower()
                console.print(f"[red]❌ Attempt {attempt}: {str(e)[:200]}[/red]")

                if any(t in error_str for t in [
                    "429", "503", "rate limit",
                    "overloaded", "quota", "not found",
                ]):
                    time.sleep(2)
                    self._rebuild_with_fallback(e)
                    continue
                break

        return {
            "final_output": f"❌ ล้มเหลว: {last_error}",
            "tasks_output": [],
            "fallback_used": True,
            "attempt": max_retries,
        }

    def _rebuild_with_fallback(self, error):
        error_str = str(error).lower()
        current = "gemini" if "gemini" in error_str else "groq"
        new_llm = self.factory.handle_error_and_get_fallback(
            error=error, role="manager", current_provider=current,
        )
        if new_llm:
            self.manager_llm = new_llm
            self.llm_map["manager"] = new_llm
        try:
            self.agents = create_all_agents(self.llm_map)
            self.tasks = create_all_tasks(self.agents)
            self.crew = self._build_crew()
        except Exception:
            pass

    def _safe_get_tasks_output(self):
        try:
            return [
                {
                    "task": getattr(t, "description", "")[:80],
                    "agent": getattr(t.agent, "role", "N/A") if t.agent else "N/A",
                    "output": str(getattr(t, "output", "N/A"))[:500],
                }
                for t in self.crew.tasks
            ]
        except Exception:
            return []

    def get_llm_stats(self):
        return self.factory.get_all_stats()