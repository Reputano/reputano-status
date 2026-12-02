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
    json.dump(out, open("data/status.json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
