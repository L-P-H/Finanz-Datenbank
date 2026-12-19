"""
Finanzen-Tracker - Hauptdatei (Finanzen.py)
=======================================
Zentrale Flask-App mit einer ÜBERSICHTSSEITE, von der aus man zu den
einzelnen Bereichen navigieren kann:

    - Girokonto    (voll funktionsfähig)
    - Aktien       (Platzhalter)
    - Dividende    (Platzhalter)
    - Aktiendepot  (Platzhalter)

WICHTIG:
- Alle HTML-Vorlagen liegen im Ordner "templates/".
- Geldbeträge werden intern als GANZZAHL in Cent gespeichert (kein float).
------------------------------------------------------------------------------------------
MIT License

Copyright (c) 2026 L-P-H

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
------------------------------------------------------------------------------------------
"""


from decimal import Decimal
from flask import Flask, Response, render_template, flash, g, request
from sqlalchemy import func

from verwaltung_datenbanken import SessionLocal, BuchungKontenInfo, BuchungGiroTagesgeldkonto, BuchungAktie, BuchungDividende
from konfig_konten import bp_konten_konfig
from konfig_aktien import bp_aktien_konfig
from giro_tagesgeldkonto import bp_girokonto
from aktien import bp_aktien
from dividende import bp_dividende
from aktiendepot import bp_aktiendepot


# --------------------------------------------------------------------------
# Grundkonfiguration
# --------------------------------------------------------------------------
app = Flask(__name__)
app.secret_key = "2f@9a@txg@sPSY4JQ7hZQJmPSQE$3cAK"  # für Flash-Meldungen

# Blueprints registrieren
app.register_blueprint(bp_konten_konfig)
app.register_blueprint(bp_aktien_konfig)
app.register_blueprint(bp_girokonto)
app.register_blueprint(bp_aktien)
app.register_blueprint(bp_dividende)
app.register_blueprint(bp_aktiendepot)


# --------------------------------------------------------------------------
# Hilfsfunktionen
# --------------------------------------------------------------------------
# Ein einfacher Jinja-Filter, um Cent in html Seite als Euro darzustellen
@app.template_filter("template_euro")
def format_euro(cent: int) -> str:
    euro = Decimal(cent) / 100
    # deutsches Format: 1.234,56 €
    s = f"{euro:,.2f}"                      # -> 1,234.56
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{s} €"

@app.template_filter("template_dezimal")
def format_dezimal(dezimal: Decimal) -> str:
    # deutsches Format: 1.234,56 €
    s = f"{dezimal:,.3f}"                      # -> 1,234.567
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{s}"

# 1. Liest bei JEDEM Seitenaufruf den Parameter "?Konto=" aus und speichert ihn in 'g'
@app.before_request
def load_konto_parameter():
    # 'g' ist ein globales Flask-Objekt für den aktuellen Request
    g.konto_id = request.args.get('Konto')

# 2. Hängt den Parameter automatisch an JEDES generierte url_for() an
@app.url_defaults
def add_konto_parameter(endpoint, values):
    # Wenn ein Konto ausgewählt ist und die URL noch keinen Konto-Parameter hat...
    if 'Konto' not in values and getattr(g, 'konto_id', None):
        values['Konto'] = g.konto_id


# --------------------------------------------------------------------------
# Allgemeine Routen
# --------------------------------------------------------------------------
@app.route("/favicon.ico")
def favicon():
    svg = """
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
        <text y=".9em" font-size="90">💰</text>
    </svg>
    """
    return Response(svg, mimetype = "image/svg+xml")


@app.route("/")
def uebersicht():
    """Startseite: Auswahl, wohin man möchte."""
    db = SessionLocal()
    try:
        # Lade alle Einträge aus der Tabelle Konten_Info
        konten = db.query(BuchungKontenInfo).order_by(BuchungKontenInfo.name.asc(),BuchungKontenInfo.id.desc()).all()

        # Saldo (in Cent) für jedes Konto je nach Kontoart berechnen
        salden: dict[int, int] = {}
        for k in konten:
            if "Girokonto" in k.art or "Tagesgeldkonto" in k.art:
                saldo = db.query(func.coalesce(func.sum(BuchungGiroTagesgeldkonto.betrag_cent), 0)).filter(BuchungGiroTagesgeldkonto.konten_info_id == k.id).scalar()
            elif "Aktiendepot" in k.art:
                saldo = db.query(func.coalesce(func.sum(BuchungAktie.gesamtsumme_cent), 0)).filter(BuchungAktie.konten_info_id == k.id).scalar()
            elif "Verrechnungskonto" in k.art:
                saldo = db.query(func.coalesce(func.sum(BuchungDividende.betrag_cent), 0)).filter(BuchungDividende.konten_info_id == k.id).scalar()
            else:
                saldo = 0

            salden[k.id] = int(saldo)

        return render_template(
            "uebersicht.html",
            konten = konten,
            salden=salden
        )
    except Exception as e:
        flash(f"Übersicht wurde nicht gefunden: {e}", "error")
        db.close()
        return render_template("uebersicht_failover.html")
    finally:
        db.close()


# --------------------------------------------------------------------------
# Start
# --------------------------------------------------------------------------
if __name__ == "__main__":
    # debug = True -> Änderungen werden automatisch neu geladen
    app.run(host='0.0.0.0', port=5000, debug = True)