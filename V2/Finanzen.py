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

from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from flask import Flask, Response, render_template, request, redirect, url_for, flash
from sqlalchemy import create_engine, Integer, String, Date, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

# --------------------------------------------------------------------------
# Grundkonfiguration
# --------------------------------------------------------------------------
app = Flask(__name__)
app.secret_key = "2f@9a@txg@sPSY4JQ7hZQJmPSQE$3cAK"  # für Flash-Meldungen

# Die Datenbank ist eine einzige Datei: Finanzen.db (liegt im Projektordner)
engine = create_engine("sqlite:///Finanzen.db", echo=False)
SessionLocal = sessionmaker(bind=engine)


# --------------------------------------------------------------------------
# Datenbank-Modell
# --------------------------------------------------------------------------
class Base(DeclarativeBase):
    pass


class Buchung(Base):
    """Eine einzelne Buchung (Einnahme oder Ausgabe) auf dem Girokonto."""
    __tablename__ = "Girokonto"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    datum: Mapped[date] = mapped_column(Date, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    kategorie: Mapped[str] = mapped_column(String(80), nullable=False)
    # Betrag in CENT, vorzeichenbehaftet: +Einnahme / -Ausgabe
    betrag_cent: Mapped[int] = mapped_column(Integer, nullable=False)
    notiz: Mapped[str] = mapped_column(String(255), default="")

    # --- Praktische Hilfen für die Anzeige ---
    @property
    def betrag_euro(self) -> Decimal:
        """Betrag als Euro-Decimal, z. B. 10.50"""
        return Decimal(self.betrag_cent) / 100

    @property
    def typ(self) -> str:
        return "Einnahme" if self.betrag_cent >= 0 else "Ausgabe"


# Tabellen anlegen, falls sie noch nicht existieren
Base.metadata.create_all(engine)


# --------------------------------------------------------------------------
# Hilfsfunktionen
# --------------------------------------------------------------------------
def euro_str_zu_cent(text: str) -> int:
    """Wandelt eine Eingabe wie '10,50', '-3.99' oder '12' in Cent (int) um."""
    text = text.strip().replace(",", ".")
    betrag = Decimal(text)  # kann InvalidOperation werfen -> vom Aufrufer gefangen
    # auf 2 Nachkommastellen runden und in Cent umrechnen
    return int((betrag * 100).quantize(Decimal("1")))


# Ein einfacher Jinja-Filter, um Cent hübsch als Euro darzustellen
@app.template_filter("euro")
def format_euro(cent: int) -> str:
    euro = Decimal(cent) / 100
    # deutsches Format: 1.234,56 €
    s = f"{euro:,.2f}"                      # -> 1,234.56
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{s} €"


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
    return Response(svg, mimetype="image/svg+xml")


@app.route("/")
def uebersicht():
    """Startseite: Auswahl, wohin man möchte."""
    return render_template("uebersicht.html")


# --------------------------------------------------------------------------
# Bereich: Girokonto
# --------------------------------------------------------------------------
@app.route("/girokonto")
def girokonto():
    """Girokonto-Übersicht: Liste aller Buchungen + Salden."""
    db = SessionLocal()
    try:
        buchungen = db.query(Buchung).order_by(Buchung.datum.desc(),
                                               Buchung.id.desc()).all()

        # Summen berechnen (in Cent)
        einnahmen = db.query(func.coalesce(func.sum(Buchung.betrag_cent), 0)) \
                      .filter(Buchung.betrag_cent >= 0).scalar()
        ausgaben = db.query(func.coalesce(func.sum(Buchung.betrag_cent), 0)) \
                     .filter(Buchung.betrag_cent < 0).scalar()
        saldo = einnahmen + ausgaben

        return render_template(
            "girokonto.html",
            buchungen=buchungen,
            einnahmen=einnahmen,
            ausgaben=ausgaben,
            saldo=saldo,
            heute=date.today().isoformat(),
        )
    finally:
        db.close()


@app.route("/girokonto/hinzufuegen", methods=["POST"])
def girokonto_hinzufuegen():
    """Neue Buchung aus dem Formular speichern."""
    datum_raw = request.form.get("datum", "").strip()
    name = request.form.get("name", "").strip()
    kategorie = request.form.get("kategorie", "").strip()
    betrag_raw = request.form.get("betrag", "").strip()
    notiz = request.form.get("notiz", "").strip()

    # --- Validierung ---
    if not (datum_raw and name and kategorie and betrag_raw):
        flash("Bitte Datum, Name, Kategorie und Betrag ausfüllen.", "error")
        return redirect(url_for("girokonto"))

    try:
        datum = datetime.strptime(datum_raw, "%Y-%m-%d").date()
    except ValueError:
        flash("Ungültiges Datum.", "error")
        return redirect(url_for("girokonto"))

    try:
        betrag_cent = euro_str_zu_cent(betrag_raw)
    except (InvalidOperation, ValueError):
        flash("Ungültiger Betrag. Beispiele: 10,50 oder -3.99", "error")
        return redirect(url_for("girokonto"))

    db = SessionLocal()
    try:
        db.add(Buchung(
            datum=datum,
            name=name,
            kategorie=kategorie,
            betrag_cent=betrag_cent,
            notiz=notiz,
        ))
        db.commit()
        flash("Buchung gespeichert. ✅", "ok")
    finally:
        db.close()

    return redirect(url_for("girokonto"))


@app.route("/girokonto/loeschen/<int:buchung_id>", methods=["POST"])
def girokonto_loeschen(buchung_id: int):
    """Eine Buchung löschen."""
    db = SessionLocal()
    try:
        obj = db.get(Buchung, buchung_id)
        if obj:
            db.delete(obj)
            db.commit()
            flash("Buchung gelöscht.", "ok")
    finally:
        db.close()
    return redirect(url_for("girokonto"))


# --------------------------------------------------------------------------
# Bereiche: Aktien / Dividende / Aktiendepot (Platzhalter)
# --------------------------------------------------------------------------
@app.route("/aktien")
def aktien():
    return render_template("aktien.html")


@app.route("/dividende")
def dividende():
    return render_template("dividende.html")


@app.route("/aktiendepot")
def aktiendepot():
    return render_template("aktiendepot.html")


# --------------------------------------------------------------------------
# Start
# --------------------------------------------------------------------------
if __name__ == "__main__":
    # debug=True -> Änderungen werden automatisch neu geladen
    app.run(debug=True)
