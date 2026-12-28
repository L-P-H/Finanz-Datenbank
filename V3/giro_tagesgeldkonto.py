from datetime import date, datetime
from decimal import InvalidOperation

from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import func

from verwaltung_datenbanken import SessionLocal, BuchungGiroTagesgeldkonto, BuchungKontenInfo, raw_str_zu_hekto_int


# --------------------------------------------------------------------------
# Bereich: Girokonto
# --------------------------------------------------------------------------
bp_girokonto = Blueprint('girokonto', __name__)


def _berechne_gehalt_vorsaetze(db, konto_id: int, jahre: int = 2) -> list[dict]:
    """Liefert für die letzten `jahre` Jahre Datum und Saldo vor Buchungen mit Name 'Gehalt'."""
    heute = date.today()
    try:
        stichtag = heute.replace(year=heute.year - jahre)
    except ValueError:
        stichtag = heute.replace(year=heute.year - jahre, day=28)

    alle_chronologisch = (
        db.query(BuchungGiroTagesgeldkonto)
        .filter(BuchungGiroTagesgeldkonto.konten_info_id == konto_id)
        .order_by(BuchungGiroTagesgeldkonto.datum.asc(), BuchungGiroTagesgeldkonto.id.asc())
        .all()
    )

    laufender_saldo_cent = 0
    treffer = []

    for b in alle_chronologisch:
        if b.datum >= stichtag and (b.name or "").strip().lower() == "gehalt":
            treffer.append({
                "datum": b.datum,
                "saldo_vorher_cent": laufender_saldo_cent,
                "gehalt_cent": b.betrag_cent,
            })
        laufender_saldo_cent += b.betrag_cent

    treffer.reverse()
    return treffer


@bp_girokonto.route("/girokonto")
def girokonto():
    """Girokonto-Übersicht: Liste aller Buchungen + Salden."""
    sortierung = request.args.get('sortierung', '')
    Konto_id = int(request.args.get('Konto', ''))

    if sortierung == "Name_asc":       sortierung_name = "Name_desc"
    else:                              sortierung_name = "Name_asc"
    if sortierung == "ID_asc":         sortierung_id = "ID_desc"
    else:                              sortierung_id = "ID_asc"
    if sortierung == "Kategorie_desc": sortierung_kategorie = "Kategorie_asc"
    else:                              sortierung_kategorie = "Kategorie_desc"
    if sortierung == "Datum_desc":     sortierung_datum = "Datum_asc"
    else:                              sortierung_datum = "Datum_desc"

    db = SessionLocal()
    try:
        if sortierung == "Name_asc":
            buchungen = db.query(BuchungGiroTagesgeldkonto).filter(BuchungGiroTagesgeldkonto.konten_info_id == Konto_id).order_by(BuchungGiroTagesgeldkonto.name.asc(), BuchungGiroTagesgeldkonto.datum.desc(), BuchungGiroTagesgeldkonto.id.desc()).all()
        elif sortierung == "Name_desc":
            buchungen = db.query(BuchungGiroTagesgeldkonto).filter(BuchungGiroTagesgeldkonto.konten_info_id == Konto_id).order_by(BuchungGiroTagesgeldkonto.name.desc(), BuchungGiroTagesgeldkonto.datum.desc(), BuchungGiroTagesgeldkonto.id.desc()).all()
        elif sortierung == "ID_asc":
            buchungen = db.query(BuchungGiroTagesgeldkonto).filter(BuchungGiroTagesgeldkonto.konten_info_id == Konto_id).order_by(BuchungGiroTagesgeldkonto.id.asc()).all()
        elif sortierung == "ID_desc":
            buchungen = db.query(BuchungGiroTagesgeldkonto).filter(BuchungGiroTagesgeldkonto.konten_info_id == Konto_id).order_by(BuchungGiroTagesgeldkonto.id.desc()).all()
        elif sortierung == "Kategorie_asc":
            buchungen = db.query(BuchungGiroTagesgeldkonto).filter(BuchungGiroTagesgeldkonto.konten_info_id == Konto_id).order_by(BuchungGiroTagesgeldkonto.kategorie.asc(), BuchungGiroTagesgeldkonto.datum.desc(), BuchungGiroTagesgeldkonto.id.desc()).all()
        elif sortierung == "Kategorie_desc":
            buchungen = db.query(BuchungGiroTagesgeldkonto).filter(BuchungGiroTagesgeldkonto.konten_info_id == Konto_id).order_by(BuchungGiroTagesgeldkonto.kategorie.desc(), BuchungGiroTagesgeldkonto.datum.desc(), BuchungGiroTagesgeldkonto.id.desc()).all()
        elif sortierung == "Datum_asc":
            buchungen = db.query(BuchungGiroTagesgeldkonto).filter(BuchungGiroTagesgeldkonto.konten_info_id == Konto_id).order_by(BuchungGiroTagesgeldkonto.datum.asc(), BuchungGiroTagesgeldkonto.id.asc()).all()
        else:
            buchungen = db.query(BuchungGiroTagesgeldkonto).filter(BuchungGiroTagesgeldkonto.konten_info_id == Konto_id).order_by(BuchungGiroTagesgeldkonto.datum.desc(), BuchungGiroTagesgeldkonto.id.desc()).all()

        Konto_art = db.query(BuchungKontenInfo).filter(BuchungKontenInfo.id == Konto_id).one()

        einnahmen = db.query(func.coalesce(func.sum(BuchungGiroTagesgeldkonto.betrag_cent), 0)).filter(BuchungGiroTagesgeldkonto.konten_info_id == Konto_id).filter(BuchungGiroTagesgeldkonto.betrag_cent >= 0).scalar()
        ausgaben  = db.query(func.coalesce(func.sum(BuchungGiroTagesgeldkonto.betrag_cent), 0)).filter(BuchungGiroTagesgeldkonto.konten_info_id == Konto_id).filter(BuchungGiroTagesgeldkonto.betrag_cent < 0).scalar()
        saldo     = einnahmen + ausgaben

        gehalt_vorsaetze = _berechne_gehalt_vorsaetze(db, Konto_id, jahre=2)

        namen_liste = [
            row[0].strip()
            for row in (
                db.query(BuchungGiroTagesgeldkonto.name).filter(BuchungGiroTagesgeldkonto.konten_info_id == Konto_id).distinct().order_by(BuchungGiroTagesgeldkonto.name.asc()).all()
            )
            if row[0] and row[0].strip()
        ]

        kategorien_liste = [
            row[0].strip()
            for row in (
                db.query(BuchungGiroTagesgeldkonto.kategorie).filter(BuchungGiroTagesgeldkonto.konten_info_id == Konto_id).distinct().order_by(BuchungGiroTagesgeldkonto.kategorie.asc()).all()
            )
            if row[0] and row[0].strip()
        ]

        return render_template(
            "giro_tagesgeldkonto.html",
            kontoart=Konto_art,
            buchungen=buchungen,
            einnahmen=einnahmen,
            ausgaben=ausgaben,
            saldo=saldo,
            gehalt_vorsaetze=gehalt_vorsaetze,
            heute=date.today().isoformat(),
            sortierung=sortierung,
            sortierung_name=sortierung_name,
            sortierung_id=sortierung_id,
            sortierung_kategorie=sortierung_kategorie,
            sortierung_datum=sortierung_datum,
            namen_liste=namen_liste,
            kategorien_liste=kategorien_liste
        )
    except Exception as e:
        flash(f"Einträge wurden nicht gefunden: {e}", "error")
        return redirect(url_for("uebersicht"))
    finally:
        db.close()


@bp_girokonto.route("/girokonto/hinzufuegen", methods = ["POST"])
def girokonto_hinzufuegen():
    """Neue Buchung aus dem Formular speichern."""
    Konto_id = int(request.args.get('Konto', ''))

    id_raw = request.form.get("id", "").strip()
    datum_raw = request.form.get("datum", "").strip()
    name = request.form.get("name", "").strip()
    kategorie = request.form.get("kategorie", "").strip()
    betrag_raw = request.form.get("betrag", "").strip()
    notiz = request.form.get("notiz", "")

    db = SessionLocal()
    konto_eintrag = None
    if id_raw:
        try:
            konto_eintrag = db.query(BuchungGiroTagesgeldkonto).filter(BuchungGiroTagesgeldkonto.id == id_raw).one()
            flash("ID erkannt -> Änderungsmodus", "ok")
        except:
            flash("Ungleich 1 passende ID gefunden. Probiere Eintrag neu anzulegen", "warning")
    elif not (datum_raw and name and kategorie and betrag_raw):
        flash("Bitte ID oder Datum, Name, Kategorie und Betrag ausfüllen", "error")
        db.close()
        return redirect(url_for("girokonto.girokonto"))

    if datum_raw:
        try: datum = datetime.strptime(datum_raw, "%Y-%m-%d").date()
        except ValueError:
            flash("Ungültiges Datum", "error")
            db.close()
            return redirect(url_for("girokonto.girokonto"))
    else:
        datum = None

    if betrag_raw:
        try: betrag_cent = raw_str_zu_hekto_int(betrag_raw)
        except (InvalidOperation, ValueError):
            flash("Ungültiger Betrag. Beispiele: 10,50 oder -3.99", "error")
            db.close()
            return redirect(url_for("girokonto.girokonto"))
    else:
        betrag_cent = None

    if konto_eintrag:
        flash("Eintrag wird geändert", "warning")
        try:
            if datum:       konto_eintrag.datum       = datum
            if name:        konto_eintrag.name        = name
            if kategorie:   konto_eintrag.kategorie   = kategorie
            if betrag_cent: konto_eintrag.betrag_cent = betrag_cent
            if notiz:       konto_eintrag.notiz       = notiz

            db.commit()
            flash("Eintrag geändert", "ok")
        except Exception as e:
            flash(f"Beim Ändern eines Eintrags ist ein Fehler aufgetreten: {e}", "error")
            db.close()
            return redirect(url_for("girokonto.girokonto"))
    elif datum and name and kategorie and betrag_cent:
        try:
            db.add(BuchungGiroTagesgeldkonto(
                datum = datum,
                name = name,
                kategorie = kategorie,
                konten_info_id = Konto_id,
                betrag_cent = betrag_cent,
                notiz = notiz,
            ))
            db.commit()
            flash("Eintrag gespeichert", "ok")
        except Exception as e:
            flash(f"Beim Hinzufügen des Eintrags ist ein Fehler aufgetreten: {e}", "error")
            db.close()
            return redirect(url_for("girokonto.girokonto"))

    db.close()
    return redirect(url_for("girokonto.girokonto"))


@bp_girokonto.route("/girokonto/loeschen/<int:buchung_id>", methods = ["POST"])
def girokonto_loeschen(buchung_id: int):
    """Eine Buchung löschen."""
    db = SessionLocal()
    try:
        obj = db.get(BuchungGiroTagesgeldkonto, buchung_id)
        if obj:
            db.delete(obj)
            db.commit()
            flash("Eintrag gelöscht", "ok")
    except:
        flash("Eintrag wurde nicht gefunden", "error")
        db.close()
        return redirect(url_for("girokonto.girokonto"))

    db.close()
    return redirect(url_for("girokonto.girokonto"))
