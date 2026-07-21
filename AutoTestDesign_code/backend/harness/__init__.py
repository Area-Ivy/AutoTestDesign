__all__ = ["run_harness"]


def __getattr__(name):
    if name == "run_harness":
        from .run import run_harness

        return run_harness
    raise AttributeError(name)
