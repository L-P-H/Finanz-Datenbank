from datetime import date, datetime
from decimal import InvalidOperation, Decimal

from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import func

from verwaltung_datenbanken import SessionLocal, BuchungDividende, BuchungAktieInfo, BuchungKontenInfo, raw_str_zu_hekto_int


# --------------------------------------------------------------------------
# Bereich: Dividende
# --------------------------------------------------------------------------
# Blueprint definieren
bp_dividende = Blueprint('dividende', __name__)

@bp_dividende.route("/dividende")
def dividende():
    """Dividende-Übersicht: Liste aller Buchungen + Salden."""
    sortierung = request.args.get('sortierung', '')
    Konto_id = int(request.args.get('Konto', ''))
    
    if    sortierung == "Name_asc":             sortierung_name         = "Name_desc"
    else:                                       sortierung_name         = "Name_asc"
    if    sortierung == "ID_asc":               sortierung_id           = "ID_desc"
    else:                                       sortierung_id           = "ID_asc"
    if    sortierung == "Dividende_desc":       sortierung_dividende    = "Dividende_asc"
    else:                                       sortierung_dividende    = "Dividende_desc"
    if    sortierung == "Dividende_pa_desc":    sortierung_dividende_pa = "Dividende_pa_asc"
    else:                                       sortierung_dividende_pa = "Dividende_pa_desc"
    if    sortierung == "Datum_desc":           sortierung_datum        = "Datum_asc"
    else:                                       sortierung_datum        = "Datum_desc"

    db = SessionLocal()
    try:
        if   sortierung == "Name_asc":      buchungen = db.query(BuchungDividende).join(BuchungAktieInfo, BuchungDividende.aktien_info_id == BuchungAktieInfo.id).filter(BuchungDividende.konten_info_id == Konto_id).order_by(BuchungAktieInfo.name.asc(),BuchungDividende.datum.desc(),BuchungDividende.id.desc()).all()
        elif sortierung == "Name_desc":     buchungen = db.query(BuchungDividende).join(BuchungAktieInfo, BuchungDividende.aktien_info_id == BuchungAktieInfo.id).filter(BuchungDividende.konten_info_id == Konto_id).order_by(BuchungAktieInfo.name.desc(),BuchungDividende.datum.desc(),BuchungDividende.id.desc()).all()  
        elif sortierung == "ID_asc":        buchungen = db.query(BuchungDividende).filter(BuchungDividende.konten_info_id == Konto_id).order_by(BuchungDividende.id.asc()).all()
        elif sortierung == "ID_desc":       buchungen = db.query(BuchungDividende).filter(BuchungDividende.konten_info_id == Konto_id).order_by(BuchungDividende.id.desc()).all()
        elif sortierung == "Dividende_asc": 
                                            buchungen = db.query(BuchungDividende).filter(BuchungDividende.konten_info_id == Konto_id).all()
                                            buchungen.sort(key=lambda x: (x.dividendenrendite_prozent, x.id))
        elif sortierung == "Dividende_desc":
                                            buchungen = db.query(BuchungDividende).filter(BuchungDividende.konten_info_id == Konto_id).all()
                                            buchungen.sort(key=lambda x: (x.dividendenrendite_prozent, x.id), reverse=True)
        elif sortierung == "Dividende_pa_asc":
                                            buchungen = db.query(BuchungDividende).filter(BuchungDividende.konten_info_id == Konto_id).all()
                                            buchungen.sort(key=lambda x: (x.dividendenrendite_prozent_pa, x.id))
        elif sortierung == "Dividende_pa_desc":
                                            buchungen = db.query(BuchungDividende).filter(BuchungDividende.konten_info_id == Konto_id).all()
                                            buchungen.sort(key=lambda x: (x.dividendenrendite_prozent_pa, x.id), reverse=True)
        elif sortierung == "Datum_asc":     buchungen = db.query(BuchungDividende).filter(BuchungDividende.konten_info_id == Konto_id).order_by(BuchungDividende.datum.asc(),BuchungDividende.id.asc()).all()
        else:                               buchungen = db.query(BuchungDividende).filter(BuchungDividende.konten_info_id == Konto_id).order_by(BuchungDividende.datum.desc(),BuchungDividende.id.desc()).all()

        Konto_art = db.query(BuchungKontenInfo).filter(BuchungKontenInfo.id == Konto_id).one()
        Aktien_Info = db.query(BuchungAktieInfo).order_by(BuchungAktieInfo.name.asc()).all()

        # Summen berechnen (in Cent)
        käufe    = db.query(func.coalesce(func.sum(BuchungDividende.betrag_cent), 0)).filter(BuchungDividende.betrag_cent >= 0).scalar()
        verkäufe = db.query(func.coalesce(func.sum(BuchungDividende.betrag_cent), 0)).filter(BuchungDividende.betrag_cent < 0).scalar()
        saldo    = käufe + verkäufe
        
        return render_template(
            "dividende.html",
            kontoart = Konto_art,
            aktien_info = Aktien_Info,
            buchungen = buchungen,
            käufe = käufe,
            verkäufe = verkäufe,
            saldo = saldo,
            heute = date.today().isoformat(),
            sortierung = sortierung,
            sortierung_name = sortierung_name,
            sortierung_id = sortierung_id,
            sortierung_dividende = sortierung_dividende,
            sortierung_dividende_pa = sortierung_dividende_pa,
            sortierung_datum = sortierung_datum
        )
    except Exception as e:
        flash(f"Dividende wurden nicht gefunden: {e}", "error")
        db.close()
        return redirect(url_for("uebersicht"))
    finally:
        db.close()


@bp_dividende.route("/dividende/hinzufuegen", methods = ["POST"])
def dividende_hinzufuegen():
    """Neue Buchung aus dem Formular speichern."""
    Konto_id = int(request.args.get('Konto', ''))
    
    id_raw = request.form.get("id", "").strip()
    datum_raw = request.form.get("datum", "").strip()
    name = request.form.get("name", "").strip()
    wkn = request.form.get("wkn", "").strip()
    betrag_raw = request.form.get("betrag", "").strip()
    notiz = request.form.get("notiz", "")

    # --- Validierung ---
    if id_raw:
        flash("ID erkannt -> Änderungsmodus", "ok")
    elif not (datum_raw and (name or wkn) and betrag_raw):
        flash("Bitte Datum, Name oder WKN und Gesamtsumme ausfüllen", "error")
        return redirect(url_for("dividende.dividende"))

    if datum_raw:
        try: datum = datetime.strptime(datum_raw, "%Y-%m-%d").date()
        except ValueError:
            flash("Ungültiges Datum", "error")
            return redirect(url_for("dividende.dividende"))
    else: datum = None

    if betrag_raw:
        try: betrag_cent = raw_str_zu_hekto_int(betrag_raw)
        except (InvalidOperation, ValueError):
            flash("Ungültiger Betrag. Beispiele: 10,50 oder -3.99", "error")
            return redirect(url_for("dividende.dividende"))
    else: betrag_cent = None

    db = SessionLocal()
    # Passende ID von Name oder WKN aus der Tabelle 'Aktien_Info' abfragen
    aktien_info = None
    if wkn:
        if id_raw: flash("Eintrag wird geändert", "warning")
        try: aktien_info = db.query(BuchungAktieInfo).filter(BuchungAktieInfo.wkn == wkn).one()
        except:
            flash("Ungleich 1 passende WKN gefunden.", "error")
            db.close()
            return redirect(url_for("dividende.dividende"))
    elif name:
        if id_raw: flash("Eintrag wird geändert", "warning")
        try: aktien_info = db.query(BuchungAktieInfo).filter(BuchungAktieInfo.name == name).one()
        except:
            flash("Ungleich 1 passenden Name gefunden.", "error")
            db.close()
            return redirect(url_for("dividende.dividende"))
    elif id_raw:
        flash("ID erkannt -> Änderungsmodus", "ok")
    else:
        flash("Ungültige WKN oder Name", "error")
        db.close()
        return redirect(url_for("dividende.dividende"))

    # Dividendeeintrag ändern
    if id_raw:
            try:
                dividende_eintrag = db.query(BuchungDividende).filter(BuchungDividende.id == id_raw).one()

                if datum:       dividende_eintrag.datum          = datum
                if aktien_info: dividende_eintrag.aktien_info_id = aktien_info.id
                if betrag_cent: dividende_eintrag.betrag_cent    = betrag_cent
                if notiz:       dividende_eintrag.notiz          = notiz

                db.commit()
                flash("Eintrag geändert", "ok")
            except Exception as e:
                flash(f"Beim Ändern eines Eintrags ist ein Fehler aufgetreten: {e}", "error")
                db.close()
                return redirect(url_for("dividende.dividende"))
    elif datum and aktien_info and betrag_cent:
        try:
            db.add(BuchungDividende(
                datum = datum,
                aktien_info_id = aktien_info.id,
                konten_info_id = Konto_id,
                betrag_cent = betrag_cent,
                notiz = notiz,
            ))
            db.commit()
            flash("Eintrag gespeichert", "ok")
        except Exception as e:
            flash(f"Beim Hinzufügen des Eintrags ist ein Fehler aufgetreten: {e}", "error")
            db.close()
            return redirect(url_for("dividende.dividende"))

    db.close()
    return redirect(url_for("dividende.dividende"))


@bp_dividende.route("/dividende/loeschen/<int:buchung_id>", methods = ["POST"])
def dividende_loeschen(buchung_id: int):
    """Eine Buchung löschen."""
    db = SessionLocal()
    try:
        obj = db.get(BuchungDividende, buchung_id)
        if obj:
            db.delete(obj)
            db.commit()
            flash("Eintrag gelöscht", "ok")
    except:
        flash("Eintrag wurde nicht gefunden", "error")
        db.close()
        return redirect(url_for("dividende.dividende"))

    db.close()
    return redirect(url_for("dividende.dividende"))