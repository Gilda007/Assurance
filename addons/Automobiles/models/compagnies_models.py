from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from core.database import Base

class Compagnie(Base):
    __tablename__ = 'automobile_compagnies'

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(20), unique=True, nullable=False)
    nom = Column(String(100), nullable=False)
    email = Column(String(100))
    telephone = Column(String(50))
    adresse = Column(String(255))
    num_debut = Column(String(20))
    num_fin = Column(String(20))
    is_active = Column(Boolean, default=True, nullable=False)

    red_rc   = Column(Float, default=0.0, nullable=False)
    red_dr   = Column(Float, default=0.0, nullable=False)
    red_vol  = Column(Float, default=0.0, nullable=False)
    red_vb   = Column(Float, default=0.0, nullable=False)
    red_in   = Column(Float, default=0.0, nullable=False)
    red_bris = Column(Float, default=0.0, nullable=False)
    red_ar   = Column(Float, default=0.0, nullable=False)
    red_dta  = Column(Float, default=0.0, nullable=False)
    red_ipt  = Column(Float, default=0.0, nullable=False)

    # --- BLOC DE TRAÇABILITÉ ---
    # --- TRAÇABILITÉ EN ENTIER (ID) ---
    created_at = Column(DateTime, default=datetime.now)
    create_by = Column(Integer, ForeignKey('utilisateurs.id')) # Relation vers l'ID utilisateur
    modify_at = Column(DateTime, onupdate=datetime.now)
    modify_by = Column(Integer, ForeignKey('utilisateurs.id'))
    local_ip = Column(String(45))       # Supporte IPv4 et IPv6
    network_ip = Column(String(45))     # IP Publique/Réseau

    # Relation vers les tarifs
    vehicles = relationship("Vehicle", back_populates="compagny")
    tarifs = relationship("AutomobileTarif", back_populates="compagnie", cascade="all, delete-orphan")