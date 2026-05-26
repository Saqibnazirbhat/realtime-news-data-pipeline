import functools
import time

from log import log


@log
class RetryOnException:
    """Retry a callable when it raises a configured exception.

    Each *call* of the decorated function gets its own retry budget; the
    counter is a local variable, never instance state, so the decorator can
    be reused safely across many invocations (the previous implementation
    shared and permanently decremented a single counter, which caused the
    function to silently stop executing once the budget was exhausted).

    Parameters
    ----------
    retries:
        Number of attempts before the last exception is re-raised. Must be
        >= 1.
    delay:
        Seconds to wait before the first retry. ``0`` disables waiting.
    backoff:
        Multiplier applied to ``delay`` after each failed attempt
        (exponential back-off). ``1`` keeps the delay constant.
    exceptions:
        Tuple of exception types that trigger a retry. Anything else
        propagates immediately.
    """

    def __init__(self, retries, delay=0.0, backoff=2.0, exceptions=(Exception,)):
        if retries < 1:
            raise ValueError("retries must be >= 1")
        self._retries = retries
        self._delay = delay
        self._backoff = backoff
        self._exceptions = exceptions

    def __call__(self, function):
        @functools.wraps(function)
        def wrapper(*args, **kwargs):
            attempts_left = self._retries
            current_delay = self._delay
            while True:
                try:
                    return function(*args, **kwargs)
                except self._exceptions as err:
                    attempts_left -= 1
                    if attempts_left <= 0:
                        self.logger.error(
                            "'%s' failed after %d attempt(s): %s",
                            function.__name__, self._retries, err,
                        )
                        raise
                    self.logger.warning(
                        "'%s' raised %s; %d attempt(s) left, retrying in %.1fs",
                        function.__name__, type(err).__name__,
                        attempts_left, current_delay,
                    )
                    if current_delay > 0:
                        time.sleep(current_delay)
                        current_delay *= self._backoff
        return wrapper
