# 🎰 Polymarket AI Trading Bot

> Bot de trading automatisé pour Polymarket utilisant une IA multi-agents pour analyser et prédire les marchés.

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## 📑 Table des matières

- [Fonctionnalités](#-fonctionnalités)
- [Architecture](#-architecture)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Utilisation](#-utilisation)
- [Stratégies](#-stratégies)
- [Risk Management](#-risk-management)
- [API Reference](#-api-reference)
- [Telegram](#-telegram)
- [Tests](#-tests)
- [Troubleshooting](#-troubleshooting)

---

## ✨ Fonctionnalités

| Feature | Description |
|---------|-------------|
| 🧠 **AI Brain** | Pipeline 4 agents (Data → Research → Analysis → Validation) |
| 📊 **4 Stratégies** | Momentum, Value, News Catalyst, Arbitrage |
| 📈 **Kelly Sizing** | Position sizing optimal avec Kelly Criterion |
| 🛡️ **Risk Management** | Trailing stops, cooldowns, limites d'exposition |
| 📱 **Telegram** | Notifications temps réel + commandes admin |
| 🔄 **Dry Run** | Mode simulation sans risque |
| 💾 **Persistance** | État sauvegardé en JSON (survit aux redémarrages) |

---

## 🏗 Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                         POLYMARKET BOT                              │
└────────────────────────────────────────────────────────────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   CONFIG     │      │   SERVICES   │      │  STRATEGIES  │
│              │      │              │      │              │
│ • config.py  │      │ • ai_brain/  │      │ • momentum   │
│ • models.py  │      │ • polymarket/│      │ • value      │
│ • prompts.py │      │ • scanner    │      │ • news       │
│              │      │ • signal     │      │ • arbitrage  │
└──────────────┘      │ • trade      │      └──────────────┘
                      │ • state      │
                      └──────────────┘
```

### 🧠 Pipeline AI Brain

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│ DATA AGENT  │────▶│  RESEARCH   │────▶│  ANALYSIS   │────▶│ VALIDATION  │
│             │     │   AGENT     │     │   AGENT     │     │   AGENT     │
├─────────────┤     ├─────────────┤     ├─────────────┤     ├─────────────┤
│ Gemini      │     │ Claude      │     │ Gemini      │     │ GPT-4o      │
│ Flash       │     │ Sonnet      │     │ Flash       │     │ Mini        │
├─────────────┤     ├─────────────┤     ├─────────────┤     ├─────────────┤
│ • Collecte  │     │ • Synthèse  │     │ • P(YES/NO) │     │ • Vérifie   │
│   news      │     │   faits     │     │ • Edge calc │     │   cohérence │
│ • Social    │     │ • Risques   │     │ • EV calc   │     │ • Anti-     │
│ • Market    │     │ • Timeline  │     │ • Kelly     │     │   halluc.   │
└─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
                                              │
                                              ▼
                                    ┌─────────────────┐
                                    │   PREDICTION    │
                                    ├─────────────────┤
                                    │ • probability   │
                                    │ • confidence    │
                                    │ • edge          │
                                    │ • expected_value│
                                    └─────────────────┘
```

### 🔄 Cycle de Trading

```
┌──────────────────────────────────────────────────────────────┐
│                    CYCLE (toutes les 5 min)                  │
└──────────────────────────────────────────────────────────────┘
     │
     ▼
[1. SCAN] ─────────▶ Gamma API ─────────▶ 10 marchés potentiels
     │                                         │
     ▼                                         ▼
[2. ANALYZE] ─────▶ AI Brain ───────────▶ Predictions + Edge
     │                                         │
     ▼                                         ▼
[3. SIGNAL] ──────▶ Strategies ─────────▶ Trading Signals
     │                                         │
     ▼                                         ▼
[4. EXECUTE] ─────▶ CLOB API ───────────▶ Orders Placed
     │                                         │
     ▼                                         ▼
[5. MANAGE] ──────▶ Trailing Stops ─────▶ Position Updates
     │
     ▼
[SAVE STATE] ─────▶ data/state.json
```

---

## 🚀 Installation

### Prérequis

- Python 3.10+
- Windows 10/11 (scripts .bat fournis)
- Compte OpenRouter (clé API)
- Compte Polymarket (optionnel pour dry run)

### Installation automatique

```bash
# Cloner le repo
git clone https://github.com/your-username/polymarket-bot.git
cd polymarket-bot

# Lancer l'installation
setup.bat
```

### Installation manuelle

```bash
# 1. Environnement virtuel
python -m venv venv
venv\Scripts\activate

# 2. Dépendances
pip install -r requirements.txt

# 3. Configuration
copy .env.example .env
# Éditer .env avec vos clés
```

---

## ⚙️ Configuration

### Configuration rapide (interactive)

```bash
configure_keys.bat
```

### Configuration manuelle (.env)

```env
# ============ OBLIGATOIRE ============
OPENROUTER_API_KEY=sk-or-v1-xxxxx

# ============ TRADING RÉEL ============
DRY_RUN=false                          # true = simulation

POLYMARKET_API_KEY=your_key
POLYMARKET_API_SECRET=your_secret
POLYMARKET_PASSPHRASE=your_passphrase

WALLET_PRIVATE_KEY=0x...
WALLET_ADDRESS=0x...

# ============ NOTIFICATIONS ============
TG_BOT_TOKEN=123456:ABC-xxxxx
TG_ADMIN_CHAT_ID=123456789

# ============ PARAMÈTRES TRADING ============
MAX_POSITION_SIZE_USDC=100
MAX_TOTAL_EXPOSURE_USDC=500
MIN_CONFIDENCE_THRESHOLD=0.70
SCAN_INTERVAL_SECONDS=300
```

### Paramètres de trading

| Paramètre | Défaut | Description |
|-----------|--------|-------------|
| `MAX_POSITION_SIZE_USDC` | 100 | Taille max par position |
| `MIN_POSITION_SIZE_USDC` | 10 | Taille min par position |
| `MAX_TOTAL_EXPOSURE_USDC` | 500 | Exposition totale max |
| `MAX_TOTAL_POSITIONS` | 10 | Nombre max de positions |
| `MIN_CONFIDENCE_THRESHOLD` | 0.70 | Confiance AI minimum |
| `DAILY_LOSS_LIMIT_USDC` | 100 | Perte max par jour |
| `COOLDOWN_AFTER_LOSS_SECONDS` | 3600 | Pause après grosse perte |

---

## 🎮 Utilisation

### Commandes principales

```bash
# Mode continu (boucle)
python main.py

# Un seul cycle (test)
python main.py --once

# Voir les logs en temps réel
type logs\bot.log
```

### Structure des logs

```
logs/
└── bot.log          # Logs principal

data/
└── state.json       # État persisté (positions, P&L)
```

---

## 📊 Stratégies

### 1. Momentum Strategy
```
Principe: Suit les tendances fortes confirmées par l'AI
Entrée:   Prix en mouvement >5% sur 24h
Edge min: 3%
Sizing:   Standard Kelly
```

### 2. Value Strategy
```
Principe: Trouve les marchés sous-évalués
Entrée:   AI détecte edge >8%
Edge min: 8%
Sizing:   Kelly augmenté (plus confiant)
```

### 3. News Catalyst Strategy
```
Principe: Trade les events/breaking news
Entrée:   Catalyst récent détecté
Edge min: 6%
Sizing:   Kelly réduit (volatilité)
```

### 4. Arbitrage Strategy
```
Principe: Exploite les inefficiences (YES + NO ≠ 1)
Entrée:   Spread >2%
Edge min: 2%
Sizing:   Maximum (risque faible)
```

---

## 🛡️ Risk Management

### Trailing Stops Progressifs

```
Profit atteint → Floor garanti
──────────────────────────────
     +20%     →    +10%
     +30%     →    +20%
     +50%     →    +35%
```

### Cooldowns

- **Global**: Pause 1h après perte > seuil
- **Par catégorie**: Pause catégorie après série de pertes
- **Daily limit**: Stop si perte > limite journalière

### Position Sizing (Kelly)

```python
Kelly = (P × odds - Q) / odds

# Exemple:
# P(win) = 70%, Prix = 0.50, Odds = 1.0
# Kelly = (0.70 × 1.0 - 0.30) / 1.0 = 0.40 = 40%
# Avec fraction 0.25: 40% × 0.25 = 10% du capital
```

---

## 📡 API Reference

### Polymarket APIs utilisées

| API | Usage | Endpoint |
|-----|-------|----------|
| **Gamma** | Discovery marchés | `gamma-api.polymarket.com` |
| **CLOB** | Trading | `clob.polymarket.com` |

### OpenRouter Models

| Agent | Model | Raison |
|-------|-------|--------|
| Data | `gemini-2.0-flash` | Rapide, parsing |
| Research | `claude-3.5-sonnet` | Raisonnement |
| Analysis | `gemini-2.0-flash` | Calculs rapides |
| Validation | `gpt-4o-mini` | Vérification |

---

## 📱 Telegram

### Commandes disponibles

| Commande | Description |
|----------|-------------|
| `/start` | Message de bienvenue |
| `/status` | État du bot |
| `/positions` | Positions ouvertes |
| `/pnl` | P&L session |
| `/stop` | Pause trading |
| `/resume` | Reprendre |
| `/help` | Aide |

### Notifications automatiques

- 🆕 Nouveau trade ouvert
- 🟢/🔴 Position fermée (+ P&L)
- 🔔 Signal détecté
- ⚠️ Alertes de risque
- 📊 Rapport quotidien

---

## 🧪 Tests

```bash
# Lancer tous les tests
pytest tests/ -v

# Tests spécifiques
pytest tests/test_complete.py -v

# Avec couverture
pytest tests/ --cov=. --cov-report=html
```

---

## 🔧 Troubleshooting

### Erreurs courantes

| Erreur | Solution |
|--------|----------|
| `ModuleNotFoundError` | `pip install -r requirements.txt` |
| `OPENROUTER_API_KEY missing` | Configurer `.env` |
| `Rate limit exceeded` | Attendre ou upgrade OpenRouter |
| `Insufficient funds` | Ajouter USDC sur Polymarket |

### Vérifier la configuration

```bash
# Tester les imports
python -c "from main import PolymarketBot; print('OK')"

# Tester l'API Gamma
python -c "import asyncio; from services.polymarket.gamma_client import GammaAPIClient; asyncio.run(GammaAPIClient().health_check())"
```

---

## 📄 License

MIT License - Voir [LICENSE](LICENSE)

---

## ⚠️ Disclaimer

Ce bot est fourni à titre éducatif. Le trading comporte des risques de perte financière. Utilisez toujours le mode `DRY_RUN=true` pour tester avant de trader avec de l'argent réel. L'auteur n'est pas responsable des pertes financières.

---

## 🤝 Contributing

1. Fork le projet
2. Créer une branche (`git checkout -b feature/amazing`)
3. Commit (`git commit -m 'Add amazing feature'`)
4. Push (`git push origin feature/amazing`)
5. Ouvrir une Pull Request

---

**Made with ❤️ and 🤖 AI**
