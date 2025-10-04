# Phrase Buffering Tutorial

Ce tutoriel explique comment utiliser le mode de buffering de phrases du Wyoming Satellite, qui permet d'écouter des phrases complètes et de détecter le wake word à l'intérieur de ces phrases.

## Fonctionnement

Le mode phrase buffering fonctionne différemment du mode wake word traditionnel :

1. **Buffering continu** : Le système enregistre en continu l'audio dans un buffer circulaire
2. **Détection du wake word** : Le wake word est détecté en temps réel dans le flux audio
3. **Complétion de phrase** : Quand une période de silence est détectée, la phrase est considérée comme complète
4. **Envoi conditionnel** : Si un wake word a été détecté dans la phrase, la phrase complète est envoyée à Home Assistant

## Avantages

- **Pas de pause nécessaire** : Vous pouvez parler naturellement sans attendre après le wake word
- **Phrases complètes** : Le système capture la phrase entière, pas seulement ce qui suit le wake word
- **Détection plus naturelle** : Fonctionne mieux avec des commandes naturelles comme "Hey assistant, allume la lumière"

## Configuration

### Prérequis

- Un service de détection de wake word local (comme wyoming-openwakeword)
- Wyoming Satellite avec le mode phrase activé

### Paramètres

```bash
--phrase                                    # Active le mode phrase buffering
--phrase-buffer-seconds 10.0               # Durée maximale du buffer (secondes)
--phrase-silence-timeout 2.0               # Silence avant phrase complète (secondes)
--phrase-wake-word-timeout 5.0             # Timeout pour détection wake word (secondes)
```

### Exemple de commande

```bash
script/run_phrase \
  --wake-word-name "ok_nabu" \
  --phrase-buffer-seconds 15.0 \
  --phrase-silence-timeout 3.0
```

## Utilisation

1. **Démarrez le service de wake word** :
   ```bash
   cd wyoming-openwakeword/
   script/run --uri 'tcp://0.0.0.0:10400' --preload-model 'ok_nabu'
   ```

2. **Démarrez le satellite en mode phrase** :
   ```bash
   cd wyoming-satellite/
   script/run_phrase
   ```

3. **Parlez naturellement** :
   - "Hey assistant, allume la lumière du salon"
   - "Ok nabu, quelle est la météo aujourd'hui ?"
   - "Assistant, règle le volume à 50%"

## Configuration avancée

### Ajustement des timeouts

- **`--phrase-silence-timeout`** : Plus court = phrases plus courtes, plus long = phrases plus longues
- **`--phrase-wake-word-timeout`** : Plus court = détection plus rapide, plus long = plus de temps pour détecter
- **`--phrase-buffer-seconds`** : Plus grand = plus de mémoire utilisée, plus petit = phrases tronquées possibles

### Debug

Activez le mode debug pour voir les logs détaillés :

```bash
script/run_phrase --debug
```

### Enregistrement audio

Pour déboguer, vous pouvez enregistrer l'audio :

```bash
script/run_phrase --debug-recording-dir /tmp/audio_debug
```

## Comparaison avec les autres modes

| Mode | Détection | Streaming | Utilisation |
|------|-----------|-----------|-------------|
| **Always** | Serveur | Continu | Tests, développement |
| **VAD** | Local (parole) | Après parole | Économie de bande passante |
| **Wake** | Local (wake word) | Après wake word | Usage traditionnel |
| **Phrase** | Local (wake word dans phrase) | Phrase complète | Usage naturel |

## Dépannage

### Le wake word n'est pas détecté

- Vérifiez que le service de wake word fonctionne
- Ajustez `--phrase-wake-word-timeout`
- Vérifiez la qualité audio du microphone

### Les phrases sont tronquées

- Augmentez `--phrase-buffer-seconds`
- Réduisez `--phrase-silence-timeout`

### Trop de faux positifs

- Ajustez la sensibilité du service de wake word
- Augmentez `--phrase-silence-timeout`

## Exemples d'utilisation

### Commande simple
```
Vous : "Hey assistant, allume la lumière"
Système : Détecte "assistant" → Envoie "Hey assistant, allume la lumière"
```

### Commande complexe
```
Vous : "Ok nabu, peux-tu allumer la lumière du salon et régler la température à 22 degrés"
Système : Détecte "nabu" → Envoie la phrase complète
```

### Commande sans wake word
```
Vous : "Allume la lumière du salon"
Système : Aucun wake word détecté → Ignore la phrase
```
