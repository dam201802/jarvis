# Wyoming Satellite - Mode Phrase

Satellite vocal distant utilisant le [protocole Wyoming](https://github.com/rhasspy/wyoming) en mode phrase uniquement.

* Fonctionne avec [Home Assistant](https://www.home-assistant.io/integrations/wyoming)
* Détection locale de mots de réveil avec [services Wyoming](https://github.com/rhasspy/wyoming#wyoming-projects)
* Améliorations audio avec [webrtc](https://github.com/rhasspy/webrtc-noise-gain/)
* Buffering de phrases complètes pour une reconnaissance vocale plus naturelle

Ce projet a été nettoyé pour ne supporter que le mode phrase, qui permet une interaction vocale plus naturelle en bufferisant les phrases complètes et en détectant les mots de réveil à l'intérieur.

Video tutorials:

* [Wyoming Voice Satellite with ChatGPT](https://www.youtube.com/watch?v=eTKgc0YDCwE)
* [Local ChatGPT Voice Assistant](https://www.youtube.com/watch?v=pAKqKTkx5X4)

[![An open standard from the Open Home Foundation](https://www.openhomefoundation.org/badges/ohf-open-standard.png)](https://www.openhomefoundation.org/)
---

Requires:

* Python 3.7+ (tested on 3.9+)
* A microphone

## Installation

Install the necessary system dependencies:

``` sh
sudo apt-get install python3-venv python3-pip
```

Then run the install script:

``` sh
script/setup
```

The examples below uses `alsa-utils` to record and play audio:

``` sh
sudo apt-get install alsa-utils
```


## Mode Phrase - Détection de Mots de Réveil Locale

Installez un service de détection de mots de réveil, comme [wyoming-openwakeword](https://github.com/rhasspy/wyoming-openwakeword/) et démarrez-le :

``` sh
cd wyoming-openwakeword/
script/run \
  --uri 'tcp://0.0.0.0:10400' \
  --preload-model 'ok_nabu'
```

Ajoutez `--debug` pour afficher des logs supplémentaires. Voir `--help` pour plus d'informations.

Mots de réveil inclus :

* `ok_nabu`
* `hey_jarvis`
* `alexa`
* `hey_mycroft`
* `hey_rhasspy`

Des [mots de réveil entraînés par la communauté](https://github.com/fwartner/home-assistant-wakewords-collection) sont également disponibles et peuvent être inclus avec `--custom-model-dir <DIR>` où `<DIR>` contient des fichiers `.tflite`.

## Buffering de Phrases

Le satellite peut bufferiser des phrases complètes et détecter les mots de réveil à l'intérieur, permettant des patterns de parole plus naturels :

``` sh
cd wyoming-satellite/
script/run_phrase \
  --name 'Mon Satellite' \
  --uri 'tcp://0.0.0.0:10700' \
  --mic-command 'arecord -r 16000 -c 1 -f S16_LE -t raw' \
  --snd-command 'aplay -r 22050 -c 1 -f S16_LE -t raw' \
  --wake-uri 'tcp://127.0.0.1:10400' \
  --wake-word-name 'ok_nabu' \
  --phrase \
  --phrase-buffer-seconds 10.0 \
  --phrase-silence-timeout 2.0
```

Ce mode fonctionne en :
1. Bufferisant continuellement l'audio dans un buffer circulaire
2. Détectant les mots de réveil en temps réel dans l'audio bufferisé
3. Quand le silence est détecté, vérifiant si un mot de réveil a été trouvé dans la phrase
4. Si un mot de réveil a été détecté, streamant la phrase complète vers Home Assistant

Cela permet une parole naturelle comme "Hey assistant, allume les lumières" sans nécessiter une pause après le mot de réveil.

Voir [le tutoriel de buffering de phrases](docs/tutorial_phrase.md) pour les options de configuration détaillées.

## Sons

Vous pouvez jouer un fichier WAV quand le mot de réveil est détecté et quand la reconnaissance vocale est terminée :

* `--awake-wav <WAV>` - joué quand le mot de réveil est détecté
* `--done-wav <WAV>` - joué quand la commande vocale est terminée
* `--timer-finished-wav <WAV>` - joué quand un timer se termine

Si vous voulez jouer des fichiers audio autres que WAV, utilisez les [commandes d'événements](#event-commands). Spécifiquement, `--detection-command` pour remplacer `--awake-wav` et `--transcript-command` pour remplacer `--done-wav`.

Le son de fin de timer peut être répété avec `--timer-finished-wav-repeat <repeats> <delay>` où `<repeats>` est le nombre de fois à répéter le WAV, et `<delay>` est le nombre de secondes à attendre entre les répétitions.

## Améliorations Audio

Installez les dépendances pour webrtc :

``` sh
.venv/bin/pip3 install 'webrtc-noise-gain==1.2.3'
```

Lancez le satellite avec contrôle automatique du gain et suppression du bruit :

``` sh
script/run_phrase \
  ... \
  --mic-auto-gain 5 \
  --mic-noise-suppression 2
```

Le contrôle automatique du gain est entre 0-31 dbFS, 31 étant le plus fort.
La suppression du bruit est de 0-4, avec 4 étant la suppression maximale (peut causer de la distorsion audio).

Vous pouvez aussi utiliser `--mic-volume-multiplier X` pour multiplier tous les échantillons audio par `X`. Par exemple, utiliser 2 pour `X` doublera le volume du microphone (mais peut causer de la distorsion audio). Le `--snd-volume-multiplier` correspondant fait la même chose pour la lecture audio.

## Commandes d'Événements

Les satellites peuvent répondre aux événements du serveur en exécutant des commandes :

* `--startup-command` - exécuté quand le satellite démarre (pas de stdin)
* `--detect-command` - la détection de mot de réveil a commencé, mais pas encore détecté (pas de stdin)
* `--streaming-start-command` - l'audio a commencé à streamer vers le serveur (pas de stdin)
* `--streaming-stop-command` - l'audio a arrêté de streamer vers le serveur (pas de stdin)
* `--detection-command` - le mot de réveil est détecté (nom du mot de réveil sur stdin)
* `--transcript-command` - la transcription speech-to-text est retournée (texte sur stdin)
* `--stt-start-command` - l'utilisateur a commencé à parler (pas de stdin)
* `--stt-stop-command` - l'utilisateur a arrêté de parler (pas de stdin)
* `--synthesize-command` - le texte text-to-speech est retourné (texte sur stdin)
* `--tts-start-command` - la réponse text-to-speech a commencé à streamer depuis le serveur (pas de stdin)
* `--tts-stop-command` - la réponse text-to-speech a arrêté de streamer depuis le serveur. Peut encore être joué par le service snd (pas de stdin)
* `--tts-played-command` - l'audio text-to-speech a fini de jouer (pas de stdin)
* `--error-command` - une erreur a été envoyée depuis le serveur (texte sur stdin)
* `--connected-command` - le satellite s'est connecté au serveur
* `--disconnected-command` - le satellite s'est déconnecté du serveur
* `--timer-started-command` - un nouveau timer a démarré (json sur stdin)
* `--timer-updated-command` - le timer a été mis en pause/repris ou a du temps ajouté/supprimé (json sur stdin)
* `--timer-cancelled-command` - le timer a été annulé (id du timer sur stdin)
* `--timer-finished-command` - le timer s'est terminé (id du timer sur stdin)

Pour des scénarios plus avancés, utilisez un service d'événements (`--event-uri`). Voir `wyoming_satellite/example_event_client.py` pour un client de base qui ne fait que logger les événements.

# Licence

MIT

Based on wyoming-satellite from rhasspy : https://github.com/rhasspy/wyoming-satellite