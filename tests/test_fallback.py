# tests/test_fallback.py

import pytest


class TestFallbackLLM:

    def test_should_fallback_on_429(self):
        from src.flowguard_ai.llm.fallback_llm import FallbackLLMFactory
        factory = FallbackLLMFactory()
        error = Exception("429 Too Many Requests")
        assert factory._should_fallback(error, "manager") is True

    def test_should_fallback_on_rate_limit(self):
        from src.flowguard_ai.llm.fallback_llm import FallbackLLMFactory
        factory = FallbackLLMFactory()
        error = Exception("Rate limit exceeded for model")
        assert factory._should_fallback(error, "manager") is True

    def test_should_not_fallback_on_auth_error(self):
        from src.flowguard_ai.llm.fallback_llm import FallbackLLMFactory
        factory = FallbackLLMFactory()
        error = Exception("401 Unauthorized - Invalid API Key")
        assert factory._should_fallback(error, "manager") is False

    def test_provider_status_tracking(self):
        from src.flowguard_ai.llm.fallback_llm import ProviderStatus
        status = ProviderStatus("test")

        assert status.is_healthy is True
        assert status.should_try() is True

        # จำลอง Error 5 ครั้ง
        for _ in range(5):
            status.record_error()

        assert status.is_healthy is False
        assert status.should_try() is False

    def test_provider_recovery(self):
        from src.flowguard_ai.llm.fallback_llm import ProviderStatus
        from datetime import datetime, timedelta

        status = ProviderStatus("test")
        status.recovery_minutes = 0  # recover ทันที

        for _ in range(5):
            status.record_error()

        assert status.is_healthy is False

        # Mock ว่าเวลาผ่านไปแล้ว
        status.last_error_time = (
            datetime.now() - timedelta(minutes=1)
        )

        assert status.should_try() is True