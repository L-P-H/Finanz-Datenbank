import json
from datetime import date
from collections import defaultdict
from flask import Blueprint, render_template, redirect, url_for, flash
from sqlalchemy import func

from verwaltung_datenbanken import SessionLocal, BuchungAktie, BuchungAktieInfo, BuchungDividende, BuchungBetragDepot

# --------------------------------------------------------------------------
# Bereich: Aktiendepot
# --------------------------------------------------------------------------
bp_aktiendepot = Blueprint('aktiendepot', __name__)

@bp_aktiendepot.route("/aktiendepot")
def aktiendepot():
    return render_template(
        "aktiendepot.html"
    )


@bp_aktiendepot.route("/aktiendepot_aktiensumme_dividende")
def aktiendepot_aktiensumme_dividende():
    db = SessionLocal()
    try:
        # 1. Alle Aktien aus Aktien_Info laden
        aktien_liste = db.query(BuchungAktieInfo).order_by(BuchungAktieInfo.name.asc()).all()

        # Data-Strukturen für Chart.js vorbereiten
        # ------------------------------------------------------------------
        # Transaktions-Verlauf für Gesamtsumme (Käufe / Verkäufe)
        # ------------------------------------------------------------------
        # Alle Buchungen chronologisch sortiert laden
        aktien_buchungen = db.query(BuchungAktie).order_by(BuchungAktie.datum.asc(), BuchungAktie.id.asc()).all()
        
        # Kumulierter Verlauf pro Aktie
        # Format: { aktie_id: [ {"x": "YYYY-MM-DD", "y": gesamtsumme_euro}, ... ] }
        verlauf_pro_aktie = defaultdict(list)
        kumuliert_cent = defaultdict(int)

        for b in aktien_buchungen:
            aktien_info_id = b.aktien_info_id
            kumuliert_cent[aktien_info_id] += b.gesamtsumme_cent
            verlauf_pro_aktie[aktien_info_id].append({
                "x": b.datum.strftime("%Y-%m-%d"),
                "y": round(kumuliert_cent[aktien_info_id] / 100.0, 2)
            })

        # ------------------------------------------------------------------
        # Jährliche Dividendenrendite pro Aktie
        # ------------------------------------------------------------------
        # Gesamtsumme der Investition bis zu jedem Jahresende / Datum ermitteln
        dividenden_buchungen = db.query(BuchungDividende).order_by(BuchungDividende.datum.asc(), BuchungDividende.id.asc()).all()
        
        # Jährliche Dividenden in Cent aggregieren: { aktie_id: { jahr: summe_cent } }
        dividende_jahre = defaultdict(lambda: defaultdict(int))
        for d in dividenden_buchungen:
            jahr = d.datum.year
            dividende_jahre[d.aktien_info_id][jahr] += d.betrag_cent

        # Prozentuale Dividendenrendite pro Jahr berechnen: (Summe Dividenden / Gesamtsumme Käufe) * 100
        # Format: { aktie_id: [ {"x": "YYYY-12-31", "y": prozent_rendite}, ... ] }
        dividenden_pro_aktie = defaultdict(list)
        
        for aktien_info_id, jahre_data in dividende_jahre.items():
            for jahr, summe_div_cent in sorted(jahre_data.items()):
                # Investierter Gesamtbetrag (Käufe) bis Ende des jeweiligen Jahres ermitteln
                invest_cent = db.query(func.coalesce(func.sum(BuchungAktie.gesamtsumme_cent), 0)).filter(BuchungAktie.aktien_info_id == aktien_info_id).filter(func.strftime('%Y', BuchungAktie.datum) <= str(jahr)).scalar()
                
                if invest_cent > 0:
                    rendite = round((summe_div_cent / float(invest_cent)) * 100.0, 2)
                else:
                    rendite = 0.0

                dividenden_pro_aktie[aktien_info_id].append({
                    "x": f"{jahr}-12-31",
                    "y": rendite
                })

        # ------------------------------------------------------------------
        # JSON-Payload für das Frontend bauen
        # ------------------------------------------------------------------
        aktien_data = []
        for a in aktien_liste:
            aktien_data.append({
                "id": a.id,
                "name": a.name,
                "wkn": a.wkn,
                "art": a.art,
                "verlauf": verlauf_pro_aktie.get(a.id, []),
                "dividendenrendite": dividenden_pro_aktie.get(a.id, [])
            })

        return render_template(
            "aktiendepot_aktiensumme_dividende.html",
            aktien_liste = aktien_liste,
            aktien_json = json.dumps(aktien_data)
        )

    except Exception as e:
        flash(f"Fehler beim Laden des Aktiendepots: {e}", "error")
        db.close()
        return redirect(url_for("uebersicht"))
    finally:
        db.close()


@bp_aktiendepot.route("/aktiendepot_refinanzierung")
def aktiendepot_refinanzierung():
    db = SessionLocal()
    try:
        aktien_liste = db.query(BuchungAktieInfo).order_by(BuchungAktieInfo.name.asc()).all()

        # Kauf-/Verkaufssumme pro Aktie (in Cent)
        summen_aktien: dict[int, int] = {
            aktien_id: int(summe)
            for aktien_id, summe in (
                db.query(
                    BuchungAktie.aktien_info_id,
                    func.coalesce(func.sum(BuchungAktie.gesamtsumme_cent), 0),
                )
                .group_by(BuchungAktie.aktien_info_id)
                .all()
            )
        }

        # Dividenden-Summe pro Aktie (in Cent)
        summen_dividende: dict[int, int] = {
            aktien_id: int(summe)
            for aktien_id, summe in (
                db.query(
                    BuchungDividende.aktien_info_id,
                    func.coalesce(func.sum(BuchungDividende.betrag_cent), 0),
                )
                .group_by(BuchungDividende.aktien_info_id)
                .all()
            )
        }

        refinanzierung_data = []
        for a in aktien_liste:
            kauf_verkauf_cent = summen_aktien.get(a.id, 0)
            dividende_cent = summen_dividende.get(a.id, 0)

            kauf_verkauf_euro = round(kauf_verkauf_cent / 100.0, 2)
            kauf_verkauf_abs_euro = round(abs(kauf_verkauf_cent) / 100.0, 2)
            dividende_euro = round(dividende_cent / 100.0, 2)

            refinanzierung_data.append({
                "id": a.id,
                "name": a.name,
                "wkn": a.wkn,
                "art": a.art,
                "kauf_verkauf_euro": kauf_verkauf_euro,
                "kauf_verkauf_abs_euro": kauf_verkauf_abs_euro,
                "ist_negativ_kauf_verkauf": kauf_verkauf_cent < 0,
                "dividende_euro": dividende_euro,
                "kauf_verkauf_cent": kauf_verkauf_cent,
                "dividende_cent": dividende_cent,
            })

        return render_template(
            "aktiendepot_refinanzierung.html",
            aktien_liste=aktien_liste,
            refinanzierung_json=json.dumps(refinanzierung_data)
        )

    except Exception as e:
        flash(f"Fehler beim Laden der Refinanzierungsübersicht: {e}", "error")
        db.close()
        return redirect(url_for("uebersicht"))
    finally:
        db.close()


@bp_aktiendepot.route("/aktiendepot_depotentwicklung")
def aktiendepot_depotentwicklung():
    db = SessionLocal()
    try:
        aktien_liste = db.query(BuchungAktieInfo).all()
        kurse_cent: dict[int, int] = {a.id: int(a.wert_aktuell_cent) for a in aktien_liste}

        aktien_buchungen = (
            db.query(BuchungAktie)
            .order_by(BuchungAktie.datum.asc(), BuchungAktie.id.asc())
            .all()
        )
        dividenden_buchungen = (
            db.query(BuchungDividende)
            .order_by(BuchungDividende.datum.asc(), BuchungDividende.id.asc())
            .all()
        )
        betrag_depot_eintraege = (
            db.query(BuchungBetragDepot)
            .order_by(BuchungBetragDepot.datum.asc(), BuchungBetragDepot.id.asc())
            .all()
        )

        # Gespeicherte Depotwerte nach Datum gruppieren (falls mehrere Konten existieren, werden sie summiert)
        depot_werte_nach_datum: dict[date, int] = defaultdict(int)
        for eintrag in betrag_depot_eintraege:
            depot_werte_nach_datum[eintrag.datum] += int(eintrag.wert_cent)

        # Frühestes Jahr aus allen relevanten Tabellen ermitteln
        jahre_kandidaten = (
            [b.datum.year for b in aktien_buchungen]
            + [d.datum.year for d in dividenden_buchungen]
            + [e.datum.year for e in betrag_depot_eintraege]
        )
        heute = date.today()
        if not jahre_kandidaten:
            return render_template(
                "aktiendepot_depotentwicklung.html",
                zeilen=[],
                chart_json=json.dumps([])
            )

        start_jahr = min(jahre_kandidaten)
        end_jahr = heute.year

        zeilen = []
        vorjahr_depot: int | None = None
        vorjahr_kauf: int | None = None
        vorjahr_gewinn: int | None = None
        vorjahr_dividende: int | None = None

        def berechne_anstieg(aktuell: int, vorjahr: int | None) -> float | None:
            if vorjahr is None or vorjahr == 0:
                return None
            return round(((aktuell - vorjahr) / abs(vorjahr)) * 100.0, 2)

        for jahr in range(start_jahr, end_jahr + 1):
            stichtag = heute if jahr == end_jahr else date(jahr, 12, 31)

            # Kumulierte Kauf-/Verkaufssumme & Mengen je Aktie bis zum Stichtag
            kauf_summe_cent = 0
            mengen_milli: dict[int, int] = defaultdict(int)

            for b in aktien_buchungen:
                if b.datum <= stichtag:
                    kauf_summe_cent += int(b.gesamtsumme_cent)
                    if b.gesamtsumme_cent >= 0:
                        mengen_milli[b.aktien_info_id] += int(b.menge_milli)
                    else:
                        mengen_milli[b.aktien_info_id] -= int(b.menge_milli)

            # Depotwert bestimmen:
            # - Aktuelles Jahr: Live aus Bestand * aktuellem Aktienwert berechnen
            # - Abgeschlossene Jahre: Zum Jahresabschluss (31.12.) aus Betrag_Depot entnehmen
            if jahr == end_jahr:
                depot_wert_cent = 0
                for aktien_id, m_milli in mengen_milli.items():
                    if m_milli > 0:
                        kurs = kurse_cent.get(aktien_id, 0)
                        depot_wert_cent += int(round((m_milli / 1000.0) * kurs))
            else:
                jahresabschluss_datum = date(jahr, 12, 31)
                depot_wert_cent = depot_werte_nach_datum.get(jahresabschluss_datum, 0)

            gewinn_cent = depot_wert_cent - kauf_summe_cent

            # Kumulierte Dividenden bis zum Stichtag
            dividende_cent = sum(
                int(d.betrag_cent) for d in dividenden_buchungen if d.datum <= stichtag
            )

            anstieg_depot = berechne_anstieg(depot_wert_cent, vorjahr_depot)
            anstieg_kauf = berechne_anstieg(kauf_summe_cent, vorjahr_kauf)
            anstieg_gewinn = berechne_anstieg(gewinn_cent, vorjahr_gewinn)
            anstieg_dividende = berechne_anstieg(dividende_cent, vorjahr_dividende)

            zeilen.append({
                "datum_iso": stichtag.isoformat(),
                "datum_de": stichtag.strftime("%d.%m.%Y"),
                "depot_cent": depot_wert_cent,
                "depot_euro": round(depot_wert_cent / 100.0, 2),
                "anstieg_depot": anstieg_depot,
                "kauf_cent": kauf_summe_cent,
                "kauf_euro": round(kauf_summe_cent / 100.0, 2),
                "anstieg_kauf": anstieg_kauf,
                "gewinn_cent": gewinn_cent,
                "gewinn_euro": round(gewinn_cent / 100.0, 2),
                "anstieg_gewinn": anstieg_gewinn,
                "dividende_cent": dividende_cent,
                "dividende_euro": round(dividende_cent / 100.0, 2),
                "anstieg_dividende": anstieg_dividende,
            })

            vorjahr_depot = depot_wert_cent
            vorjahr_kauf = kauf_summe_cent
            vorjahr_gewinn = gewinn_cent
            vorjahr_dividende = dividende_cent

        return render_template(
            "aktiendepot_depotentwicklung.html",
            zeilen=zeilen,
            chart_json=json.dumps(zeilen)
        )

    except Exception as e:
        flash(f"Fehler beim Laden der Depotentwicklung: {e}", "error")
        db.close()
        return redirect(url_for("uebersicht"))
    finally:
        db.close()