"""Find what changed in the Excel files that your scripts read."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from driftmend.api import Result, run

__all__ = ["Result", "run"]


def __getattr__(name: str):
    if name == "__version__":
        from importlib.metadata import version

        return version("driftmend")
    # Only when it is used: the process that runs a script does not need it.
    if name in __all__:
        from driftmend import api

        return getattr(api, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
