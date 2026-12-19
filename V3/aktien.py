from datetime import date, datetime
from decimal import InvalidOperation, Decimal

from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import func

from verwaltung_datenbanken import SessionLocal, BuchungAktie, BuchungAktieInfo, BuchungKontenInfo, raw_str_zu_hekto_int, raw_str_zu_milli_int


# --------------------------------------------------------------------------
# Bereich: Aktien
# --------------------------------------------------------------------------
# Blueprint definieren
bp_aktien = Blueprint('aktien', __name__)


@bp_aktien.route("/aktien")
def aktien():
    """Aktien-Übersicht: Liste aller Buchungen + Salden."""
    sortierung = request.args.get('sortierung', '')
    Konto_id = int(request.args.get('Konto', ''))
    
    if    sortierung == "Name_asc":   sortierung_name  = "Name_desc"
    else:                             sortierung_name  = "Name_asc"
    if    sortierung == "ID_asc":     sortierung_id    = "ID_desc"
    else:                             sortierung_id    = "ID_asc"
    if    sortierung == "Datum_desc": sortierung_datum = "Datum_asc"
    else:                             sortierung_datum = "Datum_desc"

    db = SessionLocal()
    try:
        if   sortierung == "Name_asc":  buchungen = db.query(BuchungAktie).join(BuchungAktieInfo, BuchungAktie.aktien_info_id == BuchungAktieInfo.id).filter(BuchungAktie.konten_info_id == Konto_id).order_by(BuchungAktieInfo.name.asc(),BuchungAktie.datum.desc(),BuchungAktie.id.desc()).all()
        elif sortierung == "Name_desc": buchungen = db.query(BuchungAktie).join(BuchungAktieInfo, BuchungAktie.aktien_info_id == BuchungAktieInfo.id).filter(BuchungAktie.konten_info_id == Konto_id).order_by(BuchungAktieInfo.name.desc(),BuchungAktie.datum.desc(),BuchungAktie.id.desc()).all()  
        elif sortierung == "ID_asc":    buchungen = db.query(BuchungAktie).filter(BuchungAktie.konten_info_id == Konto_id).order_by(BuchungAktie.id.asc()).all()
        elif sortierung == "ID_desc":   buchungen = db.query(BuchungAktie).filter(BuchungAktie.konten_info_id == Konto_id).order_by(BuchungAktie.id.desc()).all()
        elif sortierung == "Datum_asc": buchungen = db.query(BuchungAktie).filter(BuchungAktie.konten_info_id == Konto_id).order_by(BuchungAktie.datum.asc(),BuchungAktie.id.asc()).all()
        else:                           buchungen = db.query(BuchungAktie).filter(BuchungAktie.konten_info_id == Konto_id).order_by(BuchungAktie.datum.desc(),BuchungAktie.id.desc()).all()

        Konto_art = db.query(BuchungKontenInfo).filter(BuchungKontenInfo.id == Konto_id).one()
        Aktien_Info = db.query(BuchungAktieInfo).order_by(BuchungAktieInfo.name.asc()).all()

        # Summen berechnen (in Cent)
        käufe    = db.query(func.coalesce(func.sum(BuchungAktie.gesamtsumme_cent), 0)).filter(BuchungAktie.gesamtsumme_cent >= 0).scalar()
        verkäufe = db.query(func.coalesce(func.sum(BuchungAktie.gesamtsumme_cent), 0)).filter(BuchungAktie.gesamtsumme_cent < 0).scalar()
        saldo    = käufe + verkäufe
        
        return render_template(
            "aktien.html",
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
            sortierung_datum = sortierung_datum
        )
    except Exception as e:
        flash(f"Aktien wurden nicht gefunden: {e}", "error")
        db.close()
        return redirect(url_for("uebersicht"))
    finally:
        db.close()


@bp_aktien.route("/aktien/hinzufuegen", methods = ["POST"])
def aktien_hinzufuegen():
    """Neue Buchung aus dem Formular speichern."""
    Konto_id = int(request.args.get('Konto', ''))
    
    id_raw = request.form.get("id", "").strip()
    datum_raw = request.form.get("datum", "").strip()
    name = request.form.get("name", "").strip()
    wkn = request.form.get("wkn", "").strip()
    art = request.form.get("art", "").strip()
    gesamtsumme_raw = request.form.get("gesamtsumme", "").strip()
    menge_raw = request.form.get("menge", "").strip()
    notiz = request.form.get("notiz", "")

    # --- Validierung ---
    if id_raw:
        flash("ID erkannt -> Änderungsmodus", "ok")
    elif not (datum_raw and (name or wkn) and gesamtsumme_raw and menge_raw):
        flash("Bitte Datum, Name oder WKN, Gesamtsumme und Menge ausfüllen", "error")
        return redirect(url_for("aktien.aktien"))

    if datum_raw:
        try: datum = datetime.strptime(datum_raw, "%Y-%m-%d").date()
        except ValueError:
            flash("Ungültiges Datum", "error")
            return redirect(url_for("aktien.aktien"))
    else:
        datum = None

    if gesamtsumme_raw:
        try: gesamtsumme_cent = raw_str_zu_hekto_int(gesamtsumme_raw)
        except (InvalidOperation, ValueError):
            flash("Ungültiger Betrag. Beispiele: 10,50 oder -3.99", "error")
            return redirect(url_for("aktien.aktien"))
    else:
        gesamtsumme_cent = None

    if menge_raw:
        try: menge_milli = raw_str_zu_milli_int(menge_raw)
        except (InvalidOperation, ValueError):
            flash("Ungültige Menge. Beispiele: 10,50 oder 3.99", "error")
            return redirect(url_for("aktien.aktien"))
    else:
        menge_milli = None

    db = SessionLocal()
    # Passende ID von Name oder WKN aus der Tabelle 'Aktien_Info' abfragen
    aktien_info = None
    if wkn:
        if id_raw: flash("Eintrag wird geändert", "warning")
        try: aktien_info = db.query(BuchungAktieInfo).filter(BuchungAktieInfo.wkn == wkn).one()
        except: flash("Ungleich 1 passende WKN gefunden. Probiere Aktie neu anzulegen", "warning")
    elif name:
        if id_raw: flash("Eintrag wird geändert", "warning")
        try: aktien_info = db.query(BuchungAktieInfo).filter(BuchungAktieInfo.name == name).one()
        except: flash("Ungleich 1 passenden Name gefunden. Probiere Aktie neu anzulegen", "warning")
    elif id_raw:
        flash("ID erkannt -> Änderungsmodus", "ok")
    else:
        flash("Ungültige WKN oder Name", "error")
        db.close()
        return redirect(url_for("aktien.aktien"))

    # Aktie neu anlegen
    if aktien_info:
        pass
    elif wkn and name and art and gesamtsumme_cent and menge_milli and datum:
        try:
            db.add(BuchungAktieInfo(
                wkn = wkn,
                name = name,
                art = art,
                wert_aktuell_cent = abs(int(gesamtsumme_cent / Decimal(menge_milli/1000))),
                datum = datum,
                notiz = notiz,
            ))
            db.commit()
            flash("Aktie angelegt", "ok")
            # Passende ID von WKN aus der Tabelle 'Aktien_Info' abfragen
        except Exception as e:
            flash(f"Beim Hinzufügen einer neuen Aktie ist ein Fehler aufgetreten: {e}", "error")
            db.close()
            return redirect(url_for("aktien.aktien"))
        aktien_info = db.query(BuchungAktieInfo).filter(BuchungAktieInfo.wkn == wkn).one()
    elif id_raw:
        flash("Kein Eintrag angelegt", "warning")
    else:
        flash("Aktie wurde nicht gefunden. Bitte alle Felder ausfüllen um die Aktie anzulegen", "error")
        db.close()
        return redirect(url_for("aktien.aktien"))

    # Aktieneintrag hinzufügen
    if id_raw:
            try:
                aktien_eintrag = db.query(BuchungAktie).filter(BuchungAktie.id == id_raw).one()
            
                if datum:            aktien_eintrag.datum            = datum
                if aktien_info:      aktien_eintrag.aktien_info_id   = aktien_info.id
                if gesamtsumme_cent: aktien_eintrag.gesamtsumme_cent = gesamtsumme_cent
                if menge_milli:      aktien_eintrag.menge_milli      = menge_milli
                if notiz:            aktien_eintrag.notiz            = notiz

                db.commit()
                flash("Eintrag geändert", "ok")
            except Exception as e:
                flash(f"Beim Ändern eines Eintrags ist ein Fehler aufgetreten: {e}", "error")
                db.close()
                return redirect(url_for("aktien.aktien"))
    elif datum and aktien_info and gesamtsumme_cent and menge_milli:
        try:
            db.add(BuchungAktie(
                datum = datum,
                aktien_info_id = aktien_info.id,
                konten_info_id = Konto_id,
                gesamtsumme_cent = gesamtsumme_cent,
                menge_milli = menge_milli,
                notiz = notiz,
            ))
            db.commit()
            flash("Eintrag gespeichert", "ok")
        except Exception as e:
            flash(f"Beim Hinzufügen des Eintrags ist ein Fehler aufgetreten: {e}", "error")
            db.close()
            return redirect(url_for("aktien.aktien"))

    db.close()
    return redirect(url_for("aktien.aktien"))


@bp_aktien.route("/aktien/loeschen/<int:buchung_id>", methods = ["POST"])
def aktien_loeschen(buchung_id: int):
    """Eine Buchung löschen."""
    db = SessionLocal()
    try:
        obj = db.get(BuchungAktie, buchung_id)
        if obj:
            db.delete(obj)
            db.commit()
            flash("Eintrag gelöscht", "ok")
    except:
        flash("Eintrag wurde nicht gefunden", "error")
        db.close()
        return redirect(url_for("aktien.aktien"))

    db.close()
    return redirect(url_for("aktien.aktien"))