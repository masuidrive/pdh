"""Let unittest finish running its cleanup callbacks before exiting on a signal."""

from contextlib import contextmanager
from functools import wraps
import signal


class Terminated(KeyboardInterrupt):
    """Unwind through the same unittest cleanup path as Ctrl-C."""


@contextmanager
def handle_sigterm():
    def terminate(signum, frame):
        raise Terminated()

    previous = signal.signal(signal.SIGTERM, terminate)
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, previous)


def defer_cleanup_signals(do_cleanups):
    @wraps(do_cleanups)
    def run(*args, **kwargs):
        pending = set()

        def remember(signum, frame):
            pending.add(signum)

        # unittest pops each callback before calling it, so retrying doCleanups
        # after an interrupt would skip any callback interrupted midway.
        previous = {signum: signal.signal(signum, remember)
                    for signum in (signal.SIGTERM, signal.SIGINT)}
        try:
            return do_cleanups(*args, **kwargs)
        finally:
            for signum, handler in previous.items():
                signal.signal(signum, handler)
            for signum in previous:
                if signum in pending:
                    signal.raise_signal(signum)

    return run
