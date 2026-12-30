"""Taskline: a board that refuses work you cannot start yet.

Standard library server. The scheduling logic lives in sched.py, the benchmark
in bench.py.
"""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import bench
import sched as S

ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(ROOT, "static")
FONTS = os.path.join(ROOT, "fonts")
if not os.path.isdir(FONTS):
    FONTS = ROOT
PORT = int(os.environ.get("PORT", "8098"))

BOARD = {"seed": 3, "tasks": bench.make_board(3)}


def seed_lanes():
    """A fresh board opens with the work that can actually start in Now."""
    tasks = S.build(BOARD["tasks"])
    ready = [t.id for t in S.ready(tasks)]
    for i, raw in enumerate(BOARD["tasks"]):
        tid = raw["id"]
        if tid in ready[:3]:
            raw["lane"] = "now"
        elif tid in ready[3:7]:
            raw["lane"] = "next"
        else:
            raw["lane"] = "later"


seed_lanes()


def view():
    tasks = S.build(BOARD["tasks"])
    ready_ids = {t.id for t in S.ready(tasks)}
    lanes = {"now": [], "next": [], "later": []}
    for t in tasks:
        lanes.setdefault(t.lane, []).append({
            "id": t.id,
            "title": t.title,
            "minutes": t.minutes,
            "done": t.done,
            "deps": t.deps,
            "ready": t.id in ready_ids,
            "blockers": [b.title for b in S.blockers(tasks, t.id)],
        })
    order = [{"id": t.id, "title": t.title} for t in S.order(tasks)]
    return {
        "seed": BOARD["seed"],
        "lanes": lanes,
        "ready": [{"id": t.id, "title": t.title, "minutes": t.minutes} for t in S.ready(tasks)],
        "order": order,
        "critical_minutes": S.critical_minutes(tasks),
        "cycles": S.cycles(tasks),
        "left_minutes": sum(t.minutes for t in tasks if not t.done),
        "done": sum(1 for t in tasks if t.done),
        "total": len(tasks),
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj).encode(), "application/json")

    def _file(self, path):
        if not os.path.isfile(path):
            return self._json({"error": "not found"}, 404)
        with open(path, "rb") as fh:
            body = fh.read()
        ctype = ("text/html; charset=utf-8" if path.endswith(".html") else
                 "text/css" if path.endswith(".css") else
                 "application/javascript" if path.endswith(".js") else
                 "font/ttf" if path.endswith(".ttf") else "application/octet-stream")
        self._send(200, body, ctype)

    def do_GET(self):
        p = urlparse(self.path)
        if p.path in ("/", "/index.html"):
            return self._file(os.path.join(STATIC, "index.html"))
        if p.path.startswith("/static/"):
            return self._file(os.path.join(STATIC, os.path.basename(p.path)))
        if p.path.startswith("/fonts/"):
            return self._file(os.path.join(FONTS, os.path.basename(p.path)))
        if p.path == "/api/board":
            q = parse_qs(p.query)
            if "seed" in q:
                BOARD["seed"] = int(q["seed"][0])
                BOARD["tasks"] = bench.make_board(BOARD["seed"])
                seed_lanes()
            return self._json(view())
        if p.path == "/api/results":
            path = os.path.join(ROOT, "results.json")
            if os.path.exists(path):
                with open(path) as fh:
                    return self._json(json.load(fh))
            return self._json({})
        return self._json({"error": "not found"}, 404)

    def do_POST(self):
        p = urlparse(self.path)
        if p.path not in ("/api/act",):
            return self._json({"error": "not found"}, 404)
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length) or b"{}")
        tid = body.get("id")
        action = body.get("action")
        tasks = S.build(BOARD["tasks"])
        by_id = {t.id: t for t in tasks}
        if tid not in by_id:
            return self._json({"error": "no such task"}, 400)
        task = by_id[tid]
        if action == "move":
            lane = body.get("lane")
            if lane == "now" and not task.done:
                blocked = S.blockers(tasks, tid)
                if blocked:
                    return self._json({
                        "refused": True,
                        "blockers": [b.title for b in blocked],
                        "view": view(),
                    })
            for raw in BOARD["tasks"]:
                if raw["id"] == tid:
                    raw["lane"] = lane
        elif action == "done":
            for raw in BOARD["tasks"]:
                if raw["id"] == tid:
                    raw["done"] = bool(body.get("done", True))
        return self._json({"refused": False, "view": view()})


if __name__ == "__main__":
    print("Taskline on http://127.0.0.1:%d" % PORT)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
