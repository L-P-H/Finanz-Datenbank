from datetime import date, datetime
from decimal import InvalidOperation

from flask import Blueprint, render_template, request, redirect, url_for, flash

from verwaltung_datenbanken import SessionLocal, BuchungAktieInfo, raw_str_zu_hekto_int


# --------------------------------------------------------------------------
# Bereich: Aktien Konfiguration
# --------------------------------------------------------------------------
# Blueprint definieren
bp_aktien_konfig = Blueprint('aktien_konfig', __name__)


@bp_aktien_konfig.route("/aktien_konfig")
def aktien_konfig():
    """Aktien-Übersicht: Liste aller Buchungen + Salden."""
    db = SessionLocal()
    try:
        buchungen = db.query(BuchungAktieInfo).order_by(BuchungAktieInfo.name.asc(),BuchungAktieInfo.id.desc()).all()
        Aktien_Info = db.query(BuchungAktieInfo).order_by(BuchungAktieInfo.name.asc()).all()
        
        return render_template(
            "konfig_aktien.html",
            aktien_info = Aktien_Info,
            buchungen = buchungen,
            heute = date.today().isoformat(),
        )
    except Exception as e:
        flash(f"Aktien wurden nicht gefunden: {e}", "error")
        db.close()
        return redirect(url_for("uebersicht"))
    finally:
        db.close()


@bp_aktien_konfig.route("/aktien_konfig/hinzufuegen", methods = ["POST"])
def aktien_konfig_hinzufuegen():
    """Neue Buchung aus dem Formular speichern."""
    id_raw = request.form.get("id", "").strip()
    datum_raw = request.form.get("datum", "").strip()
    name = request.form.get("name", "").strip()
    wkn = request.form.get("wkn", "").strip()
    art = request.form.get("art", "").strip()
    wert_raw = request.form.get("wert", "").strip()
    notiz = request.form.get("notiz", "")

    # --- Validierung ---
    if not (datum_raw and (id_raw or name or wkn)):
        flash("Bitte Datum und ID, Name oder WKN ausfüllen", "error")
        return redirect(url_for("aktien_konfig.aktien_konfig"))

    try: datum = datetime.strptime(datum_raw, "%Y-%m-%d").date()
    except ValueError:
        flash("Ungültiges Datum", "error")
        return redirect(url_for("aktien_konfig.aktien_konfig"))

    if wert_raw:
        try: wert_aktuell_cent = raw_str_zu_hekto_int(wert_raw)
        except (InvalidOperation, ValueError):
            flash("Ungültiger Betrag. Beispiele: 10,50 oder -3.99", "error")
            return redirect(url_for("aktien_konfig.aktien_konfig"))
    else:
        wert_aktuell_cent = None

    db = SessionLocal()
    # Passende ID von Name oder WKN aus der Tabelle 'Aktien_Info' abfragen
    aktien_info = None
    if id_raw:
        try: aktien_info = db.query(BuchungAktieInfo).filter(BuchungAktieInfo.id == id_raw).one()
        except: flash("Ungleich 1 passende ID gefunden. Probiere Aktie neu anzulegen", "warning")
    elif wkn:
        try: aktien_info = db.query(BuchungAktieInfo).filter(BuchungAktieInfo.wkn == wkn).one()
        except: flash("Ungleich 1 passende WKN gefunden. Probiere Aktie neu anzulegen", "warning")
    elif name:
        try: aktien_info = db.query(BuchungAktieInfo).filter(BuchungAktieInfo.name == name).one()
        except: flash("Ungleich 1 passenden Name gefunden. Probiere Aktie neu anzulegen", "warning")
    else:
        flash("Ungültige ID, WKN oder Name", "error")
        db.close()
        return redirect(url_for("aktien_konfig.aktien_konfig"))

    # Aktie ändern
    if aktien_info:
        try:
            if wkn:               aktien_info.wkn               = wkn
            if name:              aktien_info.name              = name
            if art:               aktien_info.art               = art
            if wert_aktuell_cent: aktien_info.wert_aktuell_cent = wert_aktuell_cent
            aktien_info.datum = datum
            if notiz:             aktien_info.notiz             = notiz

            db.commit()
            flash("Eintrag geändert", "ok")
        except:
            flash("Beim Ändern einer Aktie ist ein Fehler aufgetreten", "error")
            db.close()
            return redirect(url_for("aktien_konfig.aktien_konfig"))
    # Aktie neu anlegen
    elif wkn and name and art and wert_aktuell_cent and datum:
        try:
            if id_raw:
                db.add(BuchungAktieInfo(
                    id = int(id_raw),
                    wkn = wkn,
                    name = name,
                    art = art,
                    wert_aktuell_cent = wert_aktuell_cent,
                    datum = datum,
                    notiz = notiz,
                ))
            else:
                db.add(BuchungAktieInfo(
                    wkn = wkn,
                    name = name,
                    art = art,
                    wert_aktuell_cent = wert_aktuell_cent,
                    datum = datum,
                    notiz = notiz,
                ))
            db.commit()
            flash("Aktie angelegt", "ok")
        except:
            flash("Beim Hinzufügen einer neuen Aktie ist ein Fehler aufgetreten. Möglicherweise gibt es ID, Name oder WKN schon", "error")
            db.close()
            return redirect(url_for("aktien_konfig.aktien_konfig"))
    else:
        flash("Aktie wurde nicht gefunden. Bitte alle Felder ausfüllen um die Aktie anzulegen", "error")
        db.close()
        return redirect(url_for("aktien_konfig.aktien_konfig"))

    db.close()
    return redirect(url_for("aktien_konfig.aktien_konfig"))


@bp_aktien_konfig.route("/aktien_konfig/loeschen/<int:buchung_id>", methods = ["POST"])
def aktien_konfig_loeschen(buchung_id: int):
    """Eine Buchung löschen."""
    db = SessionLocal()
    try:
        obj = db.get(BuchungAktieInfo, buchung_id)
        if obj:
            db.delete(obj)
            db.commit()
            flash("Eintrag gelöscht.", "ok")
    except:
        flash("Aktie wurde nicht gefunden", "error")
        db.close()
        return redirect(url_for("aktien_konfig.aktien_konfig"))

    db.close()
    return redirect(url_for("aktien_konfig.aktien_konfig"))