# Finanzen-Tracker 💰

Eine kleine Flask-App mit SQLite zum Erfassen von Einnahmen und Ausgaben.

**Felder:** Datum · Name · Kategorie · Betrag · Notiz
**Logik:** Betrag positiv → Einnahme (grün) · Betrag negativ → Ausgabe (rot)

---

## 🚀 Starten (Linux Mint)

```bash
# 1. In den Projektordner wechseln
cd finanzen-app

# 2. Virtuelle Umgebung erstellen & aktivieren
python3 -m venv venv
source venv/bin/activate

# 3. Abhängigkeiten installieren
pip install -r requirements.txt

# 4. App starten
python app.py
```

Dann im Browser öffnen: **http://127.0.0.1:5000**

Zum Beenden: `Strg` + `C` im Terminal. Umgebung verlassen: `deactivate`.

---

## 🗄️ Datenbank ansehen / bearbeiten

Beim ersten Start wird automatisch die Datei **`finanzen.db`** angelegt.
Diese kannst du mit **DB Browser for SQLite** öffnen:

```bash
sqlitebrowser finanzen.db
```

---

## 💡 Hinweise

- **Beträge** werden intern als Ganzzahl in **Cent** gespeichert (kein `float`),
  damit es keine Rundungsfehler gibt.
- **Eingabe** akzeptiert Komma oder Punkt: `10,50` oder `10.50`.
  Ein Minus vorne macht daraus eine Ausgabe: `-3,99`.
- **Backup** = einfach die Datei `finanzen.db` kopieren.

## 📁 Projektstruktur

```
finanzen-app/
├── app.py              # Flask-Backend + Datenbank-Modell
├── requirements.txt    # Python-Abhängigkeiten
├── README.md           # diese Datei
├── finanzen.db         # SQLite-Datenbank (wird automatisch erstellt)
└── templates/
    └── index.html      # Web-Oberfläche (Formular + Tabelle)
```
