#!/usr/bin/env python3
"""Termin-Waechter: prueft die Online-Terminvergabe fuer die Einschulungsuntersuchung
(Gesundheitsamt Charlottenburg-Wilmersdorf) und schickt eine Push-Nachricht ueber ntfy,
sobald der Hinweis "keine Online-Terminvereinbarung möglich" verschwindet."""
import os
import sys
import urllib.request
import http.cookiejar

URL = "https://fms.verwalt-berlin.de/esu/frm/ba-cw"
GESCHLOSSEN_TEXT = "keine Online-Terminvereinbarung möglich"
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()


def seite_laden() -> str:
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (Termin-Waechter)"})
    with opener.open(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def benachrichtigen(titel: str, text: str) -> None:
    if not NTFY_TOPIC:
        print("WARNUNG: NTFY_TOPIC nicht gesetzt - keine Nachricht gesendet.")
        return
    req = urllib.request.Request(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=text.encode("utf-8"),
        headers={
            "Title": titel,
            "Priority": "urgent",
            "Tags": "rotating_light",
            "Click": URL,
        },
        method="POST",
    )
    urllib.request.urlopen(req, timeout=30).close()
    print("Nachricht gesendet.")


def main() -> int:
    if "--test" in sys.argv:
        benachrichtigen("Test Termin-Waechter", "Test: Die Benachrichtigung funktioniert.")
        return 0
    try:
        html = seite_laden()
    except Exception as e:
        print(f"Seite nicht erreichbar: {e}")
        return 0

    if GESCHLOSSEN_TEXT in html:
        print("Noch keine Termine freigeschaltet.")
    elif "Einschulungsuntersuchung" in html:
        print("TERMINVERGABE OFFEN!")
        benachrichtigen(
            "Termine ESU offen!",
            "Die Online-Terminvergabe fuer die Einschulungsuntersuchung scheint offen zu sein. "
            "Jetzt schnell buchen: " + URL,
        )
    else:
        print("Unerwarteter Seiteninhalt - bitte manuell pruefen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
