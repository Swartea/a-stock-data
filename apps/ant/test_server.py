import json
from pathlib import Path
import tempfile
import unittest
from urllib.request import urlopen
from http.server import ThreadingHTTPServer
import threading
import time
from unittest.mock import patch

import server


class SnapshotTests(unittest.TestCase):
    def test_curl_transport_uses_tls_defaults_and_http_status(self):
        class Result:
            returncode = 0
            stdout = b'{"hits":[]}\nANT_HTTP_STATUS:200'
            stderr = b""
        with patch.object(server.Path, "is_file", return_value=True), patch.object(server.subprocess, "run", return_value=Result()) as run:
            self.assertEqual(server._read_json("https://example.com/data"), {"hits": []})
            args = run.call_args.args[0]
            self.assertIn("--max-time", args)
            self.assertIn("--max-filesize", args)
            self.assertNotIn("--insecure", args)
            self.assertEqual(args[-1], "https://example.com/data")
        Result.stdout = b"forbidden\nANT_HTTP_STATUS:403"
        with patch.object(server.Path, "is_file", return_value=True), patch.object(server.subprocess, "run", return_value=Result()):
            with self.assertRaisesRegex(RuntimeError, "HTTP 403"):
                server._read_text("https://www.sec.gov/data")

    def test_refresh_keeps_reads_prompt_and_publishes_complete_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            entered, release = threading.Event(), threading.Event()
            def filings():
                entered.set()
                release.wait(2)
                return [{"accession": "new", "form": "8-K"}]
            funcs = {"filings": filings, "financials": lambda: [{"label": "revenue", "period": "FY", "value": 10}],
                     "ownership": lambda: [{"accession": "x", "name": "Dario Amodei", "code": "S", "date": "2026-01-01", "shares": 4}],}
            store = server.SnapshotStore(Path(tmp) / "state.json", Path(tmp) / "missing", source_functions=funcs,
                                         community_fetch=lambda: [{"id": "55", "title": "Anthropic stock"}])
            before = store.snapshot()
            worker = threading.Thread(target=store.refresh)
            worker.start()
            self.assertTrue(entered.wait(1))
            started = time.monotonic()
            during = store.snapshot()
            self.assertLess(time.monotonic() - started, 0.2)
            self.assertEqual(during, before)
            release.set()
            worker.join(2)
            self.assertFalse(worker.is_alive())
            published = store.snapshot()
            self.assertIn("new", {r["accession"] for r in published["filings"]})
            self.assertEqual(published["financials"][0]["value"], 10)
            on_disk = json.loads((Path(tmp) / "state.json").read_text())
            self.assertEqual(on_disk, published)

    def test_run_server_stops_without_incoming_requests(self):
        stop = threading.Event()
        with tempfile.TemporaryDirectory() as tmp:
            store = server.SnapshotStore(Path(tmp) / "state.json", Path(tmp) / "missing", source_functions={}, community_fetch=lambda: [])
            thread = threading.Thread(target=server.run_server, kwargs={"port": 0, "interval": 3600, "store": store, "stop_event": stop})
            thread.start()
            stop.set()
            thread.join(1)
            self.assertFalse(thread.is_alive())

    def test_ownership_identity_normalizes_name_order(self):
        a = {"accession": "a", "name": "Dario Amodei", "code": "S", "date": "2026-01-01", "shares": 4, "ownership": "D"}
        b = {**a, "name": "Amodei Dario"}
        self.assertEqual(server._normalize("ownership", [a, b]), server._normalize("ownership", [a]))

    def test_api_shape_and_seed_last_good_persistence_on_source_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seed = root / "seed.json"
            state = root / "cache.json"
            seed.write_text(json.dumps({"filings": [{"accession": "old", "form": "10-K", "filed_at": "2024-01-01", "title": "seed"}],
                                        "financials": [], "ownership": [], "community": []}), encoding="utf8")
            calls = {"filings": 0, "financials": 0, "ownership": 0, "community": 0}
            def source(name, row):
                def run():
                    calls[name] += 1
                    if calls[name] > 1:
                        raise RuntimeError("offline")
                    return row
                return run
            funcs = {"filings": source("filings", [{"accession": "new", "form": "8-K", "title": "new"}]),
                     "financials": source("financials", [{"label": "revenue", "period": "FY", "value": 42}]),
                     "ownership": source("ownership", [{"accession": "x", "name": "A", "code": "P", "date": "2025-01-01", "shares": 2}])}
            store = server.SnapshotStore(state, seed, source_functions=funcs,
                                         community_fetch=source("community", [{"id": "123", "title": "Anthropic stock"}]))
            first = store.refresh()
            self.assertEqual(set(first), {"generated_at", "sources", "filings", "financials", "ownership", "community"})
            self.assertEqual(first["sources"]["filings"]["status"], "live")
            self.assertEqual({r["accession"] for r in first["filings"]}, {"old", "new"})
            second = store.refresh()
            self.assertEqual(second["sources"]["filings"]["status"], "stale")
            self.assertEqual({r["accession"] for r in second["filings"]}, {"old", "new"})
            self.assertTrue(state.exists())
            reloaded = server.SnapshotStore(state, root / "missing-seed.json", source_functions={})
            snap = reloaded.snapshot()
            self.assertIn("new", {r["accession"] for r in snap["filings"]})
            for name in server.ARRAYS:
                self.assertIn(snap["sources"][name]["status"], {"live", "stale", "seed", "unavailable"})

    def test_http_snapshot_and_fixed_static_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for filename, body in (("index.html", "<h1>test</h1>"), ("styles.css", "body{}"), ("app.js", "")):
                (root / filename).write_text(body, encoding="utf8")
            old_root = server.ROOT
            server.ROOT = root
            store = server.SnapshotStore(root / "cache.json", root / "no-seed", source_functions={})
            httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(store))
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                base = f"http://127.0.0.1:{httpd.server_address[1]}"
                with urlopen(base + "/api/snapshot") as response:
                    payload = json.load(response)
                self.assertEqual(set(payload), {"generated_at", "sources", "filings", "financials", "ownership", "community"})
                with urlopen(base + "/") as response:
                    self.assertIn("text/html", response.headers.get("Content-Type"))
                with self.assertRaises(Exception): urlopen(base + "/../server.py")
            finally:
                httpd.shutdown()
                httpd.server_close()
                server.ROOT = old_root


if __name__ == "__main__":
    unittest.main()
