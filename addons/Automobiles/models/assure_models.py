# addons/Automobiles/models/assure_models.py
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Date
from sqlalchemy.orm import relationship
from datetime import datetime
from core.database import Base


class Assure(Base):
    """Modèle pour les assurés"""
    __tablename__ = 'assures'

    id = Column(Integer, primary_key=True)

    # --- IDENTITÉ ---
    civilite = Column(String(20))
    nom = Column(String(100), nullable=False)
    prenom = Column(String(100))
    date_naissance = Column(Date)
    nationalite = Column(String(100))

    # --- COORDONNÉES ---
    telephone = Column(String(50))
    email = Column(String(100))
    adresse = Column(Text)
    ville = Column(String(100))

    # --- SPÉCIFIQUE ASSURÉ ---
    code_assure = Column(String(50), unique=True)
    num_contribuable = Column(String(100))       # NIU
    nature = Column(String(50))                  # Particulier / Société
    profession = Column(String(100))
    cat_socio_prof = Column(String(100))
    lien_avec_souscripteur = Column(String(50))  # Conjoint, Enfant, Lui-même, Salarié, Autre…
    notes = Column(Text)
    statut = Column(String(20), default="Actif")

    # --- RELATION SOUSCRIPTEUR ---
    subscriber_id = Column(Integer, ForeignKey('contacts.id'), nullable=False)
    subscriber = relationship("Contact", back_populates="assures")

    # --- RELATION CHAUFFEURS (1-N : un assuré peut avoir plusieurs chauffeurs) ---
    drivers = relationship(
        "Driver",
        back_populates="assure",
        cascade="all, delete-orphan",
        foreign_keys="Driver.assure_id",
    )

    # --- TRAÇABILITÉ ---
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(Integer, ForeignKey('utilisateurs.id'))
    updated_by = Column(Integer, ForeignKey('utilisateurs.id'))

    def __repr__(self):
        return f"<Assure(id={self.id}, nom={self.nom})>"