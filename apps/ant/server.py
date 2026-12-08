#!/usr/bin/env python3
"""Local, read-only HTTP server for the ANT research dashboard."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import inspect
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent
# SEC 要求声明式 User-Agent：必须形如「机构名 + 联系邮箱」。
# 带 URL 或 users.noreply.github.com 的写法会被 SEC 反自动化规则拒绝（HTTP 403），
# 那时三个 SEC 源会静默降级到种子数据。默认用 RFC 2606 保留域占位，
# 自己长期跑请设 ANT_SEC_USER_AGENT="你的名字 你的邮箱"。
USER_AGENT = os.environ.get("ANT_SEC_USER_AGENT", "ANT Research research@example.com")
ARRAYS = ("filings", "financials", "ownership", "community")
FIELDS = {
    "filings": ("accession", "form", "filed_at", "report_date", "title", "url", "document_url"),
    "financials": ("label", "period", "period_end", "value", "unit", "duration", "as_of", "url", "basis"),
    "ownership": ("key", "accession", "name", "role", "date", "filed_at", "category", "code", "shares", "price", "amount", "url", "note", "ownership"),
    "community": ("id", "title", "url", "created_at", "comments", "points"),
}
STATIC = {"/": "index.html", "/index.html": "index.html", "/styles.css": "styles.css", "/app.js": "app.js"}
_SEC_LOCK = threading.Lock()
_SEC_LAST_REQUEST = 0.0
TRANSFER_TIMEOUT = 25


def _read_response(url, accept, *, timeout=15, max_bytes=3_000_000):
    if urlsplit(url).scheme.lower() != "https":
        raise ValueError("仅允许 HTTPS 数据源")
    _pace_sec(url)
    curl = "/usr/bin/curl" if Path("/usr/bin/curl").is_file() else shutil.which("curl")
    if not curl:
        raise RuntimeError("找不到 curl")
    bounded_timeout = min(max(float(timeout), 1.0), TRANSFER_TIMEOUT)
    args = [curl, "--silent", "--show-error", "--location", "--max-redirs", "3",
            "--max-time", str(bounded_timeout), "--max-filesize", str(int(max_bytes)),
            "--header", f"User-Agent: {USER_AGENT}", "--header", f"Accept: {accept}",
            "--write-out", "\\nANT_HTTP_STATUS:%{http_code}", url]
    result = subprocess.run(args, capture_output=True, timeout=bounded_timeout + 2, check=False)
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()[:200]
        raise RuntimeError(f"HTTPS 请求失败 (curl {result.returncode}): {detail}")
    marker = b"\nANT_HTTP_STATUS:"
    body, sep, status = result.stdout.rpartition(marker)
    if not sep or len(status) != 3 or not status.isdigit():
        raise RuntimeError("HTTPS 响应缺少状态码")
    code = int(status)
    if code < 200 or code >= 300:
        if code == 403 and "sec.gov" in (urlsplit(url).hostname or "").lower():
            raise RuntimeError(
                "HTTP 403：SEC 拒绝了自动请求，通常是 User-Agent 不合规。"
                '请设 ANT_SEC_USER_AGENT="机构名 联系邮箱" 后重试。'
            )
        raise RuntimeError(f"HTTP {code}")
    if len(body) > max_bytes:
        raise ValueError("响应超过大小限制")
    return body


def _pace_sec(url):
    global _SEC_LAST_REQUEST
    if "sec.gov" not in (urlsplit(url).hostname or "").lower():
        return
    with _SEC_LOCK:
        delay = 0.55 - (time.monotonic() - _SEC_LAST_REQUEST)
        if delay > 0:
            time.sleep(delay)
        _SEC_LAST_REQUEST = time.monotonic()


def now_iso():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _read_json(url, *, timeout=15, max_bytes=3_000_000):
    data = _read_response(url, "application/json", timeout=timeout, max_bytes=max_bytes)
    return json.loads(data.decode("utf-8"))


def _read_text(url, *, timeout=15, max_bytes=3_000_000):
    data = _read_response(url, "text/plain,*/*", timeout=timeout, max_bytes=max_bytes)
    return data.decode("utf-8", errors="replace")


def _identity(kind, row):
    if kind == "filings":
        return str(row.get("accession") or row.get("url") or "")
    if kind == "financials":
        return "|".join(str(row.get(k, "")) for k in ("label", "period", "period_end", "basis"))
    name = " ".join(sorted(str(row.get("name", "")).casefold().split()))
    return "|".join(str(row.get(k, "")) for k in ("accession",)) + "|" + name + "|" + "|".join(str(row.get(k, "")) for k in ("code", "date", "shares", "ownership"))


def _normalize(kind, rows):
    out, seen = [], set()
    for item in rows or []:
        if not isinstance(item, dict):
            continue
        row = {key: item.get(key) for key in FIELDS[kind]}
        ident = _identity(kind, row) if kind != "community" else str(row.get("id") or "")
        if not ident or ident in seen:
            continue
        seen.add(ident)
        out.append(row)
    return out


class SnapshotStore:
    """Maintain atomic disk snapshots and independent per-source last-good data."""
    def __init__(self, state_path=None, seed_path=None, fetch_json=_read_json, fetch_text=_read_text,
                 source_functions=None, community_fetch=None):
        self.state_path = Path(state_path or Path.home() / ".cache" / "ant-research" / "snapshot.json")
        self.seed_path = Path(seed_path or ROOT / "seed.json")
        self.fetch_json, self.fetch_text = fetch_json, fetch_text
        self.source_functions = source_functions
        self.community_fetch = community_fetch or self._fetch_community
        self.lock = threading.RLock()
        self.refresh_lock = threading.Lock()
        self.data = self._load()

    def _empty(self):
        return {"generated_at": now_iso(), "sources": {k: {"status": "unavailable", "last_attempt": None, "last_success": None, "detail": "尚无可用数据"} for k in ARRAYS}, **{k: [] for k in ARRAYS}}

    def _load(self):
        data = self._empty()
        try:
            cached = json.loads(self.state_path.read_text(encoding="utf-8"))
            if isinstance(cached, dict):
                for k in ARRAYS:
                    data[k] = _normalize(k, cached.get(k, []))
                    meta = cached.get("sources", {}).get(k, {})
                    if isinstance(meta, dict): data["sources"][k].update(meta)
                data["generated_at"] = cached.get("generated_at", data["generated_at"])
        except (OSError, ValueError, TypeError):
            pass
        try:
            seed = json.loads(self.seed_path.read_text(encoding="utf-8"))
            if isinstance(seed, dict):
                for k in ARRAYS:
                    historical = _normalize(k, seed.get(k, []))
                    # Seed provides a historical baseline; existing live/cache rows take precedence.
                    merged = _normalize(k, data[k] + historical)
                    data[k] = merged
                    if historical and not data["sources"][k].get("last_success"):
                        data["sources"][k] = {"status": "seed", "last_attempt": None, "last_success": None, "detail": "使用本地种子数据"}
        except (OSError, ValueError, TypeError):
            pass
        return data

    def _fetch_community(self):
        query = urlencode({"query": "Anthropic", "tags": "story", "hitsPerPage": 100})
        payload = self.fetch_json("https://hn.algolia.com/api/v1/search_by_date?" + query)
        hits = payload.get("hits", []) if isinstance(payload, dict) else []
        relevant = re.compile(r"anthropic", re.I)
        context = re.compile(r"\b(ANT|stock|IPO|listing|valuation|earnings)\b", re.I)
        rows = []
        for hit in hits:
            if not isinstance(hit, dict): continue
            title = hit.get("title") or hit.get("story_title") or ""
            object_id = str(hit.get("objectID") or "")
            if not object_id.isdigit() or not relevant.search(title) or not context.search(title): continue
            rows.append({"id": object_id, "title": title, "url": f"https://news.ycombinator.com/item?id={object_id}",
                         "created_at": hit.get("created_at"), "comments": hit.get("num_comments"), "points": hit.get("points")})
        rows.sort(key=lambda x: (x.get("created_at") or "", int(x["id"])), reverse=True)
        return rows

    def _sources(self, staged=None):
        if self.source_functions is not None:
            ownership = self.source_functions.get("ownership")
            if ownership and len(inspect.signature(ownership).parameters):
                return {**self.source_functions, "ownership": lambda: ownership(staged["filings"])}
            return self.source_functions
        # Import only when refreshing so the HTTP/static API remains usable independently.
        def module():
            import sys
            if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
            import sec_data
            return sec_data
        return {
            "filings": lambda: module().get_filings(self.fetch_json),
            "financials": lambda: module().get_financials(self.fetch_json),
            "ownership": lambda: module().get_ownership(staged["filings"] if staged is not None else self.data["filings"], self.fetch_text),
        }

    def refresh(self):
        with self.refresh_lock:
            with self.lock:
                staged = json.loads(json.dumps(self.data, ensure_ascii=False))
            sources = self._sources(staged)
            for name in ("filings", "financials", "ownership", "community"):
                attempt = now_iso()
                try:
                    raw = self.community_fetch() if name == "community" else sources[name]()
                    rows = _normalize(name, raw)
                    if not rows:
                        raise ValueError("数据源返回空结果，保留上次有效数据")
                    staged[name] = _normalize(name, rows + staged[name])
                    staged["sources"][name] = {"status": "live", "last_attempt": attempt, "last_success": attempt, "detail": "在线更新成功"}
                except Exception as exc:
                    existing = staged[name]
                    prior = staged["sources"].get(name, {})
                    if existing:
                        status = "stale" if prior.get("last_success") else "seed"
                        detail = "更新失败，继续使用上次有效数据：" + str(exc)[:100]
                    else:
                        status, detail = "unavailable", "暂不可用：" + str(exc)[:100]
                    staged["sources"][name] = {"status": status, "last_attempt": attempt, "last_success": prior.get("last_success"), "detail": detail}
            staged["generated_at"] = now_iso()
            self._persist(staged)
            with self.lock:
                self.data = staged
                return json.loads(json.dumps(self.data, ensure_ascii=False))

    def _persist(self, data=None):
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.state_path.with_name(self.state_path.name + f".{os.getpid()}.tmp")
        temp.write_text(json.dumps(data if data is not None else self.data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(temp, self.state_path)

    def snapshot(self):
        with self.lock:
            return json.loads(json.dumps(self.data, ensure_ascii=False))


def make_handler(store):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/api/snapshot":
                body = json.dumps(store.snapshot(), ensure_ascii=False).encode("utf-8")
                content_type = "application/json; charset=utf-8"
            elif self.path in STATIC:
                path = ROOT / STATIC[self.path]
                try: body = path.read_bytes()
                except OSError:
                    self.send_error(404, "Not found"); return
                content_type = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "application/javascript; charset=utf-8"}.get(path.suffix, "application/octet-stream")
            else:
                self.send_error(404, "Not found"); return
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, fmt, *args):
            pass
    return Handler


def run_server(port=8785, interval=900, store=None, stop_event=None):
    store = store or SnapshotStore()
    stop_event = stop_event or threading.Event()
    # Never bind beyond loopback.
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(store))
    server.timeout = 0.25
    server.daemon_threads = True
    worker = threading.Thread(target=lambda: _refresh_loop(store, interval, stop_event), daemon=True)
    worker.start()
    try:
        while not stop_event.is_set(): server.handle_request()
    finally:
        server.server_close()
        stop_event.set()
        worker.join(timeout=2)


def _refresh_loop(store, interval, stop_event):
    while not stop_event.is_set():
        try: store.refresh()
        except Exception: pass
        if stop_event.wait(interval): break


def main(argv=None):
    parser = argparse.ArgumentParser(description="Serve local ANT research dashboard")
    parser.add_argument("--port", type=int, default=8785)
    parser.add_argument("--interval", type=int, default=900)
    parser.add_argument("--state", type=Path, default=None, help="Snapshot JSON path outside the repository")
    parser.add_argument("--once", action="store_true", help="Refresh snapshot once and exit")
    args = parser.parse_args(argv)
    if args.interval < 60: parser.error("--interval must be at least 60 seconds")
    if not 0 < args.port < 65536: parser.error("--port must be between 1 and 65535")
    store = SnapshotStore(state_path=args.state)
    if args.once:
        print(json.dumps(store.refresh(), ensure_ascii=False, indent=2))
        return 0
    try: run_server(args.port, args.interval, store)
    except KeyboardInterrupt: return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
