# Session Reaper

English | Русский (ниже)

Session Reaper is a hands-off Telegram bot that tracks how BTC/ETH behave during global trading sessions. It downloads 15m Binance data, slices it into sessions, builds 30d/365d stats, runs a simple directional backtest (with fees/slippage), and sends a clean alert at every session open in Europe/Warsaw time. It can also work without Telegram (console-only output).

## What it solves
- “How does the pair move during this session?” — average move and up/down/flat shares.
- “Is there a persistent bias?” — 30d/365d long/short/balance bias at a glance.
- “What if I trade the bias?” — backtest PnL with fees/slippage (no lookahead).
- Fully autonomous: fetches history, updates every minute, avoids duplicate alerts, can run console-only.

## Features
- Pairs: BTCUSDT, ETHUSDT (tweak in `config.py`).
- Sessions (UTC): Asia_Tokyo, Asia_Singapore, Asia_HongKong, Asia_Sydney, Europe_London, Europe_Frankfurt, US_NewYork, US_Chicago.
- Alerts at session open in Europe/Warsaw with 30d/365d bias, stats, and backtest PnL.
- Backtest realism: balance/margin/leverage + fees/slippage; no lookahead.
- State persistence: one alert per session per day.

## Quick start
```bash
# clone or download, then:
cd crypto-session-reaper-analyzer
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
export TELEGRAM_BOT_TOKEN="123:abc"   # required for Telegram
# export TELEGRAM_CHAT_ID="123456789"
# export SESSION_REAPER_DRY_RUN=1      # log only
# export SESSION_REAPER_LANG=en        # en/ru
# export SESSION_REAPER_CONSOLE=1      # force console-only

python -m session_reaper.runner
# test without sending: python -m session_reaper.runner --dry-run --once
# if TELEGRAM_BOT_TOKEN is missing, you’ll be prompted to use Telegram or console; language can be selected interactively
```

## Configuration
- `session_reaper/config.py`: pairs, sessions, thresholds, backtest params (balance/margin/leverage/fees/slippage), timing.
- Env vars:
  - `TELEGRAM_BOT_TOKEN` (required for Telegram)
  - `TELEGRAM_CHAT_ID` (optional; auto-resolves after /start if absent)
  - `SESSION_REAPER_DRY_RUN=1` — log only
  - `SESSION_REAPER_LANG=en|ru` — language (or `--lang`)
  - `SESSION_REAPER_CONSOLE=1` — force console-only
  - `BINANCE_BASE_URL` — override endpoint

## How it works
1. Downloads/updates local history (`session_reaper/data/store.py`).
2. Builds per-session returns (`session_reaper/analytics/sessions.py`).
3. Computes 30d/365d stats (`session_reaper/analytics/stats.py`).
4. Runs directional backtest with fees/slippage and no lookahead (`session_reaper/analytics/backtest.py`).
5. Renders a Telegram-style message (`session_reaper/reporting.py`) and sends via `session_reaper/notifications/telegram.py` (or prints to console).
6. Main loop (`session_reaper/runner.py`) repeats every minute, deduping alerts via `data_store/state.json`.

## Data & state
- Historical data and state live in `data_store/` (created at runtime). Keep it out of VCS.

---

## Session Reaper (Русский)

Автономный Telegram-бот (может работать и без Telegram), который показывает, как BTC/ETH ведут себя в разные биржевые сессии. Качает 15m-данные Binance, режет их по сессиям, считает статистику за 30/365 дней, прогоняет бэктест с учётом комиссий/слипа и шлёт аккуратные алерты при открытии каждой сессии (время Europe/Warsaw).

### Зачем
- Понять характер пары в конкретной сессии: средний ход и доли рост/падение/флэт.
- Оценить уклон: bias (лонг/шорт/баланс) за 30/365 дней.
- Проверить идею “торговать уклон”: PnL бэктеста с комиссиями/проскальзыванием.
- Работает автономно: качает историю, обновляет данные раз в минуту, не спамит дублями; может выводить только в консоль.

### Возможности
- Пары: BTCUSDT, ETHUSDT (меняются в `config.py`).
- Сессии (UTC): Asia_Tokyo, Asia_Singapore, Asia_HongKong, Asia_Sydney, Europe_London, Europe_Frankfurt, US_NewYork, US_Chicago.
- Уведомления в Europe/Warsaw: bias 30d/365d, статистика, бэктест PnL.
- Реалистичный бэктест: баланс/маржа/плечо + комиссии/слип; без “заглядывания вперёд”.
- Хранение состояния: одно уведомление на сессию в день.

### Быстрый старт
```bash
# клонируйте или скачайте репозиторий, затем:
cd crypto-session-reaper-analyzer
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
export TELEGRAM_BOT_TOKEN="123:abc"        # обязательно для Telegram
# export TELEGRAM_CHAT_ID="123456789"     # опционально
# export SESSION_REAPER_DRY_RUN=1          # только лог
# export SESSION_REAPER_LANG=ru            # ru/en
# export SESSION_REAPER_CONSOLE=1          # только консоль

python -m session_reaper.runner
# тест без отправки: python -m session_reaper.runner --dry-run --once
# если TELEGRAM_BOT_TOKEN не задан, при старте спросит: Telegram или консоль; язык можно выбрать интерактивно
```

### Настройка
- `session_reaper/config.py` — пары, сессии, пороги, параметры бэктеста (баланс/маржа/плечо/комсы/слип), тайминги.
- Переменные окружения:
  - `TELEGRAM_BOT_TOKEN` (для отправки в Telegram)
  - `TELEGRAM_CHAT_ID` (если не задать, возьмётся через getUpdates после /start)
  - `SESSION_REAPER_DRY_RUN=1` — не слать в Telegram, только логировать
  - `SESSION_REAPER_LANG=ru|en` — выбрать язык (или флаг `--lang`)
  - `SESSION_REAPER_CONSOLE=1` — принудительный консольный режим
  - `BINANCE_BASE_URL` — альтернативный эндпоинт

### Как устроено
1. Обновляет историю (15m) и сохраняет в `data_store/` (`session_reaper/data/store.py`).
2. Строит дневные срезы по сессиям (`session_reaper/analytics/sessions.py`).
3. Считает статистику 30d/365d (`session_reaper/analytics/stats.py`).
4. Бэктест без лукапа, с учётом комиссий/слипа (`session_reaper/analytics/backtest.py`).
5. Собирает текст уведомления (`session_reaper/reporting.py`), отправляет в Telegram (`session_reaper/notifications/telegram.py`) или выводит в консоль.
6. Основной цикл (`session_reaper/runner.py`) раз в минуту обновляет данные и шлёт алерты, учитывая состояние (`data_store/state.json`).

### Данные и состояние
- Рабочие файлы и состояние сохраняются в `data_store/` (создаётся при запуске). Держите его вне репозитория.
