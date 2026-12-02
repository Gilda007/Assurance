# addons/Automobiles/models/__init__.py

"""
Package des modèles Automobiles
"""
from addons.Parametres.models.models import User

from core.database import Base

# ============================================
# IMPORTS DE TOUS LES MODÈLES
# ============================================

# --- 1. Modèles indépendants (pas de FK croisées) ---
from addons.Automobiles.models.contact_models import Contact, ContactAuditLog
from addons.Automobiles.models.compagnies_models import Compagnie
from addons.Automobiles.models.automobile_tranche import AutomobileTranche
from addons.Automobiles.models.tarif_models import AutomobileTarif

# --- 2. Modèles liés aux contacts ---
from addons.Automobiles.models.driver_models import Driver
from addons.Automobiles.models.assure_models import Assure

# --- 3. Véhicules et référentiels ---
from addons.Automobiles.models.automobile_models import (
    Vehicle,
    AuditVehicleLog,
    VehicleCategory,
    VehicleGenre,
    VehicleType,
    VehicleUsage,
    VehicleEnergy,
    CirculationZone,
    VehicleCategoryRef,
    VehicleGenreRef,
    VehicleTypeRef,
    VehicleUsageRef,
    VehicleEnergyRef,
    VehicleZoneRef,
    VehicleGuarantee,
    VehicleGuaranteeReduction,
    VehicleGuaranteeRate,
    VehicleGuaranteeOption,
    VehicleFleetGuarantee,
    VehicleClassification,
)

# --- 4. Flottes ---
from addons.Automobiles.models.flottes_models import Fleet, AuditFlotteLog

# --- 5. Contrats ---
from addons.Automobiles.models.contract_models import (
    Contrat,
    ContractStatus,
    AuditContratLog,
)

# --- 6. Sinistres / Expertises / Garages ---
from addons.Automobiles.models.sinistre_models import (
    Sinistre,
    Indemnisation,
    StatutSinistre,
    TypeSinistre,
)
from addons.Automobiles.models.expertise_models import (
    Expertise,
    TypeExpertise,
    StatutExpertise,
)
from addons.Automobiles.models.garage_models import (
    Garage,
    Intervention,
    TypeGarage,
    StatutAgrement,
)

# --- 7. Paiements ---
from addons.Automobiles.models.paiement_models import (
    Paiement,
    PaymentMode,
    PaymentStatus,
    AuditPaiementLog,
)

# --- 8. AVENANTS (EN DERNIER : référence Vehicle, Fleet, Contrat, Paiement) ---
from addons.Automobiles.models.avenant_models import (
    ContratAvenant,
    AvenantPiece,
    AvenantPieceRef,
    AvenantType,
    AvenantStatut,
)


# ============================================
# EXPORTS
# ============================================

__all__ = [
    # Base
    'Base',
    'User',

    # Contacts / Compagnies
    'Contact',
    'ContactAuditLog',
    'Compagnie',

    # Référentiels
    'AutomobileTarif',
    'AutomobileTranche',

    # Conducteurs / Assurés
    'Driver',
    'Assure',

    # Véhicules
    'Vehicle',
    'AuditVehicleLog',
    'VehicleCategory',
    'VehicleGenre',
    'VehicleType',
    'VehicleUsage',
    'VehicleEnergy',
    'CirculationZone',
    'VehicleCategoryRef',
    'VehicleGenreRef',
    'VehicleTypeRef',
    'VehicleUsageRef',
    'VehicleEnergyRef',
    'VehicleZoneRef',
    'VehicleGuarantee',
    'VehicleGuaranteeReduction',
    'VehicleGuaranteeRate',
    'VehicleGuaranteeOption',
    'VehicleFleetGuarantee',
    'VehicleClassification',

    # Flottes
    'Fleet',
    'AuditFlotteLog',

    # Contrats
    'Contrat',
    'ContractStatus',
    'AuditContratLog',

    # Sinistres / Expertises / Garages
    'Sinistre',
    'Indemnisation',
    'StatutSinistre',
    'TypeSinistre',
    'Expertise',
    'TypeExpertise',
    'StatutExpertise',
    'Garage',
    'Intervention',
    'TypeGarage',
    'StatutAgrement',

    # Paiements
    'Paiement',
    'PaymentMode',
    'PaymentStatus',
    'AuditPaiementLog',

    # Avenants
    'ContratAvenant',
    'AvenantPiece',
    'AvenantPieceRef',
    'AvenantType',
    'AvenantStatut',
]