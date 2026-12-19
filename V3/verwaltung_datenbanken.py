from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine, Integer, String, Date, ForeignKey, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, relationship


# Die Datenbank ist eine einzige Datei: Finanzen.db (liegt im Projektordner)
engine = create_engine("sqlite:///Finanzen.db", echo = False)
SessionLocal = sessionmaker(bind = engine)


# --------------------------------------------------------------------------
# Datenbank-Modell
# --------------------------------------------------------------------------
class Base(DeclarativeBase):
    pass


# --------------------------------------------------------------------------
# Datenbank-Modell Konten_Info
# --------------------------------------------------------------------------
class BuchungKontenInfo(Base):
    """Eine einzelne Buchung in die Infotabelle."""
    __tablename__ = "DB_Konten_Info"

    id: Mapped[int] = mapped_column(Integer, primary_key = True)
    name: Mapped[str] = mapped_column(String(255), nullable = False, unique = True)  #z.B. Tagesgeldkonto Deutsche Bank
    art: Mapped[str] = mapped_column(String(255), nullable = False)  #z.B. Tagesgeldkonto
    icon: Mapped[str] = mapped_column(String(255), nullable = False)  #z.B. 🏦
    notiz: Mapped[str] = mapped_column(String(255), default = "")


# --------------------------------------------------------------------------
# Datenbank-Modell Giro_Tagesgeldkonto
# --------------------------------------------------------------------------
class BuchungGiroTagesgeldkonto(Base):
    """Eine einzelne Buchung (Einnahme oder Ausgabe) auf dem Giro_Tagesgeldkonto."""
    __tablename__ = "DB_Giro_Tagesgeldkonto"

    id: Mapped[int] = mapped_column(Integer, primary_key = True)
    datum: Mapped[date] = mapped_column(Date, nullable = False)
    name: Mapped[str] = mapped_column(String(255), nullable = False)  #Name des Eintrags
    kategorie: Mapped[str] = mapped_column(String(255), nullable = False)  #z.B. Einkaufen
    konten_info_id: Mapped[int] = mapped_column(Integer, ForeignKey("DB_Konten_Info.id"), nullable = False)
    # kontoname: name
    # kontoart: art
    # Betrag in CENT, vorzeichenbehaftet: +Einnahme / -Ausgabe
    betrag_cent: Mapped[int] = mapped_column(Integer, nullable = False)
    notiz: Mapped[str] = mapped_column(String(255), default = "")
    # typ:      Einnahme/Ausgabe

    # --- Praktische Hilfen für die Anzeige ---
    # ORM-Verknüpfung definieren
    konten_info: Mapped["BuchungKontenInfo"] = relationship("BuchungKontenInfo")

    @property
    def kontoname(self) -> str:
        """Name direkt über die Relationship abfragen"""
        return self.konten_info.name if self.konten_info else ""
    
    @property
    def typ(self) -> str:
        return "Einnahme" if self.betrag_cent >= 0 else "Ausgabe"


# --------------------------------------------------------------------------
# Datenbank-Modell Aktien_Info
# --------------------------------------------------------------------------
class BuchungAktieInfo(Base):
    """Eine einzelne Buchung in die Infotabelle."""
    __tablename__ = "DB_Aktien_Info"

    id: Mapped[int] = mapped_column(Integer, primary_key = True)
    wkn: Mapped[str] = mapped_column(String(255), nullable = False, unique = True)
    name: Mapped[str] = mapped_column(String(255), nullable = False, unique = True)  #Aktienname
    art: Mapped[str] = mapped_column(String(255), nullable = False)  #Aktie/ETF/Fond
    wert_aktuell_cent: Mapped[int] = mapped_column(Integer, nullable = False)  #Aktueller Aktienwert
    datum: Mapped[date] = mapped_column(Date, nullable = False)  #Letzte Änderung
    notiz: Mapped[str] = mapped_column(String(255), default = "")


# --------------------------------------------------------------------------
# Datenbank-Modell Aktien
# --------------------------------------------------------------------------
class BuchungAktie(Base):
    """Eine einzelne Buchung (Kauf oder Verkauf) auf dem Aktiendepot."""
    __tablename__ = "DB_Aktien"

    id: Mapped[int] = mapped_column(Integer, primary_key = True)
    datum: Mapped[date] = mapped_column(Date, nullable = False)  #Kauf/Verkaufsdatum
    aktien_info_id: Mapped[int] = mapped_column(Integer, ForeignKey("DB_Aktien_Info.id"), nullable = False)  
    # name:
    # wkn:
    # art:
    konten_info_id: Mapped[int] = mapped_column(Integer, ForeignKey("DB_Konten_Info.id"), nullable = False)
    # kontoname: name
    # kontoart: art
    # Betrag in CENT, vorzeichenbehaftet: +Kauf / -Verkauf
    gesamtsumme_cent: Mapped[int] = mapped_column(Integer, nullable = False)  #Gesamtsumme Kauf/Verkauf
    menge_milli: Mapped[int] = mapped_column(Integer, nullable = False)  #Gekaufte Menge
    notiz: Mapped[str] = mapped_column(String(255), default = "")
    # menge:
    # betrag_pro_aktie_cent:
    # typ:      Kauf/Verkauf

    # --- Praktische Hilfen für die Anzeige ---
    # ORM-Verknüpfung definieren
    aktien_info: Mapped["BuchungAktieInfo"] = relationship("BuchungAktieInfo")

    @property
    def name(self) -> str:
        """Name direkt über die Relationship abfragen"""
        return self.aktien_info.name if self.aktien_info else ""

    @property
    def wkn(self) -> str:
        """Name direkt über die Relationship abfragen"""
        return self.aktien_info.wkn if self.aktien_info else ""

    @property
    def art(self) -> str:
        """Name direkt über die Relationship abfragen"""
        return self.aktien_info.art if self.aktien_info else ""

    @property
    def menge(self) -> Decimal:
        """Menge als Decimal, z. B. 10.50"""
        return Decimal(self.menge_milli / 1000)

    @property
    def betrag_pro_aktie_cent(self) -> Decimal:
        """Betrag als Decimal, z. B. 10.50"""
        if not self.menge or self.menge <= 0:
            return Decimal("-999999999999999")
        return Decimal(self.gesamtsumme_cent) / self.menge
    
    @property
    def typ(self) -> str:
        return "Kauf" if self.gesamtsumme_cent >= 0 else "Verkauf"


# --------------------------------------------------------------------------
# Datenbank-Modell Dividende
# --------------------------------------------------------------------------
class BuchungDividende(Base):
    """Eine einzelne Buchung auf dem Aktiendepot."""
    __tablename__ = "DB_Dividende"

    id: Mapped[int] = mapped_column(Integer, primary_key = True)
    datum: Mapped[date] = mapped_column(Date, nullable = False)
    aktien_info_id: Mapped[int] = mapped_column(Integer, ForeignKey("DB_Aktien_Info.id"), nullable = False)
    # name:
    # wkn:
    # art:
    konten_info_id: Mapped[int] = mapped_column(Integer, ForeignKey("DB_Konten_Info.id"), nullable = False)
    # kontoname: name
    # kontoart: art
    # Betrag in CENT, vorzeichenbehaftet: +Kauf / -Verkauf
    betrag_cent: Mapped[int] = mapped_column(Integer, nullable = False)
    notiz: Mapped[str] = mapped_column(String(255), default = "")
    # betrag_euro:
    # betrag_pro_aktie:
    # dividendenrendite_prozent:        Dividendenrendite in %

    # --- Praktische Hilfen für die Anzeige ---
    # ORM-Verknüpfung definieren
    aktien_info: Mapped["BuchungAktieInfo"] = relationship("BuchungAktieInfo")

    @property
    def name(self) -> str:
        """Name direkt über die Relationship abfragen"""
        return self.aktien_info.name if self.aktien_info else ""

    @property
    def wkn(self) -> str:
        """Name direkt über die Relationship abfragen"""
        return self.aktien_info.wkn if self.aktien_info else ""
    
    @property
    def betrag_euro(self) -> Decimal:
        """Betrag als Euro-Decimal, z. B. 10.50"""
        return Decimal(self.betrag_cent) / 100

    @property
    def betrag_pro_aktie(self) -> Decimal:
        """Dividende pro Aktie (Dividende / Gesamtanzahl der Aktien aus 'Aktien')."""
        db = SessionLocal()
        # db = object_session(self)
        # if not db:
            # return Decimal("0.00")
        try:
            # Alle Buchungen für die passende WKN aus der Tabelle 'Aktien' abfragen
            aktien_buchungen = db.query(BuchungAktie).filter(BuchungAktie.aktien_info_id == self.aktien_info_id,BuchungAktie.datum < self.datum).all()

            # Gesamtmenge berechnen (+ Käufe, - Verkäufe)
            gesamt_menge = Decimal("0.00")
            for b in aktien_buchungen:
                if    b.gesamtsumme_cent >= 0: gesamt_menge += b.menge # Kauf
                else:                          gesamt_menge -= b.menge # Verkauf
                    
            # Schutz vor Division durch Null
            if gesamt_menge <= 0:
                db.close()
                return Decimal("-999999999999999")
            
            # Ergebnis auf 2 Nachkommastellen runden
            return (self.betrag_euro / gesamt_menge).quantize(Decimal("0.01"))
        except:
            db.close()
            return Decimal("-999999999999999")
        finally:
            db.close()

    @property
    def dividendenrendite_prozent(self) -> Decimal:
        """Dividendenrendite in % (Dividende / Gesamtbetrag aus 'DB_Aktien_Info' * 100)."""
        db = SessionLocal()
        # db = object_session(self)
        # if not db:
            # return Decimal("0.00")
        try:
            # Alle passende Buchungen aus der Tabelle 'Aktien' abfragen
            aktien_buchungen = db.query(BuchungAktie).filter(BuchungAktie.aktien_info_id == self.aktien_info_id,BuchungAktie.datum < self.datum).all()
        
            # Gesamtsumme berechnen (+ Käufe, - Verkäufe)
            gesamtsumme_cent = Decimal("0.00")
            for b in aktien_buchungen:
                gesamtsumme_cent += b.gesamtsumme_cent

            # Schutz vor fehlendem Eintrag oder Wert 0
            if self.betrag_cent <= 0 or gesamtsumme_cent <= 0:
                db.close()
                return Decimal("-999999999999999")
            
            # Berechnung: (Dividende Cent / Wert Cent) * 100
            return (Decimal(self.betrag_cent) * Decimal("100") / Decimal(gesamtsumme_cent)).quantize(Decimal("0.01"))
        except:
            db.close()
            return Decimal("-999999999999999")
        finally:
            db.close()

    def dividendenrendite_prozent_pa_berechnung(self) -> tuple[Decimal, bool]:
        """Dividendenrendite in % pro Jahr (Summe aller Dividenden des Jahres / Gesamtsumme Käufe * 100)."""
        db = SessionLocal()
        try:
            if not self.datum or not self.aktien_info_id:
                db.close()
                return Decimal("-999999999999999"), True

            # 1. Alle Dividenden derselben Aktie im selben Jahr summieren
            jahres_dividende_cent = db.query(func.coalesce(func.sum(BuchungDividende.betrag_cent), 0))\
                .filter(BuchungDividende.aktien_info_id == self.aktien_info_id,func.extract("year", BuchungDividende.datum) == self.datum.year,).scalar()

            # 2. Investierte Gesamtsumme aus Aktienbuchungen bis vor dem Buchungsdatum ermitteln
            aktien_buchungen = db.query(BuchungAktie).filter(BuchungAktie.aktien_info_id == self.aktien_info_id,BuchungAktie.datum <= date(self.datum.year, 12, 31)).all()

            gesamtsumme_cent = Decimal("0.00")
            for b in aktien_buchungen:
                gesamtsumme_cent += Decimal(b.gesamtsumme_cent)

            # Schutz vor fehlendem Eintrag, 0 oder negativen Werten
            if jahres_dividende_cent <= 0: #or gesamtsumme_cent <= 0:
                db.close()
                return Decimal("-999999999999999"), True
            if gesamtsumme_cent <= 0:
                db.close()
                return Decimal(self.dividendenrendite_prozent), True

            # Berechnung: (Jahresdividende Cent / Gesamtsumme Cent) * 100
            return (Decimal(jahres_dividende_cent) * Decimal("100") / gesamtsumme_cent).quantize(Decimal("0.01")), False
        except Exception:
            db.close()
            return Decimal("-999999999999999"), True
        finally:
            db.close()
    @property
    def dividendenrendite_prozent_pa(self) -> Decimal:
        rendite_pa, _ = self.dividendenrendite_prozent_pa_berechnung()
        return rendite_pa
    @property
    def dividendenrendite_prozent_pa_none(self) -> bool:
        _, pa_none = self.dividendenrendite_prozent_pa_berechnung()
        return pa_none


# --------------------------------------------------------------------------
# Datenbank-Modell Betrag_Depot
# --------------------------------------------------------------------------
class BuchungBetragDepot(Base):
    """Einzelner Depotwert-Eintrag zu einem bestimmten Datum für ein Konto."""
    __tablename__ = "DB_Betrag_Depot"

    id: Mapped[int] = mapped_column(Integer, primary_key = True)
    datum: Mapped[date] = mapped_column(Date, nullable = False)
    konten_info_id: Mapped[int] = mapped_column(Integer, ForeignKey("DB_Konten_Info.id"), nullable = False)
    # Betrag in CENT
    wert_cent: Mapped[int] = mapped_column(Integer, nullable = False)
    notiz: Mapped[str] = mapped_column(String(255), default = "")

    # ORM-Verknüpfung definieren
    konten_info: Mapped["BuchungKontenInfo"] = relationship("BuchungKontenInfo")

    @property
    def kontoname(self) -> str:
        """Kontoname direkt über die Relationship abfragen."""
        return self.konten_info.name if self.konten_info else ""

    @property
    def wert_euro(self) -> Decimal:
        """Betrag als Euro-Decimal, z. B. 1234.56"""
        return Decimal(self.wert_cent) / 100

    
# --------------------------------------------------------------------------
# Tabellen anlegen, falls sie noch nicht existieren
# --------------------------------------------------------------------------
Base.metadata.create_all(engine)


# --------------------------------------------------------------------------
# Hilfsfunktionen
# --------------------------------------------------------------------------
def raw_str_zu_hekto_int(text: str) -> int:
    """Wandelt eine Eingabe wie '10,50', '-3.99' oder '12' in Cent (int) um."""
    text = text.strip().replace(",", ".")
    betrag = Decimal(text)  # kann InvalidOperation werfen -> vom Aufrufer gefangen
    # auf 2 Nachkommastellen runden und in Cent umrechnen
    return int((betrag * 100).quantize(Decimal("1")))

def raw_str_zu_milli_int(text: str) -> int:
    """Wandelt eine Eingabe wie '10,50', '-3.99' oder '12' in Cent (int) um."""
    text = text.strip().replace(",", ".")
    betrag = Decimal(text)  # kann InvalidOperation werfen -> vom Aufrufer gefangen
    # auf 2 Nachkommastellen runden und in Cent umrechnen
    return int((betrag * 1000).quantize(Decimal("1")))