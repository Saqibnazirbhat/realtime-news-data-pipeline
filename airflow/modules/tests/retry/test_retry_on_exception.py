import pytest

from retry import RetryOnException as retry

from ..fixtures import add_function


def test_retry_on_exception_valid(add_function):
    expected = 2

    result = add_function(1, 1)

    assert result == expected


def test_retry_on_exception_wrong(add_function):

    with pytest.raises(TypeError):
        add_function("Test", 0.0001)


def test_retry_budget_is_per_call():
    """Regression: the retry budget must not leak across invocations.

    The previous implementation decremented a single instance-level counter,
    so once it hit zero the decorated function silently stopped running and
    returned ``None`` forever. Each call must get a fresh budget.
    """
    calls = {"n": 0}

    @retry(retries=3)
    def flaky():
        calls["n"] += 1
        if calls["n"] % 2 == 1:      # fail on odd calls, succeed on even
            raise ValueError("flaky")
        return "ok"

    assert flaky() == "ok"           # fails once, then succeeds
    assert flaky() == "ok"           # budget restored -> succeeds again


def test_retry_only_configured_exceptions():
    attempts = {"n": 0}

    @retry(retries=5, exceptions=(ValueError,))
    def raises_key_error():
        attempts["n"] += 1
        raise KeyError("not retried")

    with pytest.raises(KeyError):
        raises_key_error()

    assert attempts["n"] == 1        # not retried


def test_retry_requires_positive_count():
    with pytest.raises(ValueError):
        retry(0)
