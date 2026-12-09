#!/usr/bin/env python3
"""
Automated specification test suite for Kufar Hunter Bot (spec.md).
Runs offline in <0.1s against an isolated temporary SQLite DB with mocked Telegram & Kufar HTTP calls.
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import warnings
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

warnings.simplefilter("ignore", ResourceWarning)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

import database  # noqa: E402

_TMP_DB = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_TMP_DB.close()
database.DB_FILE = _TMP_DB.name
database.init_db()

import kufar_api  # noqa: E402
import telegram_api  # noqa: E402
import bot  # noqa: E402
import webapp_ui  # noqa: E402


class TestKufarHunterSpec(unittest.TestCase):
    def setUp(self):
        database.DB_FILE = _TMP_DB.name
        bot.AD_DATA_CACHE.clear()
        bot.AD_PHOTOS_CACHE.clear()
        bot.AD_MESSAGES_MAP.clear()
        bot.LAST_PH_SNAPSHOT.clear()
        kufar_api._MARKET_CACHE.clear()

        self.call_order = []
        self.tg = MagicMock()

        def track_msg(*args, **kwargs):
            txt = kwargs.get("text") if "text" in kwargs else args[1]
            self.call_order.append(("send_message", kwargs.get("disable_notification"), txt))
            return {"message_id": 100 + len(self.call_order)}

        def track_album(*args, **kwargs):
            self.call_order.append(("send_media_group", kwargs.get("disable_notification"), None))
            return [{"message_id": 200}, {"message_id": 201}]

        def track_photo(*args, **kwargs):
            self.call_order.append(("send_photo", kwargs.get("disable_notification"), None))
            return {"message_id": 300}

        self.tg.send_message.side_effect = track_msg
        self.tg.send_media_group.side_effect = track_album
        self.tg.send_photo.side_effect = track_photo

    @classmethod
    def tearDownClass(cls):
        if os.path.exists(_TMP_DB.name):
            os.unlink(_TMP_DB.name)

    def test_01_database_schema_settings_and_backup_roundtrip(self):
        cid = 70001
        self.assertTrue(database.get_user_fast_alert(cid))
        self.assertEqual(database.get_user_priority_mode(cid), "hot")

        database.set_user_fast_alert(cid, False)
        database.set_user_priority_mode(cid, "only_hot")
        qid = database.add_query(cid, "TestQ", {"cat": "5040", "prc": "r:100000,220000"})
        database.mark_ads_seen_batch(qid, [
            {"ad_id": 11, "price_byn": 1950.0, "price_usd": 600.0, "list_time": "2026-12-01T10:00:00Z"}
        ])
        is_s, p_byn, _, lt = database.get_ad_seen_state(qid, 11)
        self.assertTrue(is_s)
        self.assertEqual(p_byn, 1950.0)
        self.assertEqual(lt, "2026-12-01T10:00:00Z")

        exported = database.export_database_state()
        self.assertEqual(exported["settings"].get(f"fast_alert_{cid}"), "0")
        self.assertEqual(exported["settings"].get(f"priority_mode_{cid}"), "only_hot")

    def test_02_phone_normalization_keyboard_and_copy_text_limit(self):
        self.assertEqual(bot.normalize_by_phone("8 (029) 123-45-67"), "+375291234567")
        self.assertEqual(bot.normalize_by_phone("+7 999 111 22 33"), "+79991112233")
        self.assertIsNone(bot.normalize_by_phone("12345"))

        ad = {
            "ad_id": 70002,
            "subject": "PS5 Slim",
            "ad_link": "https://www.kufar.by/item/70002",
            "seller": "Антон",
            "phone": "80331112233",
        }
        e164, label = bot.resolve_phone_info(ad, "")
        self.assertEqual(e164, "+375331112233")
        self.assertNotIn("<code>", label)

        kb = bot.make_ad_keyboard(
            ad["ad_link"], ad["ad_id"],
            copy_msg="А" * 320,
            fast_msg="Б" * 320,
            phone_number=e164,
        )
        btns = [b for r in kb["inline_keyboard"] for b in r]
        copy_btns = [b for b in btns if "copy_text" in b]
        self.assertEqual(len(copy_btns), 3)
        for b in copy_btns:
            self.assertLessEqual(len(b["copy_text"]["text"]), 256)

    def test_03_telegram_api_copy_text_400_fallback(self):
        client = telegram_api.TelegramClient("dummy")
        payloads = []
        err_body = json.dumps({
            "ok": False, "error_code": 400,
            "description": "Bad Request: unsupported field copy_text",
        }).encode("utf-8")

        class FakeResp:
            def __init__(self, data):
                self._data = data
            def read(self):
                return self._data
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        def fake_urlopen(req, timeout=30):
            payloads.append(json.loads(req.data.decode("utf-8")))
            if len(payloads) == 1:
                raise HTTPError(req.full_url, 400, "Bad Request", {}, io.BytesIO(err_body))
            return FakeResp(json.dumps({"ok": True, "result": {"message_id": 1}}).encode("utf-8"))

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = client.send_message(1, "Hi", reply_markup={
                "inline_keyboard": [
                    [{"text": "Open", "url": "https://www.kufar.by/item/1"}],
                    [{"text": "Copy", "copy_text": {"text": "Hello"}}],
                ]
            })
        self.assertEqual(res["message_id"], 1)
        self.assertEqual(len(payloads), 2)
        retry_btns = [b for r in payloads[1]["reply_markup"]["inline_keyboard"] for b in r]
        self.assertEqual(len(retry_btns), 1)
        self.assertIn("url", retry_btns[0])

    def test_04_fast_alert_order_and_priority_modes(self):
        cid = 70003
        database.set_user_fast_alert(cid, True)
        database.set_silent_mode(cid, "00:00-23:59")
        database.set_user_priority_mode(cid, "hot")

        ad_hot = {
            "ad_id": 70004, "subject": "PS5 Slim", "price_byn": 1500.0,
            "ad_link": "https://www.kufar.by/item/70004",
            "image_urls": ["https://img/1.jpg"], "seller": "HGB",
        }
        with patch.object(bot, "fetch_ad_details", return_value=("Звоните +375291112233", ["https://img/1.jpg", "https://img/2.jpg"])):
            ok = bot.send_ad_notification(self.tg, cid, ad_hot, "Sony", market_median=2500.0, async_media=False)
        self.assertTrue(ok)
        self.assertEqual(self.call_order[0][0], "send_message")
        self.assertFalse(self.call_order[0][1])  # loud override during quiet hours
        self.assertEqual(self.call_order[1][0], "send_media_group")
        self.assertTrue(self.call_order[1][1])   # media silently appended
        self.tg.edit_message_reply_markup.assert_called_once()
        self.assertEqual(bot.AD_MESSAGES_MAP[(cid, 70004)], [101, 200, 201])

        # Standard mode sends album first
        database.set_user_fast_alert(cid, False)
        self.call_order.clear()
        ad_std = {
            "ad_id": 70005, "subject": "PS5 Normal", "price_byn": 2100.0,
            "ad_link": "https://www.kufar.by/item/70005",
            "image_urls": ["https://img/a.jpg", "https://img/b.jpg"], "description": "Ok",
        }
        with patch.object(bot, "fetch_ad_details", return_value=("Ok", [])):
            bot.send_ad_notification(self.tg, cid, ad_std, "Sony", market_median=2200.0)
        self.assertEqual(self.call_order[0][0], "send_media_group")
        self.assertEqual(self.call_order[1][0], "send_message")

    def test_05_bounded_unbounded_monitoring_price_drop_and_repost(self):
        cid = 70006
        database.set_user_fast_alert(cid, True)
        params = {"cat": "5040", "rgn": "7", "prc": "r:150000,220000"}
        qid = database.add_query(cid, "Sony", params)
        database.mark_ads_seen_batch(qid, [
            {"ad_id": 80001, "price_byn": 2400.0, "list_time": "2026-11-20T10:00:00Z"},
            {"ad_id": 80002, "price_byn": 1950.0, "list_time": "2026-10-17T10:20:41Z"},
            {"ad_id": 80003, "price_byn": 3100.0, "list_time": "2026-11-01T10:00:00Z"},
        ])

        order = []
        dropped_old = {
            "ad_id": 80001, "subject": "PS5 Pro", "price_byn": 2050.0,
            "list_time": "2026-11-20T10:00:00Z", "ad_link": "https://www.kufar.by/item/80001",
            "image_urls": ["https://img/1.jpg"], "seller": "S1",
        }
        reposted_in = {
            "ad_id": 80002, "subject": "PS5 Slim", "price_byn": 1950.0,
            "list_time": "2026-12-09T12:00:00Z", "ad_link": "https://www.kufar.by/item/80002",
            "image_urls": ["https://img/2.jpg"], "seller": "HGB",
        }
        reposted_over = {
            "ad_id": 80003, "subject": "PS5 Exp", "price_byn": 3100.0,
            "list_time": "2026-12-09T12:05:00Z", "ad_link": "https://www.kufar.by/item/80003",
            "image_urls": ["https://img/3.jpg"], "seller": "Exp",
        }

        def fake_fetch(p):
            if p.get("size") == "200":
                return [reposted_in, dropped_old]
            return [reposted_over, reposted_in, dropped_old]

        def fake_market(*args, **kwargs):
            order.append("market")
            return {"median": 2600.0, "min": 1950.0, "max": 3100.0, "count": 3}

        q_obj = {"id": qid, "chat_id": cid, "name": "Sony", "params": params, "meta": {}}
        with patch.object(bot, "fetch_ads", side_effect=fake_fetch), \
             patch.object(bot, "compute_market_analysis", side_effect=fake_market), \
             patch.object(bot, "fetch_ad_details", return_value=("", [])):
            sent = bot.check_single_query(self.tg, q_obj)

        self.assertEqual(sent, 2)
        self.assertEqual(order, ["market"])  # refreshed AFTER sending alerts
        texts = "\n".join(x[2] or "" for x in self.call_order if x[0] == "send_message")
        self.assertIn("ЦЕНА СНИЖЕНА", texts)
        self.assertIn("ПОДНЯТО", texts)
        self.assertNotIn("PS5 Exp", texts)

    def test_06_batch_output_limit_and_webapp_state_and_js(self):
        cid = 70007
        params = {"cat": "5040", "rgn": "7", "prc": "r:150000,220000"}
        qid = database.add_query(cid, "Sony", params)
        ads = [
            {"ad_id": 90000 + i, "subject": f"PS5 #{i}", "price_byn": 1900.0, "list_time": "2026-12-01T10:00:00Z",
             "ad_link": f"https://www.kufar.by/item/{90000+i}", "image_urls": ["https://img/a.jpg"], "seller": "U"}
            for i in range(15)
        ]
        with patch.object(bot, "fetch_ads", return_value=ads), \
             patch.object(bot, "compute_market_analysis", return_value={"median": 2500.0}), \
             patch.object(bot, "send_ad_notification", return_value=True) as mock_send, \
             patch.object(bot.time, "sleep"):
            bot._run_batch_ad_output(
                self.tg, cid, [{"id": qid, "chat_id": cid, "name": "Sony", "params": params, "meta": {}}],
                "Start", "Empty", lambda n: f"Done {n}"
            )
        self.assertEqual(mock_send.call_count, 15)

        cfg = {"admin_chat_id": cid, "check_interval_seconds": 5}
        admin_state = webapp_ui._build_user_state_payload(cid, {
            "config": cfg, "get_counters": lambda: (1, 1),
            "start_time": bot.START_TIME, "categories": bot.CATEGORIES, "regions": bot.REGIONS,
        })
        self.assertEqual(admin_state["interval_seconds"], 5)
        user_state = webapp_ui._build_user_state_payload(cid + 1, {
            "config": cfg, "get_counters": lambda: (1, 1),
            "start_time": bot.START_TIME, "categories": bot.CATEGORIES, "regions": bot.REGIONS,
        })
        self.assertIsNone(user_state["interval_seconds"])

        m = re.search(r"<script>(.*)</script>", webapp_ui.WEBAPP_HTML, re.S)
        self.assertIsNotNone(m)
        if shutil.which("node"):
            probe = subprocess.run(["node", "--version"], capture_output=True, text=True)
            if probe.returncode == 0:
                js_tmp = tempfile.NamedTemporaryFile(suffix=".js", mode="w", delete=False, encoding="utf-8")
                js_tmp.write(m.group(1))
                js_tmp.close()
                try:
                    res = subprocess.run(["node", "--check", js_tmp.name], capture_output=True, text=True)
                    self.assertEqual(res.returncode, 0, res.stderr)
                finally:
                    os.unlink(js_tmp.name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
