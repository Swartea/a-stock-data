"""Offline end-to-end checks for the local dashboard HTTP surface."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import urlopen

import server


class DashboardHTTPIntegrationTests(unittest.TestCase):
    def test_real_page_assets_and_seeded_snapshot_are_served_offline(self):
        root = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as tmp:
            calls = []

            def source(name, row):
                def fetch():
                    calls.append(name)
                    return [row]
                return fetch

            store = server.SnapshotStore(
                state_path=Path(tmp) / "isolated-cache.json",
                seed_path=root / "seed.json",
                source_functions={
                    "filings": source("filings", {"accession": "offline-test", "form": "8-K", "title": "Offline fixture"}),
                    "financials": source("financials", {"label": "offline-test", "period": "FY", "value": 7}),
                    "ownership": source("ownership", {"accession": "offline-test", "name": "Fixture", "code": "P", "date": "2026-01-01", "shares": 1}),
                },
                community_fetch=source("community", {"id": "987654", "title": "Offline fixture", "url": "https://example.invalid/fixture"}),
            )
            expected = store.refresh()
            self.assertEqual(set(calls), {"filings", "financials", "ownership", "community"})

            httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(store))
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                base = f"http://127.0.0.1:{httpd.server_address[1]}"
                with urlopen(base + "/", timeout=3) as response:
                    html = response.read().decode("utf-8")
                    self.assertIn("text/html", response.headers["Content-Type"])
                self.assertIn('href="/styles.css"', html)
                self.assertIn('src="/app.js"', html)

                for route, content_type, marker in (
                    ("/styles.css", "text/css", ".card"),
                    ("/app.js", "javascript", "api/snapshot"),
                ):
                    with urlopen(base + route, timeout=3) as response:
                        body = response.read().decode("utf-8")
                        self.assertIn(content_type, response.headers["Content-Type"])
                    self.assertIn(marker, body)

                with urlopen(base + "/api/snapshot", timeout=3) as response:
                    self.assertIn("application/json", response.headers["Content-Type"])
                    actual = json.load(response)
                self.assertEqual(actual, expected)
                self.assertIn("offline-test", {row["accession"] for row in actual["filings"]})
                self.assertTrue(any(actual["filings"][i].get("accession") != "offline-test" for i in range(len(actual["filings"]))))
            finally:
                httpd.shutdown()
                httpd.server_close()
                thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
