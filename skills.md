# skills.md — Быстрые рецепты

## 1. Проверка синтаксиса (Python + Mini App JS)
```bash
cd /Users/bernat/Desktop/kufar_hunter_bot && python3 -m py_compile bot.py database.py kufar_api.py telegram_api.py webapp_ui.py kufar_filters.py
```
Если правился JS в `webapp_ui.py` — вытащить `<script>...</script>` во временный `.js` и прогнать `node --check`.

## 2. Изолированные unit-тесты (без риска для рабочей БД и чата)
- Всегда до импорта `bot` устанавливать:
  ```python
  import tempfile, database
  tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False); tmp.close()
  database.DB_FILE = tmp.name
  database.init_db()
  ```
- Мокать `TelegramClient` через `unittest.mock.MagicMock`, `fetch_ads` / `fetch_ad_details` через `unittest.mock.patch`.
- Для детерминированного теста Fast-Alert передавать `async_media=False` в `send_ad_notification`.

## 3. Диагностика пропусков через живой Kufar API
- Сравнить выдачу внутри бюджета (`prc=r:MIN,MAX&size=200`) и без потолка (`prc=r:MIN,999999999&size=100`) через `kufar_api.fetch_ads_with_total`.
- Проверить текущую категорию и параметры конкретного `ad_id` на `https://www.kufar.by/item/<ad_id>` через парсинг `__NEXT_DATA__` (`props.initialState.adView.data`).

## 4. Локальный поиск по крупным файлам (экономия токенов)
- Вместо чтения всего `bot.py` или `webapp_ui.py`:
  `grep -n "^def " bot.py` или `grep -n "cb:..." bot.py`, затем `read_file` точечно ±60 строк.

## 5. Деплой на Render
```bash
cd /Users/bernat/Desktop/kufar_hunter_bot && cp <changed_files> /Users/bernat/.gemini/antigravity/scratch/kufar_hunter_bot/ && git add <changed_files> && git commit -m "..." && git push origin main
```
