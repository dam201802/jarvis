#!/usr/bin/env python3
"""Service de contrôle des LEDs pour le mode Phrase avec tous les événements nécessaires."""

import argparse
import asyncio
import logging
import time
from functools import partial
from math import ceil
from typing import Tuple

import gpiozero
import spidev
from wyoming.asr import Transcript
from wyoming.event import Event
from wyoming.satellite import (
    RunSatellite,
    SatelliteConnected,
    SatelliteDisconnected,
    StreamingStarted,
    StreamingStopped,
)
from wyoming.server import AsyncEventHandler, AsyncServer
from wyoming.vad import VoiceStarted
from wyoming.wake import Detection

_LOGGER = logging.getLogger()

NUM_LEDS = 12
LEDS_GPIO = 5
RGB_MAP = {
    "rgb": [3, 2, 1],
    "rbg": [3, 1, 2],
    "grb": [2, 3, 1],
    "gbr": [2, 1, 3],
    "brg": [1, 3, 2],
    "bgr": [1, 2, 3],
}

# Couleurs pour les différents états
_BLACK = (0, 0, 0)
_WHITE = (255, 255, 255)
_RED = (255, 0, 0)
_YELLOW = (255, 255, 0)
_BLUE = (0, 0, 255)
_GREEN = (0, 255, 0)
_PURPLE = (128, 0, 128)
_ORANGE = (255, 165, 0)


async def main() -> None:
    """Point d'entrée principal."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--uri", required=True, help="unix:// ou tcp://")
    parser.add_argument("--debug", action="store_true", help="Log DEBUG messages")
    args = parser.parse_args()

    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO)
    _LOGGER.debug(args)

    _LOGGER.info("Service LEDs Phrase prêt")

    # Allumer l'alimentation des LEDs
    led_power = gpiozero.LED(LEDS_GPIO, active_high=True)
    led_power.on()

    leds = APA102(num_led=NUM_LEDS)

    # Démarrer le serveur
    server = AsyncServer.from_uri(args.uri)

    try:
        await server.run(partial(PhraseLEDsEventHandler, args, leds))
    except KeyboardInterrupt:
        pass
    finally:
        leds.cleanup()
        led_power.off()


class PhraseLEDsEventHandler(AsyncEventHandler):
    """Gestionnaire d'événements pour les LEDs en mode Phrase."""

    def __init__(
        self,
        cli_args: argparse.Namespace,
        leds: "APA102",
        *args,
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)

        self.cli_args = cli_args
        self.client_id = str(time.monotonic_ns())
        self.leds = leds

        _LOGGER.debug("Client connecté: %s", self.client_id)

    async def handle_event(self, event: Event) -> bool:
        _LOGGER.debug("Événement reçu: %s", event.type)

        # Événements de streaming
        if StreamingStarted.is_type(event.type):
            self.color(_YELLOW)
            _LOGGER.info("🟡 LEDs: Streaming démarré (jaune)")
            
        elif StreamingStopped.is_type(event.type):
            self.color(_BLACK)
            _LOGGER.info("⚫ LEDs: Streaming arrêté (éteint)")

        # Événements de détection wake word
        elif Detection.is_type(event.type):
            self.color(_BLUE)
            _LOGGER.info("🔵 LEDs: Wake word détecté (bleu)")
            await asyncio.sleep(1.0)  # Afficher pendant 1 seconde

        # Événements de début/fin d'enregistrement de phrase
        elif event.type == "phrase-recording-start":
            self.color(_PURPLE)
            _LOGGER.info("🟣 LEDs: Début d'enregistrement de phrase (violet)")
            
        elif event.type == "phrase-recording-stop":
            self.color(_GREEN)
            _LOGGER.info("🟢 LEDs: Fin d'enregistrement de phrase (vert)")
            await asyncio.sleep(1.0)  # Afficher pendant 1 seconde

        # Événements de reconnaissance vocale
        elif VoiceStarted.is_type(event.type):
            self.color(_YELLOW)
            _LOGGER.info("🟡 LEDs: Début de reconnaissance vocale (jaune)")
            
        elif Transcript.is_type(event.type):
            self.color(_GREEN)
            _LOGGER.info("🟢 LEDs: Transcription reçue (vert)")
            await asyncio.sleep(1.0)  # Afficher pendant 1 seconde

        # Événements de synthèse vocale (réponse de l'assistant)
        elif event.type == "tts-start":
            self.color(_ORANGE)
            _LOGGER.info("🟠 LEDs: Début de réponse de l'assistant (orange)")
            
        elif event.type == "tts-stop":
            self.color(_BLACK)
            _LOGGER.info("⚫ LEDs: Fin de réponse de l'assistant (éteint)")

        # Événements de connexion
        elif RunSatellite.is_type(event.type):
            self.color(_BLACK)
            _LOGGER.info("⚫ LEDs: Satellite en cours d'exécution (éteint)")
            
        elif SatelliteConnected.is_type(event.type):
            # Clignotement de connexion
            for _ in range(3):
                self.color(_GREEN)
                await asyncio.sleep(0.3)
                self.color(_BLACK)
                await asyncio.sleep(0.3)
            _LOGGER.info("🟢 LEDs: Satellite connecté (clignotement vert)")
            
        elif SatelliteDisconnected.is_type(event.type):
            self.color(_RED)
            _LOGGER.info("🔴 LEDs: Satellite déconnecté (rouge)")

        return True

    def color(self, rgb: Tuple[int, int, int]) -> None:
        """Définir la couleur de toutes les LEDs."""
        for i in range(NUM_LEDS):
            self.leds.set_pixel(i, rgb[0], rgb[1], rgb[2])

        self.leds.show()


# -----------------------------------------------------------------------------


class APA102:
    """
    Pilote pour les LEDs APA102 (aka "DotStar").
    (c) Martin Erzberger 2016-2017
    """

    # Constantes
    MAX_BRIGHTNESS = 0b11111  # Sécurité: Définir une valeur appropriée pour votre configuration
    LED_START = 0b11100000  # Trois bits "1", suivis de 5 bits de luminosité

    def __init__(
        self,
        num_led,
        global_brightness=MAX_BRIGHTNESS,
        order="rgb",
        bus=0,
        device=1,
        max_speed_hz=8000000,
    ):
        self.num_led = num_led  # Le nombre de LEDs dans la bande
        order = order.lower()
        self.rgb = RGB_MAP.get(order, RGB_MAP["rgb"])
        # Limiter la luminosité au maximum si elle est définie plus haut
        if global_brightness > self.MAX_BRIGHTNESS:
            self.global_brightness = self.MAX_BRIGHTNESS
        else:
            self.global_brightness = global_brightness

        self.leds = [self.LED_START, 0, 0, 0] * self.num_led  # Buffer de pixels
        self.spi = spidev.SpiDev()  # Initialiser le périphérique SPI
        self.spi.open(bus, device)  # Ouvrir le port SPI 0, périphérique esclave (CS) 1
        # Augmenter un peu la vitesse pour que les LEDs soient peintes plus rapidement
        if max_speed_hz:
            self.spi.max_speed_hz = max_speed_hz

    def clock_start_frame(self):
        """Envoie une trame de début à la bande de LEDs.

        Cette méthode envoie une trame de début, indiquant à la LED réceptrice
        qu'elle doit mettre à jour sa propre couleur maintenant.
        """
        self.spi.xfer2([0] * 4)  # Trame de début, 32 bits zéro

    def clock_end_frame(self):
        """Envoie une trame de fin à la bande de LEDs.

        Comme expliqué ci-dessus, des données factices doivent être envoyées après
        la dernière information de couleur réelle pour que toutes les données
        puissent atteindre leur destination en aval.
        Le délai n'est pas aussi mauvais qu'avec l'exemple humain ci-dessus.
        Il n'est que de 1/2 bit par LED. C'est parce que la ligne d'horloge SPI
        doit être inversée.

        Disons qu'un bit est prêt sur la ligne de données SPI. L'expéditeur communique
        cela en basculant la ligne d'horloge. Le bit est lu par la LED
        et immédiatement transféré à la ligne de données de sortie. Quand l'horloge
        redescend du côté entrée, la LED basculera l'horloge vers le haut
        du côté sortie pour dire à la LED suivante que le bit est prêt.

        Après une LED l'horloge est inversée, et après deux LEDs elle est à nouveau
        synchronisée, mais un cycle en retard. Par conséquent, pour toutes les deux LEDs,
        un bit de délai s'accumule. Pour 300 LEDs, 150 bits supplémentaires doivent être
        alimentés à l'entrée de la LED un pour que les données puissent atteindre la dernière LED.

        En fin de compte, nous devons envoyer des bits de données arbitraires supplémentaires
        numLEDs/2, afin de déclencher numLEDs/2 changements d'horloge supplémentaires.
        Ce pilote envoie des zéros, ce qui a l'avantage de préparer partiellement ou
        complètement la LED un pour la prochaine mise à jour de la bande. Une version
        optimisée du pilote pourrait omettre la méthode "clockStartFrame" si assez de zéros
        ont été envoyés dans le cadre de "clockEndFrame".
        """

        self.spi.xfer2([0xFF] * 4)

        # Arrondir num_led/2 bits (ou num_led/16 octets)
        # for _ in range((self.num_led + 15) // 16):
        #    self.spi.xfer2([0x00])

    def set_pixel(self, led_num, red, green, blue, bright_percent=100):
        """Définit la couleur d'un pixel dans la bande de LEDs.

        Le pixel modifié n'est pas encore affiché sur la bande, il est seulement
        écrit dans le buffer de pixels. Les couleurs sont passées individuellement.
        Si la luminosité n'est pas définie, le paramètre de luminosité globale est utilisé.
        """
        if led_num < 0:
            return  # Le pixel est invisible, donc ignorer
        if led_num >= self.num_led:
            return  # encore une fois, invisible

        # Calculer la luminosité du pixel en pourcentage de la
        # luminosité globale définie. Arrondir au nombre entier le plus proche
        # car nous nous attendons à une certaine luminosité sauf si elle est définie à 0
        brightness = int(ceil(bright_percent * self.global_brightness / 100.0))

        # La trame de début de la LED est trois bits "1", suivis de 5 bits de luminosité
        ledstart = (brightness & 0b00011111) | self.LED_START

        start_index = 4 * led_num
        self.leds[start_index] = ledstart
        self.leds[start_index + self.rgb[0]] = red
        self.leds[start_index + self.rgb[1]] = green
        self.leds[start_index + self.rgb[2]] = blue

    def set_pixel_rgb(self, led_num, rgb_color, bright_percent=100):
        """Définit la couleur d'un pixel dans la bande de LEDs.

        Le pixel modifié n'est pas encore affiché sur la bande, il est seulement
        écrit dans le buffer de pixels.
        Les couleurs sont passées combinées (3 octets concaténés)
        Si la luminosité n'est pas définie, le paramètre de luminosité globale est utilisé.
        """
        self.set_pixel(
            led_num,
            (rgb_color & 0xFF0000) >> 16,
            (rgb_color & 0x00FF00) >> 8,
            rgb_color & 0x0000FF,
            bright_percent,
        )

    def rotate(self, positions=1):
        """Fait tourner les LEDs du nombre de positions spécifié.

        En traitant le tableau interne de LEDs comme un buffer circulaire,
        le faire tourner du nombre de positions spécifié. Le nombre pourrait être négatif,
        ce qui signifie tourner dans la direction opposée.
        """
        cutoff = 4 * (positions % self.num_led)
        self.leds = self.leds[cutoff:] + self.leds[:cutoff]

    def show(self):
        """Envoie le contenu du buffer de pixels à la bande.

        Todo: Plus de 1024 LEDs nécessite plus d'une opération xfer.
        """
        self.clock_start_frame()
        # xfer2 tue la liste, malheureusement. Donc elle doit être copiée d'abord
        # SPI prend jusqu'à 4096 entiers. Donc nous sommes bien pour jusqu'à 1024 LEDs.
        data = list(self.leds)
        while data:
            self.spi.xfer2(data[:32])
            data = data[32:]
        self.clock_end_frame()

    def cleanup(self):
        """Libérer le périphérique SPI; Appeler cette méthode à la fin"""

        self.spi.close()  # Fermer le port SPI


# -----------------------------------------------------------------------------

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

