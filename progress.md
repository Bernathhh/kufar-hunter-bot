# progress.md — Журнал изменений

Формат: `Дата | Коммит | Изменение | Проверка`

- **2026-12-27** | `deploy` | `Dockerfile`, `bot.py`, `README.md`: добавлена поддержка Hugging Face Spaces (`chmod a+rwX /app` для non-root UID 1000, авто-порт `7860` по `SPACE_ID`, YAML-шапка `sdk: docker` в `README.md`). | `py_compile`, `unittest test_spec.py` (6/6 OK).
- **2026-12-15** | `ui` | `webapp_ui.py`: чистый нативный Telegram/iOS-редизайн Mini App (убраны фиолетовые градиенты, неоновые тени, плашки `.title-ic`; нативный `UISegmentedControl`, drag-handle на модалках, плоские чипы, темная/светлая тема для тостов). | `py_compile`, `jsc` (OK), `unittest test_spec.py` (6/6 OK).
- **2026-12-15** | `fix` | `database.py`, `kufar_api.py`, `bot.py`: закрытие SQLite-соединений (`@contextmanager` + WAL), `Lock` для `_MARKET_CACHE`, адаптивный backoff при 429/ошибках Kufar, проверка `total_queries` на старте и fallback при сбое `edit_message_text` текстового бэкапа. | `py_compile`, `unittest test_spec.py` (6/6 OK, 0 ResourceWarning).
- **2026-12-12** | `fix` | `kufar_api.py`: исправлен `NameError: name 'user_prc' is not defined` в `compute_market_analysis` (`bool(params.get("prc"))`). | `py_compile`, `unittest test_spec.py` (6/6 OK), smoke-тест `compute_market_analysis`.
- **2026-12-09** | `ce89fbb` | В `agent.md` добавлен запрет на изменение тестов (`test_spec.py`) без прямого разрешения пользователя. | `py_compile` + `unittest test_spec.py` (6/6 OK).
- **2026-12-09** | `6a0f8a4` | Добавлен постоянный автотест по спецификации `test_spec.py` (6 тест-кейсов, офлайн); в `agent.md`/`skills.md` закреплён обязательный прогон перед каждым пушем. | `py_compile` + `unittest test_spec.py` (6/6 OK).
- **2026-12-09** | `3de012f` | Добавлены компактные `agent.md`, `spec.md`, `plan.md`, `progress.md`, `skills.md` для экономии контекста и единой памяти проекта. | Актуально по коду и `git log`.
- **2026-12-02** | `ec95180` | `kufar_api.py`, `bot.py`: добавлен `get_cached_market_median` (анализ рынка вынесен после отправки пуша), устойчивый fallback при сбое `unbounded`-запроса, `make_ad_keyboard_for_ad` с кнопкой `⚡ Заберу сразу` и `Открыть / Написать ↗` на всю ширину. | `py_compile`, 3/3 unit-теста (`TestMaxSpeedImprovements`).
- **2026-12-02** | `b452828` | `bot.py`: в `_run_batch_ad_output` лимит одиночной выгрузки «В чат» расширен с 3 до 30 объявлений (`size=200`), сохранение `list_time`. | `py_compile`, unit-тест `TestBatchOutput`.
- **2026-12-02** | `70e02ea` | `database.py`, `bot.py`, `webapp_ui.py`: добавлен `last_list_time` в `seen_ads` и `get_ad_seen_state`, параллельный двухсрезовый опрос `_fetch_ads_for_monitoring` (`bounded-200 + unbounded-100`), уведомления о поднятии `repost`, перевод сида на `mark_ads_seen_batch`. | `py_compile`, 2/2 unit-теста (`TestPriceDropAndRepostFixes`).
- **2026-11-25** | `e9222d4` | `database.py`, `bot.py`, `webapp_ui.py`: режим «Молния» (`fast_alert` + фоновый `_deliver_fast_media`), `favorites_tracker_loop` в отдельном потоке, `ThreadPoolExecutor` в `hunter_loop`, интервалы `5–10` сек и `priority_mode` (`hot`/`only_hot`/`off`). | `py_compile`, `node --check`, 5/5 unit-тестов (`TestFullSuite`).
- **2026-11-25** | `984a397` | `bot.py`, `telegram_api.py`: одноэкранная карточка под альбомом, `copy_text`, `normalize_by_phone`/`resolve_phone_info`, HTTP 400 `copy_text` fallback. | `py_compile`, 6/6 unit-тестов (`TestQuickContactCard`).
- **2026-11-24** | `d2328bc` | `bot.py`, `webapp_ui.py`: упрощение меню чата, ограничение пакетного вывода, аккордеоны в Mini App. | —
- **2026-11-24** | `755353d` | `bot.py`, `database.py`, `telegram_api.py`, `webapp_ui.py`: плановые бэкапы 1–4 раза в день, обновление документа на месте (`editMessageMedia`). | —
- **2026-11-24** | `042665c` | `kufar_filters.py`, `kufar_api.py`, `webapp_ui.py`, `bot.py`: динамические подкатегории/фильтры Kufar и полная рыночная аналитика цен. | —
- **2026-11-24** | `f723b61` | `bot.py`, `database.py`, `kufar_api.py`, `webapp_ui.py`: умные фильтры сделок, CRM Избранного, полировка под iPhone 12 mini. | —
- **2026-11-24** | `853a4b1` | `bot.py`, `webapp_ui.py`: скрытие статистики сервера, пользователей и интервала от не-админов. | —
