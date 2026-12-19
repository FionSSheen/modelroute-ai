from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from backend.budget import usage, Metered, BudgetError
from backend.providers.http_provider import ProviderError
from backend.services.generation import generate_with_fallback, GenerationError


def test_window(monkeypatch):
    now = [100000.]
    monkeypatch.setattr("backend.budget.time",SimpleNamespace(time=lambda:now[0]))
    monkeypatch.setenv("MODELROUTE_DAILY_CALLS","100")
    for _ in range(5):
        usage(True)
        with pytest.raises(BudgetError):
            usage(True)
        now[0] += 13
    with pytest.raises(BudgetError):
        usage(True)
    now[0] += 86400
    assert usage()["remaining"] == 5


def test_no_retry(monkeypatch):
    provider = Mock()
    provider.generate.side_effect = ProviderError("429")
    monkeypatch.setattr("backend.services.generation.get_provider",lambda _:Metered(provider))
    with pytest.raises(GenerationError):
        generate_with_fallback("test","mock-fast")
    assert provider.generate.call_count == 1
    assert usage()["unreported"] == 1
