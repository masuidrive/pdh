"""Let unittest finish running its cleanup callbacks before handling SIGINT."""

from functools import wraps
import signal


def defer_sigint(do_cleanups):
    @wraps(do_cleanups)
    def run(*args, **kwargs):
        interrupted = False

        def remember(signum, frame):
            nonlocal interrupted
            interrupted = True

        # unittest pops each callback before calling it, so retrying doCleanups
        # after KeyboardInterrupt would skip any callback interrupted midway.
        previous = signal.signal(signal.SIGINT, remember)
        try:
            return do_cleanups(*args, **kwargs)
        finally:
            signal.signal(signal.SIGINT, previous)
            if interrupted:
                signal.raise_signal(signal.SIGINT)

    return run
