#!/usr/bin/env python3
"""Termin-Wächter: prüft die Online-Terminvergabe für die Einschulungsuntersuchung
(Gesundheitsamt Charlottenburg-Wilmersdorf) und schickt eine Push-Nachricht über ntfy,
sobald der Hinweis "keine Online-Terminvereinbarung möglich" verschwindet.

Nur Python-Standardbibliothek, keine Installation nötig.
Aufruf:  python check_termine.py           (einmal prüfen)
         python check_termine.py --test    (Test-Nachricht senden)
Umgebungsvariable NTFY_TOPIC = Ihr geheimer ntfy-Kanalname.
"""
import os
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo
import urllib.request
import http.cookiejar

URL = "https://fms.verwalt-berlin.de/esu/frm/ba-cw"
GESCHLOSSEN_TEXT = "keine Online-Terminvereinbarung möglich"
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()


def seite_laden() -> str:
    # Die Seite leitet mit Cookie weiter (?execution=e1s1), daher Cookie-Speicher nutzen.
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
            "Title": titel.encode("utf-8").decode("latin-1", errors="ignore"),
            "Priority": "urgent",
            "Tags": "rotating_light",
            "Click": URL,
        },
        method="POST",
    )
    try:
        urllib.request.urlopen(req, timeout=30).close()
        print("Nachricht gesendet.", flush=True)
    except Exception as e:  # ntfy kurz nicht erreichbar -> beim naechsten Durchlauf erneut
        print(f"Nachricht konnte nicht gesendet werden: {e}", flush=True)


def einmal_pruefen() -> None:
    try:
        html = seite_laden()
    except Exception as e:  # Seite kurz nicht erreichbar -> kein Fehlalarm
        print(f"Seite nicht erreichbar: {e}", flush=True)
        return

    jetzt = datetime.now(ZoneInfo("Europe/Berlin")).strftime("%H:%M")
    if GESCHLOSSEN_TEXT in html:
        print(f"{jetzt} Noch keine Termine freigeschaltet.", flush=True)
    elif "Einschulungsuntersuchung" in html:
        print(f"{jetzt} TERMINVERGABE OFFEN!", flush=True)
        benachrichtigen(
            "Termine ESU offen!",
            "Die Online-Terminvergabe fuer die Einschulungsuntersuchung scheint offen zu sein. "
            "Jetzt schnell buchen: " + URL,
        )
    else:
        print(f"{jetzt} Unerwarteter Seiteninhalt - bitte manuell pruefen.", flush=True)


def main() -> int:
    if "--test" in sys.argv:
        benachrichtigen("Test Termin-Waechter", "Test: Die Benachrichtigung funktioniert.")
        return 0
    if "--loop" not in sys.argv:
        einmal_pruefen()
        return 0

    # Schleifen-Modus: laeuft LAUFZEIT_MIN Minuten und prueft alle INTERVALL_MIN Minuten,
    # aber nur zwischen 6 und 22 Uhr Berliner Zeit.
    laufzeit = float(os.environ.get("LAUFZEIT_MIN", "340")) * 60
    intervall = float(os.environ.get("INTERVALL_MIN", "5")) * 60
    ende = time.time() + laufzeit
    while time.time() < ende:
        stunde = datetime.now(ZoneInfo("Europe/Berlin")).hour
        if 6 <= stunde < 22:
            einmal_pruefen()
        time.sleep(max(1, min(intervall, ende - time.time())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
