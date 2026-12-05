#!/usr/bin/env python3
"""Client nhỏ cho english-review API (xem openapi.yaml của Worker).

Đọc ENGLISH_REVIEW_URL và ENGLISH_REVIEW_API_KEY từ biến môi trường.

  python3 scripts/review_api.py health
  python3 scripts/review_api.py overview
  python3 scripts/review_api.py pending
  python3 scripts/review_api.py sync payload.json     # POST /api/sync (upsert, an toàn khi gửi lại)
  python3 scripts/review_api.py grade gradings.json   # POST /api/gradings

Không phụ thuộc thư viện ngoài. In JSON response ra stdout, thoát mã 1 nếu HTTP >= 400.
"""
import json
import os
import sys
import urllib.error
import urllib.request

DEFAULT_URL = "https://english-review.khoadamtam.workers.dev"


def call(method, path, body=None):
    base = os.environ.get("ENGLISH_REVIEW_URL", DEFAULT_URL).rstrip("/")
    key = os.environ.get("ENGLISH_REVIEW_API_KEY")
    if not key:
        sys.exit("ENGLISH_REVIEW_API_KEY chưa được đặt trong môi trường")
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + key)
    req.add_header("User-Agent", "english-review-client/1.0")
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw.decode(errors="replace")


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    cmd = argv[1]
    routes = {
        "health": ("GET", "/api/health", False),
        "overview": ("GET", "/api/overview", False),
        "pending": ("GET", "/api/gradings/pending", False),
        "sync": ("POST", "/api/sync", True),
        "grade": ("POST", "/api/gradings", True),
    }
    if cmd not in routes:
        sys.exit(__doc__)
    method, path, needs_body = routes[cmd]
    body = None
    if needs_body:
        if len(argv) < 3:
            sys.exit(f"{cmd} cần đường dẫn file JSON (hoặc - để đọc stdin)")
        src = sys.stdin if argv[2] == "-" else open(argv[2], encoding="utf-8")
        body = json.load(src)
    status, resp = call(method, path, body)
    print(json.dumps(resp, ensure_ascii=False, indent=2))
    if status >= 400:
        print(f"HTTP {status}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv)
