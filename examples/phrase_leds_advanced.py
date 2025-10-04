#!/usr/bin/env python3
"""Service de contrôle des LEDs avancé pour le mode Phrase avec gestion des animations."""

import argparse
import asyncio
import logging
import time
from functools import partial
from typing import Tuple

from wyoming.asr import Transcript
from wyoming.audio import AudioStop
from wyoming.event import Event
from wyoming.satellite import (
    RunSatellite,
    SatelliteConnected,
    SatelliteDisconnected,
    StreamingStarted,
    StreamingStopped,
)
from wyoming.server import AsyncEventHandler, AsyncServer
from wyoming.tts import Synthesize
from wyoming.vad import VoiceStarted
from wyoming.wake import Detection

_LOGGER = logging.getLogger()

# Couleurs pour les différents états
_BLACK = (0, 0, 0)
_GREEN = (0, 255, 0)
_RED = (255, 0, 0)


class JarvisLight:
    """Simulation d'une lampe Jarvis pour les tests."""
    
    def __init__(self):
        self.current_effect = "nothing"
    
    def send_message(self, message: dict):
        """Simule l'envoi d'un message à la lampe Jarvis."""
        effect = message.get("effect", "nothing")
        self.current_effect = effect
        _LOGGER.info(f"💡 JarvisLight: Animation '{effect}' activée")
    
    def color(self, rgb: Tuple[int, int, int]):
        """Simule le changement de couleur."""
        color_name = "éteint" if rgb == (0, 0, 0) else f"RGB{rgb}"
        _LOGGER.info(f"💡 JarvisLight: Couleur {color_name}")


async def main() -> None:
    """Point d'entrée principal."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--uri", required=True, help="unix:// ou tcp://")
    parser.add_argument("--debug", action="store_true", help="Log DEBUG messages")
    args = parser.parse_args()

    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO)
    _LOGGER.debug(args)

    _LOGGER.info("Service LEDs Phrase avancé prêt")

    # Démarrer le serveur
    server = AsyncServer.from_uri(args.uri)

    try:
        await server.run(partial(AdvancedPhraseLEDsEventHandler, args))
    except KeyboardInterrupt:
        pass


class AdvancedPhraseLEDsEventHandler(AsyncEventHandler):
    """Gestionnaire d'événements avancé pour les LEDs en mode Phrase."""

    def __init__(
        self,
        cli_args: argparse.Namespace,
        *args,
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)

        self.cli_args = cli_args
        self.client_id = str(time.monotonic_ns())
        
        # Simulation de la lampe Jarvis
        self.jarvisLight = JarvisLight()

        _LOGGER.debug("Client connecté: %s", self.client_id)

    async def handle_event(self, event: Event) -> bool:
        _LOGGER.debug("Événement reçu: %s", event.type)

        # 1. Détection du wake word - Animation "Flash"
        if Detection.is_type(event.type):
            self.jarvisLight.send_message({"effect": "Flash", "noReturn": True})
            _LOGGER.info("🔵 Wake word détecté - Animation Flash")
            await asyncio.sleep(1.0)  # Afficher pendant 1 seconde

        # 2. Début d'enregistrement de phrase - Animation "Parle"
        elif event.type == "phrase-recording-start":
            self.jarvisLight.send_message({"effect": "Parle", "noReturn": True})
            _LOGGER.info("🟣 Début d'enregistrement de phrase - Animation Parle")

        # 3. Fin d'enregistrement de phrase - Arrêt de "Parle"
        elif event.type == "phrase-recording-stop":
            # L'animation "Parle" s'arrête automatiquement
            _LOGGER.info("🟢 Fin d'enregistrement de phrase - Arrêt Parle")

        # 4. Phrase envoyée au serveur - Animation "Respire"
        elif event.type == "phrase-sent-to-server":
            self.jarvisLight.send_message({"effect": "Respire", "noReturn": True})
            _LOGGER.info("📤 Phrase envoyée au serveur - Animation Respire")

        # 5. Début de reconnaissance vocale - Arrêt de "Respire", début "Parle"
        elif VoiceStarted.is_type(event.type):
            self.jarvisLight.send_message({"effect": "Parle", "noReturn": True})
            _LOGGER.info("🟡 Début de reconnaissance vocale - Animation Parle")

        # 6. Transcription reçue - Arrêt de "Parle"
        elif Transcript.is_type(event.type):
            transcript = Transcript.from_event(event)
            _LOGGER.info("🟢 Transcription reçue: '%s' - Arrêt Parle", transcript.text)

        # 7. Début de synthèse vocale - Animation "Parle"
        elif Synthesize.is_type(event.type):
            self.jarvisLight.send_message({"effect": "Parle", "noReturn": True})
            _LOGGER.info("🟠 Début de synthèse vocale - Animation Parle")

        # 8. Fin de synthèse vocale - Arrêt de toutes les animations
        elif AudioStop.is_type(event.type):
            self.jarvisLight.send_message({"effect": "nothing"})
            _LOGGER.info("⚫ Fin de synthèse vocale - Arrêt de toutes les animations")

        # 9. Streaming démarré - Animation "Parle"
        elif StreamingStarted.is_type(event.type):
            self.jarvisLight.send_message({"effect": "Parle", "noReturn": True})
            _LOGGER.info("🟡 Streaming démarré - Animation Parle")

        # 10. Streaming arrêté - Arrêt de toutes les animations
        elif StreamingStopped.is_type(event.type):
            self.jarvisLight.send_message({"effect": "nothing"})
            _LOGGER.info("⚫ Streaming arrêté - Arrêt de toutes les animations")

        # 11. Satellite en cours d'exécution - Animation "Respire"
        elif RunSatellite.is_type(event.type):
            self.jarvisLight.send_message({"effect": "Respire", "noReturn": True})
            _LOGGER.info("⚫ Satellite en cours d'exécution - Animation Respire")

        # 12. Connexion du satellite - Clignotement vert
        elif SatelliteConnected.is_type(event.type):
            for _ in range(3):
                self.jarvisLight.color(_GREEN)
                await asyncio.sleep(0.3)
                self.jarvisLight.color(_BLACK)
                await asyncio.sleep(0.3)
            _LOGGER.info("🟢 Satellite connecté - Clignotement vert")

        # 13. Déconnexion du satellite - Rouge
        elif SatelliteDisconnected.is_type(event.type):
            self.jarvisLight.color(_RED)
            _LOGGER.info("🔴 Satellite déconnecté - Rouge")

        return True


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

