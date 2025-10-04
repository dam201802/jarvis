"""Voice satellite using the Wyoming protocol."""

import importlib.metadata
from pathlib import Path

from .satellite import (
    PhraseStreamingSatellite,
    SatelliteBase,
)
from .settings import (
    EventSettings,
    MicSettings,
    PhraseSettings,
    SatelliteSettings,
    SndSettings,
    TimerSettings,
    WakeSettings,
)

_DIR = Path(__file__).parent
__version__ = importlib.metadata.version("wyoming-satellite")

__all__ = [
    "__version__",
    "EventSettings",
    "MicSettings",
    "PhraseSettings",
    "PhraseStreamingSatellite",
    "SatelliteBase",
    "SatelliteSettings",
    "SndSettings",
    "TimerSettings",
    "WakeSettings",
]
