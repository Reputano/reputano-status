#!/usr/bin/env python3
"""Mäter reputano.se utifrån och skriver data/status.json. Bara standardbiblioteket.

Regeln: inget skrivs som grönt utan en mätning. Misslyckas en mätning står det felet, inte
ett gammalt värde. Ingen patient- eller klientdata läses: /health ger bara antal och jobbnamn.
"""
import json, socket, ssl, sys, time, urllib.request
from datetime import datetime, timezone

SITE = "https://reputano.se"
APP = "https://app.reputano.se"
TIMEOUT = 15


def get(url):
    t = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": "reputano-status/1"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read(20000), round((time.monotonic() - t) * 1000)
    except urllib.error.HTTPError as e:
        return e.code, e.read(2000), round((time.monotonic() - t) * 1000)
    except Exception as e:  # nät-, DNS- eller TLS-fel
        return None, str(e).encode()[:200], round((time.monotonic() - t) * 1000)


def tls_days(host):
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=TIMEOUT) as s:
            with ctx.wrap_socket(s, server_hostname=host) as ss:
                end = ssl.cert_time_to_seconds(ss.getpeercert()["notAfter"])
        return int((end - time.time()) // 86400)
    except Exception:
        return None


def up(o):
    return bool(o) and o.get("http_status") is not None and 200 <= o["http_status"] < 400


def overall(d):
    """ok / warn / bad. Samma regler som sidan visar för varje kontroll."""
    h, t = d["health"], d["tls_days_left"]
    if not up(d["site"]) or not up(d["app"]) or (not h["ok"] and not h.get("late_jobs")) \
            or t is None or t < 7:
        return "bad"
    if h.get("late_jobs") or h.get("sms_stopped") or t < 14:
        return "warn"
    return "ok"


def append_history(d, keep=120):
    """En rad per mätning (4 per dygn, 120 = 30 dagar). Bara tid och resultat."""
    try:
        hist = json.load(open("data/history.json"))
    except Exception:
        hist = []
    hist.append({"t": d["generated_at"], "s": d["overall"]})
    json.dump(hist[-keep:], open("data/history.json", "w"), ensure_ascii=False, separators=(",", ":"))


def main():
    out = {"generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "check_interval_hours": 6, "source": "scripts/check.py"}
    s, _, ms = get(SITE + "/")
    out["site"] = {"http_status": s, "ms": ms}
    s, _, ms = get(APP + "/")
    out["app"] = {"http_status": s, "ms": ms}
    s, body, ms = get(SITE + "/health")
    health = {"http_status": s, "ms": ms, "ok": False}
    try:
        h = json.loads(body)
        health.update(status=h.get("status"), late_jobs=[str(j)[:60] for j in h.get("late_jobs", [])][:10],
                      sms_stopped=bool(h.get("sms_stopped")), alarm_count=len(h.get("alarms", [])),
                      ok=(s == 200 and h.get("status") == "ok"))
    except Exception:
        health["error"] = "svaret gick inte att läsa"
    out["health"] = health
    out["tls_days_left"] = tls_days("reputano.se")
    out["overall"] = overall(out)
    json.dump(out, open("data/status.json", "w"), indent=2, ensure_ascii=False)
    append_history(out)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
