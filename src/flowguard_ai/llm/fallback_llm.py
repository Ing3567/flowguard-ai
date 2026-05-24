"""
🔄 Fallback LLM
ใช้ String model name ให้ CrewAI จัดการเอง
แต่ตั้ง LITELLM_DROP_PARAMS=true ป้องกัน cache error
"""

import os
import time
import threading
from typing import Optional
from datetime import datetime, timedelta

from rich.console import Console
from src.flowguard_ai.utils.config_loader import get_config, get_env

# ★★★ Fix LiteLLM ก่อนทุกอย่าง ★★★
os.environ["LITELLM_DROP_PARAMS"] = "true"
try:
    import litellm
    litellm.drop_params = True
    litellm.set_verbose = True
except Exception:
    pass

console = Console()


class ProviderStatus:
    def __init__(self, name: str):
        self.name = name
        self.is_healthy = True
        self.error_count = 0
        self.last_error_time: Optional[datetime] = None
        self.total_calls = 0
        self.total_errors = 0
        self.total_fallbacks = 0
        self._lock = threading.Lock()
        self.error_threshold = 5
        self.recovery_minutes = 5

    def record_success(self):
        with self._lock:
            self.is_healthy = True
            self.error_count = 0
            self.total_calls += 1

    def record_error(self):
        with self._lock:
            self.error_count += 1
            self.total_errors += 1
            self.last_error_time = datetime.now()
            self.total_calls += 1
            if self.error_count >= self.error_threshold:
                self.is_healthy = False

    def record_fallback(self):
        with self._lock:
            self.total_fallbacks += 1

    def should_try(self) -> bool:
        with self._lock:
            if self.is_healthy:
                return True
            if self.last_error_time:
                recovery = timedelta(minutes=self.recovery_minutes)
                if datetime.now() - self.last_error_time > recovery:
                    self.is_healthy = True
                    self.error_count = 0
                    return True
            return False

    def get_stats(self) -> dict:
        with self._lock:
            return {
                "name": self.name,
                "healthy": self.is_healthy,
                "total_calls": self.total_calls,
                "total_errors": self.total_errors,
                "total_fallbacks": self.total_fallbacks,
            }


class FallbackLLMFactory:

    def __init__(self):
        self.config = get_config()
        self._provider_status: dict[str, ProviderStatus] = {}

    def _get_status(self, name: str) -> ProviderStatus:
        if name not in self._provider_status:
            self._provider_status[name] = ProviderStatus(name)
        return self._provider_status[name]

    def _create_single_llm(
        self,
        provider_name: str,
        model: str,
        temperature: float,
    ) -> str:
        """
        ★★★ คืน String model name ★★★
        CrewAI จะใช้ LiteLLM เรียก API เอง
        แต่เราตั้ง drop_params=true แล้ว
        """

        if provider_name == "gemini":
            api_key = get_env("GEMINI_API_KEY")
            if not api_key:
                raise ValueError("❌ ไม่พบ GEMINI_API_KEY")
            # ★ ตั้ง API Key ใน env ให้ LiteLLM ใช้
            os.environ["GEMINI_API_KEY"] = api_key
            # ★ คืน String
            return f"gemini/{model}"

        elif provider_name == "groq":
            api_key = get_env("GROQ_API_KEY")
            if not api_key:
                raise ValueError("❌ ไม่พบ GROQ_API_KEY")
            os.environ["GROQ_API_KEY"] = api_key
            return f"groq/{model}"

        elif provider_name == "github":
            api_key = get_env("GITHUB_API_KEY")
            if not api_key:
                raise ValueError("❌ ไม่พบ GITHUB_API_KEY ในไฟล์ .env")
            # โยนคีย์ให้ LiteLLM รู้จัก
            os.environ["GITHUB_API_KEY"] = api_key
            # คืนค่า String ไปให้ LiteLLM (เช่น github/gpt-4o-mini)
            return f"github/{model}"

        elif provider_name == "ollama":
            return f"ollama/{model}"

        else:
            raise ValueError(f"❌ ไม่รู้จัก: {provider_name}")

    def _should_fallback(self, error: Exception, role: str) -> bool:
        error_str = str(error).lower()
        triggers = [
            "429", "503", "500",
            "rate limit", "overloaded",
            "quota", "capacity",
            "too many requests",
        ]
        return any(t in error_str for t in triggers)

    def create_llm_with_fallback(self, role: str) -> str:
        """
        ★★★ คืน String model name ★★★
        เช่น "gemini/gemini-2.0-flash"
        หรือ "groq/llama-3.3-70b-versatile"
        """
        llm_cfg = self.config.get("llm", {}).get(role, {})
        providers = llm_cfg.get("providers", [])

        if not providers:
            raise ValueError(f"❌ ไม่มี providers ใน llm.{role}")

        for provider_cfg in providers:
            name = provider_cfg["name"]
            status = self._get_status(f"{role}_{name}")

            if status.should_try():
                try:
                    model_str = self._create_single_llm(
                        provider_name=name,
                        model=provider_cfg["model"],
                        temperature=provider_cfg.get("temperature", 0.3),
                    )
                    console.print(
                        f"[cyan]🤖 {role} → {model_str}[/cyan]"
                    )
                    # ★ เก็บ temperature ไว้ใช้ตอนสร้าง Agent
                    self._current_temp = {
                        role: provider_cfg.get("temperature", 0.3)
                    }
                    return model_str
                except ValueError as e:
                    console.print(f"[yellow]⚠️ {name}: {e}[/yellow]")
                    status.record_error()

        first = providers
        return self._create_single_llm(
            first["name"], first["model"],
            first.get("temperature", 0.3),
        )

    def handle_error_and_get_fallback(
        self,
        error: Exception,
        role: str,
        current_provider: str,
    ) -> Optional[str]:
        """คืน String model name ของ Fallback"""
        status = self._get_status(f"{role}_{current_provider}")
        
        # เช็คว่าเป็น Error โควตา/รุนแรง ไหม
        is_critical = self._should_fallback(error, role)
        
        # 💡 ถ้าเป็นเรื่องโควตาเต็ม บังคับให้ทะลุ Threshold ไปเลย (เตะสลบ)
        if is_critical:
            with status._lock:
                status.error_count = status.error_threshold
                
        status.record_error()

        if not is_critical:
            return None

        llm_cfg = self.config.get("llm", {}).get(role, {})
        providers = llm_cfg.get("providers", [])

        console.print(
            f"[yellow]🔄 {current_provider} → Fallback...[/yellow]"
        )
        status.record_fallback()

        for provider_cfg in providers:
            name = provider_cfg["name"]
            if name == current_provider:
                continue

            fb_status = self._get_status(f"{role}_{name}")
            if fb_status.should_try():
                try:
                    model_str = self._create_single_llm(
                        name, provider_cfg["model"],
                        provider_cfg.get("temperature", 0.3),
                    )
                    console.print(
                        f"[green]✅ Fallback → {model_str}[/green]"
                    )
                    return model_str
                except ValueError:
                    fb_status.record_error()

        return None

    def get_all_stats(self) -> dict:
        return {
            name: status.get_stats()
            for name, status in self._provider_status.items()
        }


_factory = None

def get_llm_factory() -> FallbackLLMFactory:
    global _factory
    if _factory is None:
        _factory = FallbackLLMFactory()
    return _factory