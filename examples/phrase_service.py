#!/usr/bin/env python3
"""Example script for phrase buffering with wake word detection."""

import asyncio
import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from wyoming_satellite import __main__

_LOGGER = logging.getLogger(__name__)


async def main() -> None:
    """Run satellite with phrase buffering."""
    # Override sys.argv to simulate command line arguments
    sys.argv = [
        "wyoming-satellite",
        "--name", "Phrase Satellite",
        "--uri", "tcp://0.0.0.0:10700",
        "--mic-command", "arecord -r 16000 -c 1 -f S16_LE -t raw",
        "--snd-command", "aplay -r 22050 -c 1 -f S16_LE -t raw",
        "--wake-uri", "tcp://127.0.0.1:10400",
        "--wake-word-name", "ok_nabu",
        "--phrase",  # Enable phrase buffering
        "--phrase-buffer-seconds", "10.0",  # Buffer up to 10 seconds
        "--phrase-silence-timeout", "2.0",  # 2 seconds of silence = phrase complete
        "--phrase-wake-word-timeout", "5.0",  # 5 seconds timeout for wake word detection
        "--awake-wav", "sounds/awake.wav",
        "--done-wav", "sounds/done.wav",
        "--event-uri", "tcp://127.0.0.1:10701",  # Service d'événements pour les LEDs
        "--debug",
    ]

    await __main__.main()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
