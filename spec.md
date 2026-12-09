# spec.md — Техническая спецификация

## Стек и деплой
- **Runtime:** Python 3.11 stdlib (`urllib`, `sqlite3`, `http.server`, `threading`, `concurrent.futures`). Zero external packages.
- **БД:** SQLite (`database.DB_FILE = kufar_hunter.db`, `timeout=15.0`, `PRAGMA busy_timeout=5000`).
- **Хостинг:** Render (`Dockerfile` -> `python bot.py`), keep-alive pinger + health server на `PORT`.
- **Env:** `BOT_TOKEN`, `ADMIN_CHAT_ID`, `WEBAPP_URL` / `RENDER_EXTERNAL_URL`, `KUFAR_BEARER_TOKEN` (опц., скрытые телефоны), `PORT`.

## Модули
| Файл | Назначение |
|---|---|
| `bot.py` | Точка входа, `hunter_loop`, `favorites_tracker_loop`, `telegram_listener`, форматирование карточек, колбэки |
| `kufar_api.py` | Парсинг URL Kufar, Search API (`fetch_ads_with_total`), детали/фото (`__NEXT_DATA__`), рыночная медиана (`_MARKET_CACHE`) |
| `kufar_filters.py` | Каталог категорий/подкатегорий (`kufar_categories_tree.json`) и динамических фильтров Kufar |
| `database.py` | SQLite CRUD, настройки пользователя, облачный экспорт/импорт (`export_database_state` / `import_database_state`) |
| `telegram_api.py` | Telegram Bot API клиент + fallback при HTTP 400 на `copy_text` + `editMessageMedia` |
| `webapp_ui.py` | HTTP REST API + встроенный HTML/CSS/JS Telegram Mini App (адаптирован под iPhone 12 mini) |
| `config.py` | Загрузка `config.json` + переопределение из env |
| `test_spec.py` | Офлайн автотесты по спецификации (`unittest`, временная БД, моки Telegram/Kufar, JS `node --check`) |

## Схема SQLite (`database.py`)
- `queries(id, chat_id, name, params_json, meta_json, is_active, created_at)` — `meta_json`: `stop_words`, `plus_words`, `only_bargain_pct`, `private_only`, `silent_query`, `filter_labels`.
- `seen_ads(ad_id, query_id, last_price_byn, last_price_usd, last_list_time, seen_at)` — история цен и `list_time` для детекта скидок и поднятий.
- `users`, `blacklisted_ads`, `blacklisted_sellers`, `stop_words`, `favorites` (CRM: `status`, `note`, `is_closed`), `price_history`, `settings` (`check_interval_seconds`, `fast_alert_<cid>`, `priority_mode_<cid>`, `silent_<cid>`, `backup_freq`, `paused_<cid>`).

## Ключевые механизмы
1. **Мониторинг (`bot.py`):**
   - `hunter_loop`: интервал `5–600` сек (в UI: `5, 10, 15, 30, 60, 120`), параллельный пул до 4 воркеров. `favorites_tracker_loop` в отдельном потоке (каждые 900с).
   - `_fetch_ads_for_monitoring`: при заданном `max_budget` параллельно тянет `bounded (size=200)` + `unbounded (size=100)`, иначе `size=150`. Старые лоты при падении цены в бюджет не вытесняются дорогими.
   - `check_single_query`: медиана до отправки берётся мгновенно через `get_cached_market_median` (или `calculate_market_stats`), полный `compute_market_analysis` и `record_price_history` — после цикла отправки (кроме `only_bargain_pct > 0`).
   - Детект событий: `new` (включая старые лоты, впервые упавшие в бюджет), `price_change` (`|diff| >= 1 BYN`), `repost` (`list_time` новее `>= 60` сек).
   - Начальный сид в боте и Mini App через `mark_ads_seen_batch` (`size=200`) с ценами и `list_time`.
2. **Уведомления и отклик:**
   - `fast_alert=True` (по умолч.): сначала текстовая одноэкранная карточка + `make_ad_keyboard_for_ad`, затем `_deliver_fast_media` в фоне досылает фото без звука и дописывает телефон.
   - `make_ad_keyboard`: кнопка `Открыть / Написать ↗` + два `copy_text` (`📋 Мой шаблон`, `⚡ Заберу сразу`) + `📞 Скопировать тел` + Избранное/ЧС/Бан. Телефон в тексте без `<code>` для тапа на iOS.
   - `priority_mode`: `hot` (пробой тишины для `+слов`, `<= -18%` от медианы, `-10%+` цены), `only_hot` (обычные всегда тихо), `off`.
3. **Бэкапы:** локальный `backup_state.json` + плановый Telegram Cloud (1–4 раза/день в `BACKUP_SCHEDULES`), обновление документа на месте (`editMessageMedia`). `seen_ads` в бэкап не входит.
