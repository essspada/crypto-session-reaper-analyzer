# Session Reaper

[English](README.md) | Русский

Автономный Telegram-бот, который показывает, как BTC/ETH ведут себя в разные биржевые сессии. Качает 15m-данные Binance, режет их по сессиям, считает статистику за 30/365 дней, прогоняет бэктест с учётом комиссий/слипа и шлёт аккуратные алерты при открытии каждой сессии (время Europe/Warsaw).

## Зачем
- Понять характер пары в конкретной сессии: средний ход и доли рост/падение/флэт.
- Оценить уклон: краткий bias (лонг/шорт/баланс) за 30/365 дней.
- Проверить идею “торговать уклон”: PnL бэктеста с комиссиями/проскальзыванием.
- Работает автономно: качает историю, обновляет данные раз в минуту, не спамит дублями.

## Возможности
- Пары: BTCUSDT, ETHUSDT (меняются в `config.py`).
- Сессии (UTC): Asia_Tokyo, Asia_Singapore, Asia_HongKong, Asia_Sydney, Europe_London, Europe_Frankfurt, US_NewYork, US_Chicago.
- Уведомления в Europe/Warsaw: bias 30d/365d, статистика, бэктест PnL.
- Реалистичный бэктест: баланс/маржа/плечо + комиссии/слип; без “заглядывания вперёд”.
- Хранение состояния: одно уведомление на сессию в день.

## Быстрый запуск
```bash
# клонируйте или скачайте репозиторий, затем:
cd crypto-session-reaper-analyzer
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
export TELEGRAM_BOT_TOKEN="123:abc"        # обязательно
# export TELEGRAM_CHAT_ID="123456789"     # опционально
# export SESSION_REAPER_DRY_RUN=1          # лог вместо отправки

python -m session_reaper.runner
# тест без отправки: python -m session_reaper.runner --dry-run --once
# если TELEGRAM_BOT_TOKEN не задан, сообщения выводятся только в консоль
```

## Настройка
- `session_reaper/config.py` — пары, сессии, пороги, параметры бэктеста (баланс/маржа/плечо/комсы/слип), тайминги.
- Переменные окружения:
  - `TELEGRAM_BOT_TOKEN` (обязательно)
  - `TELEGRAM_CHAT_ID` (если не задать, возьмётся через getUpdates после /start)
  - `SESSION_REAPER_DRY_RUN=1` — не слать в Telegram, только логировать
  - `BINANCE_BASE_URL` — альтернативный эндпоинт

## Как устроено
1. Обновляет историю (15m) и сохраняет в `data_store/` (`session_reaper/data/store.py`).
2. Строит дневные срезы по сессиям (`session_reaper/analytics/sessions.py`).
3. Считает статистику 30d/365d (`session_reaper/analytics/stats.py`).
4. Бэктест без лукапа, с учётом комиссий/слипа (`session_reaper/analytics/backtest.py`).
5. Собирает текст уведомления (`session_reaper/reporting.py`), отправляет в Telegram (`session_reaper/notifications/telegram.py`).
6. Основной цикл (`session_reaper/runner.py`) раз в минуту обновляет данные и шлёт алерты, учитывая состояние (`data_store/state.json`).

## Данные и состояние
- Рабочие файлы и состояние сохраняются в `data_store/` (создаётся при запуске). Держите его вне репозитория.
