# Tutoriel : LEDs en mode Phrase

Ce tutoriel explique comment configurer et utiliser les LEDs avec le mode Phrase de Wyoming Satellite.

## Vue d'ensemble

En mode Phrase, Wyoming Satellite enregistre des phrases complètes et détecte les mots de réveil à l'intérieur de ces phrases. Pour une meilleure expérience utilisateur, les LEDs peuvent être configurées pour indiquer visuellement les différents états du système.

## Événements disponibles

Le mode Phrase émet les événements suivants pour le contrôle des LEDs :

### 1. Détection du wake word
- **Événement** : `Detection`
- **Couleur** : Bleu
- **Durée** : 1 seconde
- **Description** : Indique qu'un mot de réveil a été détecté dans la phrase en cours

### 2. Début d'enregistrement de phrase
- **Événement** : `phrase-recording-start`
- **Couleur** : Violet
- **Durée** : Continue
- **Description** : Indique que l'enregistrement d'une nouvelle phrase a commencé

### 3. Fin d'enregistrement de phrase
- **Événement** : `phrase-recording-stop`
- **Couleur** : Vert
- **Durée** : 1 seconde
- **Description** : Indique que l'enregistrement de la phrase est terminé

### 4. Début de réponse de l'assistant
- **Événement** : `tts-start`
- **Couleur** : Orange
- **Durée** : Continue
- **Description** : Indique que l'assistant commence à répondre

### 5. Fin de réponse de l'assistant
- **Événement** : `tts-stop`
- **Couleur** : Éteint
- **Durée** : Continue
- **Description** : Indique que l'assistant a fini de répondre

### Événements supplémentaires
- **StreamingStarted** : Jaune (streaming audio vers le serveur)
- **StreamingStopped** : Éteint (arrêt du streaming)
- **VoiceStarted** : Jaune (début de reconnaissance vocale)
- **Transcript** : Vert (transcription reçue)
- **SatelliteConnected** : Clignotement vert (connexion établie)
- **SatelliteDisconnected** : Rouge (déconnexion)

## Configuration

### 1. Démarrer Wyoming Satellite en mode Phrase

```bash
# Utiliser le script existant
./script/run_phrase

# Ou configurer manuellement
python3 examples/phrase_service.py
```

### 2. Démarrer le service de LEDs

```bash
# Utiliser le script fourni
./script/run_phrase_leds

# Avec options
./script/run_phrase_leds --uri tcp://192.168.1.100:10701 --debug
```

### 3. Configuration des événements

Dans votre configuration Wyoming Satellite, vous pouvez définir des commandes personnalisées pour chaque événement :

```bash
# Exemple de configuration avec événements personnalisés
wyoming-satellite \
  --phrase \
  --phrase-buffer-seconds 10.0 \
  --phrase-silence-timeout 2.0 \
  --phrase-wake-word-timeout 5.0 \
  --event-uri tcp://127.0.0.1:10701 \
  --event-phrase-recording-start "echo 'Début phrase'" \
  --event-phrase-recording-stop "echo 'Fin phrase'" \
  --event-detection "echo 'Wake word détecté'" \
  --event-tts-start "echo 'Assistant répond'" \
  --event-tts-stop "echo 'Assistant terminé'"
```

## Matériel requis

### ReSpeaker 4mic HAT
- 12 LEDs APA102 (DotStar)
- GPIO 5 pour l'alimentation des LEDs
- SPI pour la communication avec les LEDs

### Dépendances Python
```bash
pip3 install gpiozero spidev wyoming
```

## Code d'exemple

Le service de LEDs `examples/phrase_leds_service.py` montre comment :

1. **Écouter les événements** du satellite
2. **Contrôler les LEDs** selon le type d'événement
3. **Gérer les couleurs** et durées d'affichage
4. **Logger les événements** pour le débogage

### Structure du code

```python
class PhraseLEDsEventHandler(AsyncEventHandler):
    async def handle_event(self, event: Event) -> bool:
        if Detection.is_type(event.type):
            self.color(_BLUE)  # Wake word détecté
        elif event.type == "phrase-recording-start":
            self.color(_PURPLE)  # Début d'enregistrement
        elif event.type == "phrase-recording-stop":
            self.color(_GREEN)  # Fin d'enregistrement
        elif event.type == "tts-start":
            self.color(_ORANGE)  # Assistant répond
        elif event.type == "tts-stop":
            self.color(_BLACK)  # Assistant terminé
        return True
```

## Dépannage

### LEDs ne s'allument pas
1. Vérifiez les connexions GPIO
2. Vérifiez que `gpiozero` et `spidev` sont installés
3. Vérifiez les permissions (utilisateur dans le groupe `gpio`)

### Événements non reçus
1. Vérifiez l'URI du service d'événements
2. Activez le mode debug : `--debug`
3. Vérifiez que Wyoming Satellite émet bien les événements

### Couleurs incorrectes
1. Vérifiez la configuration RGB dans `RGB_MAP`
2. Ajustez la luminosité avec `global_brightness`
3. Vérifiez l'ordre des couleurs (RGB, GRB, etc.)

## Personnalisation

### Modifier les couleurs
Éditez les constantes de couleur dans `phrase_leds_service.py` :

```python
_BLUE = (0, 0, 255)      # Wake word
_PURPLE = (128, 0, 128)  # Début phrase
_GREEN = (0, 255, 0)     # Fin phrase
_ORANGE = (255, 165, 0)  # Assistant
```

### Ajouter de nouveaux événements
1. Ajoutez le type d'événement dans `handle_event()`
2. Définissez la couleur et la durée
3. Ajoutez le logging approprié

### Modifier les durées
Ajustez les `await asyncio.sleep()` pour changer la durée d'affichage :

```python
await asyncio.sleep(2.0)  # 2 secondes au lieu de 1
```

## Intégration avec Home Assistant

Pour intégrer avec Home Assistant, vous pouvez :

1. **Créer des automations** basées sur les événements
2. **Utiliser les commandes d'événements** pour déclencher des actions
3. **Configurer des notifications** visuelles ou sonores
4. **Enregistrer les interactions** pour l'analyse

Exemple d'automation Home Assistant :

```yaml
automation:
  - alias: "Wake word détecté"
    trigger:
      - platform: event
        event_type: wyoming_satellite_detection
    action:
      - service: light.turn_on
        data:
          entity_id: light.respeaker_leds
          color_name: blue
          brightness: 255
```

## Support

Pour plus d'informations :
- [Documentation Wyoming Satellite](../README.md)
- [Exemples de configuration](../examples/)
- [Issues GitHub](https://github.com/rhasspy/wyoming-satellite/issues)

