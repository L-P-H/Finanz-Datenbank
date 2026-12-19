from flask import Blueprint, render_template, request, redirect, url_for, flash

from verwaltung_datenbanken import SessionLocal, BuchungKontenInfo


# --------------------------------------------------------------------------
# Bereich: Konten Konfiguration
# --------------------------------------------------------------------------
# Blueprint definieren
bp_konten_konfig = Blueprint('konten_konfig', __name__)


@bp_konten_konfig.route("/konten_konfig")
def konten_konfig():
    """Konten-Übersicht: Liste aller Buchungen + Salden."""
    db = SessionLocal()
    try:
        buchungen = db.query(BuchungKontenInfo).order_by(BuchungKontenInfo.name.asc(),BuchungKontenInfo.id.desc()).all()
        
        return render_template(
            "konfig_konten.html",
            buchungen = buchungen,
        )
    except Exception as e:
        flash(f"Konten wurden nicht gefunden: {e}", "error")
        db.close()
        return redirect(url_for("uebersicht"))
    finally:
        db.close()


@bp_konten_konfig.route("/konten_konfig/hinzufuegen", methods = ["POST"])
def konten_konfig_hinzufuegen():
    """Neue Buchung aus dem Formular speichern."""
    id_raw = request.form.get("id", "").strip()
    name = request.form.get("name", "").strip()
    art = request.form.get("art", "").strip()
    icon = request.form.get("icon", "").strip()
    notiz = request.form.get("notiz", "")

    # --- Validierung ---
    if not (id_raw or name):
        flash("Bitte ID oder Name ausfüllen", "error")
        return redirect(url_for("konten_konfig.konten_konfig"))


    db = SessionLocal()
    # Passende ID von Name oder WKN aus der Tabelle 'Konten_Info' abfragen
    konten_info = None
    if id_raw:
        try: konten_info = db.query(BuchungKontenInfo).filter(BuchungKontenInfo.id == id_raw).one()
        except: flash("Ungleich 1 passende ID gefunden. Probiere Konto neu anzulegen", "warning")
    elif name:
        try: konten_info = db.query(BuchungKontenInfo).filter(BuchungKontenInfo.name == name).one()
        except: flash("Ungleich 1 passenden Name gefunden. Probiere Konto neu anzulegen", "error")
    else:
        flash("Ungültige ID oder Name", "error")
        db.close()
        return redirect(url_for("konten_konfig.konten_konfig"))

    # Konto ändern
    if konten_info:
        try:
            if name:  konten_info.name  = name
            if art:   konten_info.art   = art
            if icon:   konten_info.icon = icon
            if notiz: konten_info.notiz = notiz

            db.commit()
            flash("Eintrag geändert", "ok")
        except:
            flash("Beim Ändern eines Kontos ist ein Fehler aufgetreten", "error")
            db.close()
            return redirect(url_for("konten_konfig.konten_konfig"))
    # Konto neu anlegen
    elif name and art:
        try:
            if id_raw:
                db.add(BuchungKontenInfo(
                    id = int(id_raw),
                    name = name,
                    art = art,
                    icon = icon,
                    notiz = notiz,
                ))
            else:
                db.add(BuchungKontenInfo(
                    name = name,
                    art = art,
                    icon = icon,
                    notiz = notiz,
                ))
            db.commit()
            flash("Konto angelegt", "ok")
        except Exception as e:
            flash(f"Beim Hinzufügen eines neuen Kontos ist ein Fehler aufgetreten. Möglicherweise gibt es ID oder Name schon: {e}", "error")
            db.close()
            return redirect(url_for("konten_konfig.konten_konfig"))
    else:
        flash("Konto wurde nicht gefunden. Bitte alle Felder ausfüllen um das Konto anzulegen", "error")
        db.close()
        return redirect(url_for("konten_konfig.konten_konfig"))

    db.close()
    return redirect(url_for("konten_konfig.konten_konfig"))


@bp_konten_konfig.route("/konten_konfig/loeschen/<int:buchung_id>", methods = ["POST"])
def konten_konfig_loeschen(buchung_id: int):
    """Eine Buchung löschen."""
    db = SessionLocal()
    try:
        obj = db.get(BuchungKontenInfo, buchung_id)
        if obj:
            db.delete(obj)
            db.commit()
            flash("Eintrag gelöscht.", "ok")
    except:
        flash("Konto wurde nicht gefunden", "error")
        db.close()
        return redirect(url_for("konten_konfig.konten_konfig"))

    db.close()
    return redirect(url_for("konten_konfig.konten_konfig"))