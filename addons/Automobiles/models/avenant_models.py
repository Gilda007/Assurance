# addons/Automobiles/models/avenant_models.py
import enum
from sqlalchemy import (
    Column, Integer, String, DateTime, Date, Numeric, Text,
    ForeignKey, Boolean, Enum as SQLEnum
)
from sqlalchemy.orm import relationship
from datetime import datetime
from core.database import Base


# ============================================================
# ENUMS
# ============================================================

class AvenantType(enum.Enum):
    """Les 8 types d'avenants identifiés (zone CIMA)."""
    VEHICULE = "VEHICULE"
    ASSURE = "ASSURE"
    GARANTIES = "GARANTIES"
    USAGE = "USAGE"
    PRIME = "PRIME"
    DUREE = "DUREE"
    RESILIATION = "RESILIATION"
    RECTIFICATION = "RECTIFICATION"


class AvenantStatut(enum.Enum):
    BROUILLON = "BROUILLON"
    VALIDE = "VALIDE"
    SIGNE = "SIGNE"
    ANNULE = "ANNULE"


# ============================================================
# TABLE PRINCIPALE
# ============================================================

class ContratAvenant(Base):
    """
    Avenant à un contrat automobile.
    Modifie le contrat en cours SANS en créer un nouveau.
    Conserve l'historique avant/après pour traçabilité (CIMA).
    """
    __tablename__ = 'automobile_contrat_avenants'

    id = Column(Integer, primary_key=True, autoincrement=True)

    # ---------- CIBLAGE ----------
    # Contrat obligatoire : tout avenant modifie un contrat existant
    contract_id = Column(
        Integer,
        ForeignKey('contrats.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    # Véhicule concerné (nullable : un avenant peut porter sur une flotte entière)
    vehicle_id = Column(
        Integer,
        ForeignKey('vehicles.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    # Flotte concernée (nullable : un avenant peut porter sur un véhicule seul)
    fleet_id = Column(
        Integer,
        ForeignKey('fleets.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )

    # ---------- IDENTITÉ DE L'AVENANT ----------
    numero_avenant = Column(String(30), nullable=False, unique=True, index=True)
    type_avenant = Column(SQLEnum(AvenantType), nullable=False, index=True)
    sous_type = Column(String(50))          # ex: "CHANGEMENT_IMMAT", "AJOUT_VOL"
    date_effet = Column(Date, nullable=False)
    date_signature = Column(Date)
    motif = Column(Text)

    # ---------- SNAPSHOT AVANT / APRÈS ----------
    donnees_avant = Column(Text)            # JSON stringifié
    donnees_apres = Column(Text)            # JSON stringifié
    champs_modifies = Column(Text)          # JSON liste ["immatriculation", "chassis"]

    # ---------- IMPACT FINANCIER ----------
    prime_avant = Column(Numeric(12, 2), default=0.0)
    prime_apres = Column(Numeric(12, 2), default=0.0)
    delta_prime = Column(Numeric(12, 2), default=0.0)

    # ---------- DATES SPÉCIFIQUES (durée / résiliation) ----------
    date_suspension = Column(Date)
    date_reprise = Column(Date)
    date_resiliation = Column(Date)

    # ---------- CYCLE DE VIE ----------
    statut = Column(SQLEnum(AvenantStatut), default=AvenantStatut.BROUILLON, index=True)

    # ---------- AVENANT CORRECTIF ----------
    avenant_parent_id = Column(
        Integer,
        ForeignKey('automobile_contrat_avenants.id', ondelete='SET NULL'),
        nullable=True,
    )

    # ---------- AUDIT ----------
    created_at = Column(DateTime, default=datetime.now)
    created_by = Column(Integer, ForeignKey('utilisateurs.id'))
    validated_at = Column(DateTime)
    validated_by = Column(Integer, ForeignKey('utilisateurs.id'))
    local_ip = Column(String(45))
    network_ip = Column(String(45))

    # ---------- RELATIONS ----------
    contract = relationship("Contrat", backref="avenants")
    vehicle = relationship(
        "Vehicle",
        back_populates="avenants",
        foreign_keys=[vehicle_id],
    )
    fleet = relationship(
        "Fleet",
        back_populates="avenants",
        foreign_keys=[fleet_id],
    )
    parent = relationship(
        "ContratAvenant",
        remote_side=[id],
        foreign_keys=[avenant_parent_id],
    )
    pieces = relationship(
        "AvenantPiece",
        back_populates="avenant",
        cascade="all, delete-orphan",
    )
    paiements = relationship(
        "Paiement",
        back_populates="avenant",
        cascade="all, delete-orphan",
    )

    def __repr__(self):
        return (
            f"<ContratAvenant(numero={self.numero_avenant}, "
            f"type={self.type_avenant}, statut={self.statut})>"
        )


# ============================================================
# PIÈCES JUSTIFICATIVES
# ============================================================

class AvenantPiece(Base):
    """Pièces justificatives exigées / fournies pour un avenant."""
    __tablename__ = 'automobile_avenant_pieces'

    id = Column(Integer, primary_key=True, autoincrement=True)
    avenant_id = Column(
        Integer,
        ForeignKey('automobile_contrat_avenants.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    code_piece = Column(String(50), nullable=False)
    libelle = Column(String(255))
    fichier_path = Column(String(500))
    fournie = Column(Boolean, default=False)
    date_reception = Column(Date)

    avenant = relationship("ContratAvenant", back_populates="pieces")

    def __repr__(self):
        return f"<AvenantPiece(code={self.code_piece}, fournie={self.fournie})>"


class AvenantPieceRef(Base):
    """Référentiel des pièces exigées par type d'avenant."""
    __tablename__ = 'automobile_avenant_pieces_ref'

    id = Column(Integer, primary_key=True, autoincrement=True)
    type_avenant = Column(SQLEnum(AvenantType), nullable=False, index=True)
    code_piece = Column(String(50), nullable=False)
    libelle = Column(String(255))
    obligatoire = Column(Boolean, default=True)

    def __repr__(self):
        return f"<AvenantPieceRef(type={self.type_avenant}, code={self.code_piece})>"