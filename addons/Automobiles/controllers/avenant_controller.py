# addons/Automobiles/controllers/avenant_controller.py

from datetime import datetime, date
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
import socket
import json
import logging

from addons.Automobiles.models.avenant_models import (
    ContratAvenant, AvenantPiece, AvenantPieceRef,
    AvenantType, AvenantStatut,
)
from addons.Automobiles.models.contract_models import Contrat
from addons.Automobiles.models.automobile_models import Vehicle
from addons.Automobiles.models.flottes_models import Fleet
from addons.Automobiles.models.paiement_models import Paiement, PaymentStatus, PaymentMode

logger = logging.getLogger("AMS_Project")


class AvenantController:
    """
    Contrôleur des avenants automobile (zone CIMA).

    Règles métier :
    - Numérotation auto : AV-YYYY-NNNN (robuste en concurrence)
    - Snapshot avant/après obligatoire
    - Pièces obligatoires contrôlées avant validation
    - Article 13 CIMA : paiement obligatoire avant signature
    - Application au véhicule/flotte à la validation
    - Rollback complet à l'annulation (véhicule + flotte + paiements)
    - Cycle : BROUILLON → VALIDE → SIGNE → (ANNULE)
    """

    TRANSITIONS = {
        AvenantStatut.BROUILLON: {AvenantStatut.VALIDE, AvenantStatut.ANNULE},
        AvenantStatut.VALIDE:    {AvenantStatut.SIGNE, AvenantStatut.ANNULE},
        AvenantStatut.SIGNE:     {AvenantStatut.ANNULE},
        AvenantStatut.ANNULE:    set(),
    }

    SOUS_TYPES = {
        AvenantType.VEHICULE: {
            'CHANGEMENT_VEHICULE', 'CHANGEMENT_IMMAT', 'CHANGEMENT_PUISSANCE',
            'CHANGEMENT_GENRE', 'CHANGEMENT_CARROSSERIE',
            'CHANGEMENT_VALEUR_NEUF', 'CHANGEMENT_VALEUR_VENALE',
            'RETRAIT_FLOTTE', 
            'AJOUT_FLOTTE',
        },
        AvenantType.ASSURE: {
            'CHANGEMENT_NOM', 'CHANGEMENT_ADRESSE', 'CHANGEMENT_PROFESSION',
            'TRANSFERT_PROPRIETE', 'CHANGEMENT_CONDUCTEUR',
            'AJOUT_JEUNE_CONDUCTEUR',
        },
        AvenantType.GARANTIES: {
            'AJOUT_GARANTIE', 'RETRAIT_GARANTIE',
            'MODIFICATION_CAPITAUX', 'MODIFICATION_FRANCHISE',
        },
        AvenantType.USAGE: {
            'CHANGEMENT_USAGE', 'CHANGEMENT_ZONE',
        },
        AvenantType.PRIME: {
            'AUGMENTATION_PRIME', 'DIMINUTION_PRIME',
            'REGULARISATION', 'RISTOURNE',
        },
        AvenantType.DUREE: {
            'PROROGATION', 'SUSPENSION', 'REPRISE',
        },
        AvenantType.RESILIATION: {
            'NON_PAIEMENT', 'FAUSSE_DECLARATION', 'ECHEANCE',
            'APRES_SINISTRE', 'APRES_VENTE',
        },
        AvenantType.RECTIFICATION: {
            'ERREUR_NOM', 'ERREUR_CHASSIS',
            'ERREUR_DATE_MISE_CIRCULATION', 'ERREUR_AUTRE',
        },
    }

    def __init__(self, db_session, current_user_id):
        self.db = db_session
        self.current_user_id = getattr(current_user_id, 'id', current_user_id)

    # ════════════════════════════════════════════════════════════
    # LECTURE (inchangé sauf get_pieces_ref_for_type)
    # ════════════════════════════════════════════════════════════

    def get_all_avenants(self, limit=200, statut=None, type_avenant=None) -> list:
        try:
            q = self.db.query(ContratAvenant)
            if statut is not None:
                q = q.filter(ContratAvenant.statut == statut)
            if type_avenant is not None:
                q = q.filter(ContratAvenant.type_avenant == type_avenant)
            rows = q.order_by(ContratAvenant.created_at.desc()).limit(limit).all()
            return [self._to_summary(a) for a in rows]
        except Exception as e:
            logger.error(f"Erreur get_all_avenants: {e}")
            return []

    def get_avenants_by_contract(self, contract_id: int) -> list:
        try:
            rows = (
                self.db.query(ContratAvenant)
                .filter(ContratAvenant.contract_id == contract_id)
                .order_by(ContratAvenant.created_at.desc())
                .all()
            )
            return [self._to_summary(a) for a in rows]
        except Exception as e:
            logger.error(f"Erreur get_avenants_by_contract: {e}")
            return []

    def get_avenant(self, avenant_id: int):
        try:
            return self.db.query(ContratAvenant).filter(ContratAvenant.id == avenant_id).first()
        except Exception:
            return None

    def get_avenant_detail(self, avenant_id: int):
        a = self.get_avenant(avenant_id)
        if not a:
            return None
        detail = self._to_summary(a)
        detail.update({
            'sous_type': a.sous_type,
            'date_signature': a.date_signature.strftime('%d/%m/%Y') if a.date_signature else None,
            'date_suspension': a.date_suspension.strftime('%d/%m/%Y') if a.date_suspension else None,
            'date_reprise': a.date_reprise.strftime('%d/%m/%Y') if a.date_reprise else None,
            'date_resiliation': a.date_resiliation.strftime('%d/%m/%Y') if a.date_resiliation else None,
            'donnees_avant': self._safe_json_load(a.donnees_avant),
            'donnees_apres': self._safe_json_load(a.donnees_apres),
            'champs_modifies': self._safe_json_load(a.champs_modifies),
            'pieces': [
                {
                    'id': p.id, 'code_piece': p.code_piece, 'libelle': p.libelle,
                    'fournie': p.fournie, 'fichier_path': p.fichier_path,
                    'date_reception': p.date_reception.strftime('%d/%m/%Y') if p.date_reception else None,
                } for p in a.pieces
            ],
            'paiements': [
                {
                    'id': p.id, 'numero_recu': p.numero_recu,
                    'montant': p.montant,
                    'statut': p.statut.value if hasattr(p.statut, 'value') else str(p.statut),
                } for p in a.paiements
            ],
        })
        return detail

    def get_pieces_ref_for_type(self, type_avenant) -> list:
        # ✅ accepte str ou enum
        if isinstance(type_avenant, str):
            type_avenant = AvenantType(type_avenant)
        try:
            rows = (
                self.db.query(AvenantPieceRef)
                .filter(AvenantPieceRef.type_avenant == type_avenant)
                .order_by(AvenantPieceRef.obligatoire.desc(), AvenantPieceRef.id)
                .all()
            )
            return [
                {'code_piece': r.code_piece, 'libelle': r.libelle, 'obligatoire': r.obligatoire}
                for r in rows
            ]
        except Exception as e:
            logger.error(f"Erreur get_pieces_ref_for_type: {e}")
            return []

    def get_brouillons_for_vehicle(self, vehicle_id: int) -> list:
        # ✅ nouveau
        try:
            rows = (
                self.db.query(ContratAvenant)
                .filter(ContratAvenant.vehicle_id == vehicle_id)
                .filter(ContratAvenant.statut == AvenantStatut.BROUILLON)
                .order_by(ContratAvenant.created_at.desc())
                .all()
            )
            return [self._to_summary(a) for a in rows]
        except Exception as e:
            logger.error(f"Erreur get_brouillons_for_vehicle: {e}")
            return []

    # ════════════════════════════════════════════════════════════
    # ÉCRITURE — CREATE (corrigé)
    # ════════════════════════════════════════════════════════════

    def create_avenant(self, data: dict) -> tuple[bool, str]:
        """
        data attendu :
            contract_id, type_avenant, date_effet, motif,
            prime_avant, prime_apres, donnees_avant, donnees_apres,
            champs_modifies, vehicle_id, fleet_id, sous_type,
            date_suspension, date_reprise, date_resiliation
        """
        try:
            contract = self.db.query(Contrat).filter(Contrat.id == data['contract_id']).first()
            if not contract:
                return False, "Contrat introuvable"

            type_av = data['type_avenant']
            if isinstance(type_av, str):
                type_av = AvenantType(type_av)

            # ✅ 1. Validations
            ok, msg = self._validate_cible(contract, data.get('vehicle_id'), data.get('fleet_id'))
            if not ok:
                return False, msg

            ok, msg = self._validate_sous_type(type_av, data.get('sous_type'))
            if not ok:
                return False, msg

            ok, msg = self._validate_date_effet(contract, data.get('date_effet'))
            if not ok:
                return False, msg

            ok, msg = self._validate_dates_duree(data)
            if not ok:
                return False, msg

            # ✅ 2. Numérotation robuste
            numero = self._generate_numero_with_retry()

            # ✅ 3. Calcul auto de prime_apres si absent
            prime_av = float(data.get('prime_avant', 0) or 0)
            prime_ap = float(data.get('prime_apres', 0) or 0)
            if prime_ap == 0 and data.get('donnees_apres'):
                prime_ap = self._compute_prime_from_data(data['donnees_apres'], contract)

            # ✅ 4. Calcul auto de champs_modifies si absent
            champs = data.get('champs_modifies') or self._compute_champs_modifies(
                data.get('donnees_avant', {}), data.get('donnees_apres', {})
            )

            avenant = ContratAvenant(
                contract_id=data['contract_id'],
                vehicle_id=data.get('vehicle_id'),
                fleet_id=data.get('fleet_id'),
                numero_avenant=numero,
                type_avenant=type_av,
                sous_type=data.get('sous_type'),
                date_effet=data['date_effet'],
                motif=data.get('motif', ''),
                donnees_avant=json.dumps(data.get('donnees_avant', {}), default=str),
                donnees_apres=json.dumps(data.get('donnees_apres', {}), default=str),
                champs_modifies=json.dumps(champs, default=str),
                prime_avant=prime_av,
                prime_apres=prime_ap,
                delta_prime=prime_ap - prime_av,
                date_suspension=data.get('date_suspension'),
                date_reprise=data.get('date_reprise'),
                date_resiliation=data.get('date_resiliation'),
                statut=AvenantStatut.BROUILLON,
                created_by=self.current_user_id,
                local_ip=self._get_local_ip(),
                network_ip=self._get_network_ip(),
            )
            self.db.add(avenant)
            self.db.flush()  # avenant.id disponible

            # ✅ 5. Pièces à partir du référentiel
            self._create_pieces_for_avenant(avenant, type_av)

            # ✅ 6. Audit
            self._audit("CREATE", avenant, old=None, new={
                'numero_avenant': numero,
                'type_avenant': type_av.value,
                'delta_prime': float(avenant.delta_prime or 0),
            })

            self.db.commit()
            self.db.refresh(avenant)
            return True, avenant.numero_avenant

        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"Erreur create_avenant: {e}")
            return False, self._handle_sqlalchemy_error(e)
        except Exception as e:
            self.db.rollback()
            logger.error(f"Erreur create_avenant (inattendue): {e}")
            return False, str(e)

    # ════════════════════════════════════════════════════════════
    # ÉCRITURE — VALIDER (corrigé)
    # ════════════════════════════════════════════════════════════

    def valider_avenant(self, avenant_id: int) -> tuple[bool, str]:
        try:
            avenant = self.get_avenant(avenant_id)
            if not avenant:
                return False, "Avenant introuvable"

            if not self._can_transition(avenant.statut, AvenantStatut.VALIDE):
                return False, f"Transition {avenant.statut} → VALIDE interdite"

            # 1. Pièces obligatoires
            ok, manquantes = self.check_pieces_obligatoires(avenant)
            if not ok:
                return False, f"Pièces obligatoires manquantes : {', '.join(manquantes)}"

            # 2. Article 13 CIMA
            if avenant.delta_prime and avenant.delta_prime > 0:
                if not self._has_paid_paiement(avenant):
                    return False, (
                        "Article 13 CIMA : le paiement de la prime additionnelle "
                        "est obligatoire avant validation."
                    )

            # 3. Application au véhicule / flotte
            ok, msg = self.apply_avenant_to_vehicle(avenant)
            if not ok:
                return False, f"Application impossible : {msg}"

            # 4. Mise à jour du statut
            old_statut = avenant.statut.value if hasattr(avenant.statut, 'value') else str(avenant.statut)
            avenant.statut = AvenantStatut.VALIDE
            avenant.validated_at = datetime.now()
            avenant.validated_by = self.current_user_id

            # ✅ Audit
            self._audit("VALIDATE", avenant, old={'statut': old_statut}, new={'statut': 'VALIDE'})

            self.db.commit()
            return True, "Avenant validé et appliqué"

        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"Erreur valider_avenant: {e}")
            return False, self._handle_sqlalchemy_error(e)
        except Exception as e:
            self.db.rollback()
            logger.error(f"Erreur valider_avenant (inattendue): {e}")
            return False, str(e)

    # ════════════════════════════════════════════════════════════
    # ÉCRITURE — SIGNER (corrigé)
    # ════════════════════════════════════════════════════════════

    def signer_avenant(self, avenant_id: int, date_signature=None) -> tuple[bool, str]:
        try:
            avenant = self.get_avenant(avenant_id)
            if not avenant:
                return False, "Avenant introuvable"

            if not self._can_transition(avenant.statut, AvenantStatut.SIGNE):
                return False, f"Transition {avenant.statut} → SIGNE interdite"

            avenant.statut = AvenantStatut.SIGNE
            avenant.date_signature = date_signature or date.today()

            # ✅ Audit
            self._audit("SIGN", avenant, old={'statut': 'VALIDE'}, new={
                'statut': 'SIGNE',
                'date_signature': str(avenant.date_signature),
            })

            self.db.commit()
            return True, "Avenant signé"

        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"Erreur signer_avenant: {e}")
            return False, self._handle_sqlalchemy_error(e)

    # ════════════════════════════════════════════════════════════
    # ÉCRITURE — ANNULER (corrigé)
    # ════════════════════════════════════════════════════════════

    def annuler_avenant(self, avenant_id: int, motif: str = "") -> tuple[bool, str]:
        try:
            avenant = self.get_avenant(avenant_id)
            if not avenant:
                return False, "Avenant introuvable"

            if not self._can_transition(avenant.statut, AvenantStatut.ANNULE):
                return False, (
                    f"Transition {avenant.statut} → ANNULE interdite. "
                    f"Utilisez un avenant correctif pour annuler un avenant signé."
                )

            old_statut = avenant.statut.value if hasattr(avenant.statut, 'value') else str(avenant.statut)

            # 1. Rollback de l'application si l'avenant était VALIDE ou SIGNE
            if avenant.statut in (AvenantStatut.VALIDE, AvenantStatut.SIGNE):
                self._rollback_avenant_to_vehicle(avenant)

            # 2. Remboursement des paiements liés
            self._cancel_paiements_for_avenant(avenant)

            # 3. Mise à jour du statut
            avenant.statut = AvenantStatut.ANNULE
            if motif:
                avenant.motif = (avenant.motif or '') + f"\n[ANNULATION] {motif}"

            # ✅ Audit
            self._audit("CANCEL", avenant, old={'statut': old_statut}, new={
                'statut': 'ANNULE',
                'motif': motif,
            })

            self.db.commit()
            return True, "Avenant annulé"

        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"Erreur annuler_avenant: {e}")
            return False, self._handle_sqlalchemy_error(e)

    # ════════════════════════════════════════════════════════════
    # APPLICATION AU VÉHICULE / FLOTTE (inchangé, voir _apply_vehicle_data étendu)
    # ════════════════════════════════════════════════════════════

    def apply_avenant_to_vehicle(self, avenant: ContratAvenant) -> tuple[bool, str]:
        try:
            if avenant.sous_type in ('RETRAIT_FLOTTE', 'AJOUT_FLOTTE'):
                return self._apply_fleet_membership_change(avenant)
            
            if avenant.fleet_id:
                fleet = self.db.query(Fleet).filter(Fleet.id == avenant.fleet_id).first()
                if not fleet:
                    return False, "Flotte introuvable"
                self._apply_vehicle_data_to_fleet(fleet, avenant)
                if hasattr(fleet, 'recalculer_totaux_depuis_vehicules'):
                    fleet.recalculer_totaux_depuis_vehicules()
                return True, "Flotte mise à jour"

            if avenant.vehicle_id:
                vehicle = self.db.query(Vehicle).filter(Vehicle.id == avenant.vehicle_id).first()
                if not vehicle:
                    return False, "Véhicule introuvable"
                self._apply_vehicle_data(vehicle, avenant)
                if vehicle.fleet_id:
                    fleet = self.db.query(Fleet).filter(Fleet.id == vehicle.fleet_id).first()
                    if fleet and hasattr(fleet, 'recalculer_totaux_depuis_vehicules'):
                        fleet.recalculer_totaux_depuis_vehicules()
                return True, "Véhicule mis à jour"

            return False, "Aucun véhicule ni flotte ciblé"
        except Exception as e:
            logger.error(f"Erreur apply_avenant_to_vehicle: {e}")
            return False, str(e)

    # def create_paiement_for_avenant(
    #     self,
    #     avenant_id: int,
    #     montant: float,
    #     mode_paiement,
    #     notes: str = "",
    # ) -> tuple[bool, str]:
    #     """Crée un paiement de prime additionnelle lié à l'avenant."""
    #     try:
    #         avenant = self.get_avenant(avenant_id)
    #         if not avenant:
    #             return False, "Avenant introuvable"

    #         if not avenant.delta_prime or avenant.delta_prime <= 0:
    #             return False, "Aucune prime additionnelle à payer"

    #         if isinstance(mode_paiement, str):
    #             mode_paiement = PaymentMode(mode_paiement)

    #         paiement = Paiement(
    #             contrat_id=avenant.contract_id,
    #             avenant_id=avenant.id,
    #             montant=montant,
    #             mode_paiement=mode_paiement,
    #             notes=notes,
    #             caissier_id=self.current_user_id,
    #         )
    #         self.db.add(paiement)
    #         self.db.commit()
    #         return True, paiement.numero_recu
    #     except SQLAlchemyError as e:
    #         self.db.rollback()
    #         return False, self._handle_sqlalchemy_error(e)

    def create_paiement_for_avenant(
        self,
        avenant_id: int,
        montant: float,
        mode_paiement,
        notes: str = "",
        auto_generate_recu: bool = True,
    ) -> tuple[bool, str]:
        """Crée un paiement lié à l'avenant et génère le reçu."""
        try:
            avenant = self.get_avenant(avenant_id)
            if not avenant:
                return False, "Avenant introuvable"

            if not avenant.delta_prime or avenant.delta_prime <= 0:
                return False, "Aucune prime additionnelle à payer"

            if isinstance(mode_paiement, str):
                mode_paiement = PaymentMode(mode_paiement)

            paiement = Paiement(
                contrat_id=avenant.contract_id,
                avenant_id=avenant.id,
                montant=montant,
                mode_paiement=mode_paiement,
                notes=notes,
                caissier_id=self.current_user_id,
            )
            self.db.add(paiement)
            self.db.commit()
            self.db.refresh(paiement)

            # ✅ Générer le reçu
            if auto_generate_recu:
                ok_recu, result_recu = self.generer_recu_paiement(paiement.id)
                if ok_recu:
                    return True, f"{paiement.numero_recu} (reçu: {result_recu})"
                else:
                    logger.warning(
                        f"Paiement {paiement.numero_recu} créé mais reçu non généré : {result_recu}"
                    )

            return True, paiement.numero_recu

        except SQLAlchemyError as e:
            self.db.rollback()
            return False, self._handle_sqlalchemy_error(e)

    def mark_piece_fournie(self, piece_id: int, fichier_path: str = None) -> tuple[bool, str]:
        try:
            piece = self.db.query(AvenantPiece).filter(AvenantPiece.id == piece_id).first()
            if not piece:
                return False, "Pièce introuvable"
            piece.fournie = True
            piece.fichier_path = fichier_path
            piece.date_reception = date.today()
            self.db.commit()
            return True, "Pièce marquée fournie"
        except SQLAlchemyError as e:
            self.db.rollback()
            return False, self._handle_sqlalchemy_error(e)

    def mark_piece_non_fournie(self, piece_id: int) -> tuple[bool, str]:
        try:
            piece = self.db.query(AvenantPiece).filter(AvenantPiece.id == piece_id).first()
            if not piece:
                return False, "Pièce introuvable"
            piece.fournie = False
            piece.fichier_path = None
            piece.date_reception = None
            self.db.commit()
            return True, "Pièce marquée non fournie"
        except SQLAlchemyError as e:
            self.db.rollback()
            return False, self._handle_sqlalchemy_error(e)

    def create_avenant_correctif(self, parent_avenant_id: int, data: dict) -> tuple[bool, str]:
        """Crée un avenant correctif lié à un avenant SIGNE."""
        try:
            parent = self.get_avenant(parent_avenant_id)
            if not parent:
                return False, "Avenant parent introuvable"
            if parent.statut != AvenantStatut.SIGNE:
                return False, "L'avenant parent doit être SIGNE"

            data['contract_id'] = parent.contract_id
            data['vehicle_id'] = data.get('vehicle_id', parent.vehicle_id)
            data['fleet_id'] = data.get('fleet_id', parent.fleet_id)

            ok, msg = self.create_avenant(data)
            if not ok:
                return False, msg

            correctif = (
                self.db.query(ContratAvenant)
                .filter(ContratAvenant.numero_avenant == msg)
                .first()
            )
            if correctif:
                correctif.avenant_parent_id = parent_avenant_id
                self.db.commit()

            return True, msg
        except SQLAlchemyError as e:
            self.db.rollback()
            return False, self._handle_sqlalchemy_error(e)

    def get_pieces_manquantes(self, avenant_id: int) -> list[dict]:
        try:
            avenant = self.get_avenant(avenant_id)
            if not avenant:
                return []
            fournies = {p.code_piece for p in avenant.pieces if p.fournie}
            refs = (
                self.db.query(AvenantPieceRef)
                .filter(AvenantPieceRef.type_avenant == avenant.type_avenant)
                .filter(AvenantPieceRef.obligatoire.is_(True))
                .all()
            )
            return [
                {'code_piece': r.code_piece, 'libelle': r.libelle}
                for r in refs if r.code_piece not in fournies
            ]
        except Exception:
            return []

    def _rollback_avenant_to_vehicle(self, avenant: ContratAvenant) -> None:
        # ✅ Gère maintenant véhicule ET flotte
        try:
            if avenant.sous_type in ('RETRAIT_FLOTTE', 'AJOUT_FLOTTE'):
                self._rollback_fleet_membership(avenant)
                return
            
            if avenant.fleet_id:
                fleet = self.db.query(Fleet).filter(Fleet.id == avenant.fleet_id).first()
                if fleet:
                    for vehicle in fleet.vehicles:
                        self._apply_vehicle_data(vehicle, avenant, use_avant=True)
                    if hasattr(fleet, 'recalculer_totaux_depuis_vehicules'):
                        fleet.recalculer_totaux_depuis_vehicules()
            elif avenant.vehicle_id:
                vehicle = self.db.query(Vehicle).filter(Vehicle.id == avenant.vehicle_id).first()
                if vehicle:
                    self._apply_vehicle_data(vehicle, avenant, use_avant=True)
                    if vehicle.fleet_id:
                        fleet = self.db.query(Fleet).filter(Fleet.id == vehicle.fleet_id).first()
                        if fleet and hasattr(fleet, 'recalculer_totaux_depuis_vehicules'):
                            fleet.recalculer_totaux_depuis_vehicules()
        except Exception as e:
            logger.error(f"Erreur rollback avenant: {e}")

    def _rollback_fleet_membership(self, avenant: ContratAvenant) -> None:
        """Restaure l'appartenance à la flotte selon donnees_avant."""
        try:
            vehicle = None
            if avenant.vehicle_id:
                vehicle = self.db.query(Vehicle).filter(Vehicle.id == avenant.vehicle_id).first()
            if not vehicle:
                return

            data = self._safe_json_load(avenant.donnees_avant) or {}
            old_fleet_id = data.get('fleet_id')

            # Restaurer le fleet_id
            vehicle.fleet_id = old_fleet_id

            # Recalculer l'ancienne flotte (celle qu'on rétablit)
            if old_fleet_id:
                fleet = self.db.query(Fleet).filter(Fleet.id == old_fleet_id).first()
                if fleet:
                    self.db.flush()
                    fleet.recalculer_totaux_depuis_vehicules()

            # Recalculer la flotte actuelle aussi (celle dont on retire)
            if avenant.fleet_id:
                current_fleet = self.db.query(Fleet).filter(Fleet.id == avenant.fleet_id).first()
                if current_fleet:
                    self.db.flush()
                    current_fleet.recalculer_totaux_depuis_vehicules()

        except Exception as e:
            logger.error(f"Erreur rollback fleet membership: {e}")

    def _cancel_paiements_for_avenant(self, avenant: ContratAvenant) -> None:
        # ✅ Nouveau
        try:
            paiements = self.db.query(Paiement).filter(Paiement.avenant_id == avenant.id).all()
            for p in paiements:
                if not p.is_annule:
                    p.statut = PaymentStatus.REFUNDED
                    p.is_annule = True
                    p.motif_annulation = f"Annulation avenant {avenant.numero_avenant}"
        except Exception as e:
            logger.error(f"Erreur cancel paiements: {e}")

    def _apply_fleet_membership_change(self, avenant: ContratAvenant) -> tuple[bool, str]:
        try:
            data_apres = self._safe_json_load(avenant.donnees_apres) or {}
            data_avant = self._safe_json_load(avenant.donnees_avant) or {}

            fleet_id = avenant.fleet_id or data_apres.get('fleet_id')
            fleet = None
            if fleet_id:
                fleet = self.db.query(Fleet).filter(Fleet.id == fleet_id).first()
            if not fleet:
                return False, "Flotte introuvable"

            # ✅ Cas 1 : liste complète de véhicules fournie → synchronisation globale
            if 'fleet_vehicles_after' in data_apres:
                after_ids = set(data_apres['fleet_vehicles_after'])
                before_ids = set(data_avant.get('fleet_vehicles_before', []))

                retires = before_ids - after_ids
                ajoutes = after_ids - before_ids

                # Retirer les véhicules
                for vid in retires:
                    v = self.db.query(Vehicle).filter(Vehicle.id == vid).first()
                    if v and v.fleet_id == fleet.id:
                        v.fleet_id = None
                        if v.fleet_guarantees:
                            self.db.delete(v.fleet_guarantees)

                # Ajouter les véhicules
                for vid in ajoutes:
                    v = self.db.query(Vehicle).filter(Vehicle.id == vid).first()
                    if v:
                        v.fleet_id = fleet.id
                        if not v.fleet_guarantees:
                            from addons.Automobiles.models.automobile_models import VehicleFleetGuarantee
                            fg = VehicleFleetGuarantee(vehicle_id=v.id)
                            if v.guarantees:
                                for attr in ['rc', 'dr', 'vol', 'vb', 'ipt', 'bris', 'ar', 'dta', 'in_garantie']:
                                    setattr(fg, attr, getattr(v.guarantees, attr, 0))
                            self.db.add(fg)

                # Recalculer les totaux
                self.db.flush()
                fleet.recalculer_totaux_depuis_vehicules()

                return True, (
                    f"Flotte synchronisée : "
                    f"{len(retires)} retrait(s), {len(ajoutes)} ajout(s)"
                )

            # ✅ Cas 2 : un seul véhicule ciblé (comportement d'origine)
            return self._apply_single_fleet_membership(avenant)

        except Exception as e:
            logger.error(f"Erreur _apply_single_fleet_membership: {e}")
            return False, str(e)

    # ════════════════════════════════════════════════════════════
    # VÉRIFICATIONS (inchangé)
    # ════════════════════════════════════════════════════════════

    def check_pieces_obligatoires(self, avenant: ContratAvenant) -> tuple[bool, list]:
        try:
            refs = (
                self.db.query(AvenantPieceRef)
                .filter(AvenantPieceRef.type_avenant == avenant.type_avenant)
                .filter(AvenantPieceRef.obligatoire.is_(True))
                .all()
            )
            fournies = {p.code_piece for p in avenant.pieces if p.fournie}
            manquantes = [r.code_piece for r in refs if r.code_piece not in fournies]
            return (len(manquantes) == 0), manquantes
        except Exception as e:
            logger.error(f"Erreur check_pieces_obligatoires: {e}")
            return False, ["ERREUR_INTERNE"]

    def _has_paid_paiement(self, avenant: ContratAvenant) -> bool:
        try:
            paiements = (
                self.db.query(Paiement)
                .filter(Paiement.avenant_id == avenant.id)
                .filter(Paiement.is_annule.is_(False))
                .filter(Paiement.statut == PaymentStatus.COMPLETED)
                .all()
            )
            total = sum(float(p.montant or 0) for p in paiements)
            return total >= float(avenant.delta_prime or 0)
        except Exception:
            return False

    def _can_transition(self, current, target: AvenantStatut) -> bool:
        if isinstance(current, str):
            current = AvenantStatut(current)
        return target in self.TRANSITIONS.get(current, set())

    def _apply_single_fleet_membership(self, avenant: ContratAvenant) -> tuple[bool, str]:
        """
        Gère RETRAIT_FLOTTE et AJOUT_FLOTTE :
          - RETRAIT : détache le véhicule de sa flotte actuelle.
          - AJOUT   : rattache le véhicule à la flotte cible (donnees_apres.fleet_id).
        Recalcule ensuite les totaux de l'ancienne et de la nouvelle flotte.
        """
        try:
            vehicle = None
            if avenant.vehicle_id:
                vehicle = self.db.query(Vehicle).filter(Vehicle.id == avenant.vehicle_id).first()
            if not vehicle:
                return False, "Véhicule introuvable"

            old_fleet_id = vehicle.fleet_id
            old_fleet = None
            if old_fleet_id:
                old_fleet = self.db.query(Fleet).filter(Fleet.id == old_fleet_id).first()

            # ---------- RETRAIT ----------
            if avenant.sous_type == 'RETRAIT_FLOTTE':
                if not old_fleet_id:
                    return False, "Le véhicule n'est pas dans une flotte"

                # Détacher le véhicule
                vehicle.fleet_id = None

                # Optionnel : supprimer les garanties flotte associées
                if vehicle.fleet_guarantees:
                    self.db.delete(vehicle.fleet_guarantees)

                # Recalculer l'ancienne flotte
                if old_fleet:
                    self.db.flush()  # pour que la requête de la flotte voie le changement
                    old_fleet.recalculer_totaux_depuis_vehicules()

                return True, f"Véhicule retiré de la flotte {old_fleet.code_flotte if old_fleet else ''}"

            # ---------- AJOUT ----------
            if avenant.sous_type == 'AJOUT_FLOTTE':
                data = self._safe_json_load(avenant.donnees_apres) or {}
                new_fleet_id = data.get('fleet_id')
                if not new_fleet_id:
                    return False, "Aucune flotte cible renseignée (donnees_apres.fleet_id)"

                new_fleet = self.db.query(Fleet).filter(Fleet.id == new_fleet_id).first()
                if not new_fleet:
                    return False, f"Flotte {new_fleet_id} introuvable"

                vehicle.fleet_id = new_fleet_id

                # Créer VehicleFleetGuarantee si absent
                if not vehicle.fleet_guarantees:
                    from addons.Automobiles.models.automobile_models import VehicleFleetGuarantee
                    fg = VehicleFleetGuarantee(vehicle_id=vehicle.id)
                    # Copier les garanties brutes par défaut
                    if vehicle.guarantees:
                        fg.rc = vehicle.guarantees.rc
                        fg.dr = vehicle.guarantees.dr
                        fg.vol = vehicle.guarantees.vol
                        fg.vb = vehicle.guarantees.vb
                        fg.ipt = vehicle.guarantees.ipt
                        fg.bris = vehicle.guarantees.bris
                        fg.ar = vehicle.guarantees.ar
                        fg.dta = vehicle.guarantees.dta
                        fg.in_garantie = vehicle.guarantees.in_garantie
                    self.db.add(fg)

                # Recalculer les deux flottes
                if old_fleet:
                    self.db.flush()
                    old_fleet.recalculer_totaux_depuis_vehicules()
                self.db.flush()
                new_fleet.recalculer_totaux_depuis_vehicules()

                return True, f"Véhicule ajouté à la flotte {new_fleet.code_flotte}"

            return False, "Sous-type de changement de flotte inconnu"

        except Exception as e:
            logger.error(f"Erreur _apply_fleet_membership_change: {e}")
            return False, str(e)

    # ════════════════════════════════════════════════════════════
    # HELPERS INTERNES
    # ════════════════════════════════════════════════════════════

    def _generate_numero_avenant(self) -> str:
        # ✅ Privatisé
        annee = datetime.now().year
        count = (
            self.db.query(ContratAvenant)
            .filter(ContratAvenant.numero_avenant.like(f"AV-{annee}-%"))
            .count()
        )
        return f"AV-{annee}-{count + 1:04d}"

    def _generate_numero_with_retry(self, max_retries: int = 5) -> str:
        # ✅ Utilise _generate_numero_avenant et vérifie l'unicité
        for attempt in range(max_retries):
            numero = self._generate_numero_avenant()
            exists = (
                self.db.query(ContratAvenant)
                .filter(ContratAvenant.numero_avenant == numero)
                .first()
            )
            if not exists:
                return numero
        raise RuntimeError("Impossible de générer un numéro d'avenant unique")

    def _create_pieces_for_avenant(self, avenant: ContratAvenant, type_av: AvenantType) -> None:
        refs = (
            self.db.query(AvenantPieceRef)
            .filter(AvenantPieceRef.type_avenant == type_av)
            .all()
        )
        for ref in refs:
            self.db.add(AvenantPiece(
                avenant_id=avenant.id,
                code_piece=ref.code_piece,
                libelle=ref.libelle,
                fournie=False,
            ))

    def _apply_vehicle_data(self, vehicle: Vehicle, avenant: ContratAvenant, use_avant: bool = False) -> None:
        # ✅ Étendu : garanties + options + réductions
        source = avenant.donnees_avant if use_avant else avenant.donnees_apres
        data = self._safe_json_load(source) or {}

        datetime_fields = {'date_debut', 'date_fin', 'date_mise_circulation'}

        simple_fields = [
            'immatriculation', 'chassis', 'marque', 'modele', 'annee',
            'puissance_fiscale', 'places', 'cylindree', 'ptac', 'charge_utile',
            'valeur_neuf', 'valeur_venale', 'has_remorque', 'remorque_inflammable',
            'remorque_immat', 'remorque_chassis', 'remorque_valeur',
            'double_commande', 'engin_portuaire', 'rc_eleves',
            'licence_dta', 'licence_dta_numero',
            'licence_transport', 'licence_transport_numero',
            'date_debut', 'date_fin', 'statut',
            'prime_brute', 'reduction', 'prime_nette',
            'accessoires', 'tva', 'fichier_asac', 'carte_rose', 'vignette', 'pttc',
        ]
        for field in simple_fields:
            if field not in data:
                continue
            value = data[field]

            # ✅ Filtrer les dates vides
            if field in datetime_fields:
                if value is None or value == '':
                    continue
                # Convertir ISO string → datetime
                if isinstance(value, str):
                    try:
                        value = datetime.fromisoformat(value)
                    except (ValueError, TypeError):
                        continue

            # ✅ Filtrer le statut enum
            if field == 'statut':
                if value is None or value == '':
                    continue
                if isinstance(value, str) and value.startswith('ContractStatus.'):
                    # ex: "ContractStatus.PROFORMAT" → "proformat"
                    value = value.split('.', 1)[1].lower()

            setattr(vehicle, field, value)

        # Classification ASAC via properties
        for field in ['categorie', 'genre', 'type_vehicule', 'usage', 'energie', 'zone']:
            if field in data:
                setattr(vehicle, field, data[field])

        # ✅ Garanties brutes
        garanties = data.get('garanties')
        if garanties and vehicle.guarantees:
            for key in ['rc', 'dr', 'vol', 'vb', 'ipt', 'bris', 'ar', 'dta', 'in_garantie']:
                if key in garanties:
                    setattr(vehicle.guarantees, key, garanties[key])

        # ✅ Options de garanties
        options = data.get('guarantee_options')
        if options and vehicle.guarantee_options:
            for key in ['rc', 'dr', 'vol', 'vb', 'ipt', 'bris', 'ar', 'dta', 'in_garantie']:
                if key in options:
                    setattr(vehicle.guarantee_options, key, bool(options[key]))

        # ✅ Réductions de garanties
        reductions = data.get('guarantee_reductions')
        if reductions and vehicle.guarantee_reductions:
            for key in ['rc', 'dr', 'vol', 'vb', 'ipt', 'bris', 'ar', 'dta', 'in_garantie']:
                if key in reductions:
                    setattr(vehicle.guarantee_reductions, key, float(reductions[key]))

    def _apply_vehicle_data_to_fleet(self, fleet: Fleet, avenant: ContratAvenant) -> None:
        for vehicle in fleet.vehicles:
            self._apply_vehicle_data(vehicle, avenant)

    def _validate_cible(self, contract, vehicle_id, fleet_id) -> tuple[bool, str]:
        if not vehicle_id and not fleet_id:
            return False, "Aucun véhicule ni flotte ciblé"
        if vehicle_id:
            vehicle = self.db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
            if not vehicle:
                return False, f"Véhicule {vehicle_id} introuvable"
            if contract.vehicle_id and contract.vehicle_id != vehicle_id:
                return False, "Le véhicule ne correspond pas au contrat"
        if fleet_id:
            fleet = self.db.query(Fleet).filter(Fleet.id == fleet_id).first()
            if not fleet:
                return False, f"Flotte {fleet_id} introuvable"
        return True, ""

    def _validate_sous_type(self, type_av: AvenantType, sous_type) -> tuple[bool, str]:
        if not sous_type:
            return True, ""
        allowed = self.SOUS_TYPES.get(type_av, set())
        if sous_type not in allowed:
            return False, f"Sous-type '{sous_type}' invalide pour {type_av.value}"
        return True, ""

    def generer_document_avenant(
        self,
        avenant_id: int,
        output_path: str = None,
        cabinet_info: dict = None,
    ) -> tuple[bool, str]:
        """
        Génère le PDF de l'avenant.

        Returns:
            (succès, chemin_du_fichier_ou_message_erreur)
        """
        try:
            from addons.Automobiles.views.utils.avenant_pdf import generate_avenant_pdf
            import os

            # 1. Récupérer le détail
            detail = self.get_avenant_detail(avenant_id)
            if not detail:
                return False, "Avenant introuvable"

            # 2. Déterminer le chemin de sortie
            if not output_path:
                # Dossier par défaut : ~/.ams_project/avenants/
                base_dir = os.path.join(
                    os.path.expanduser("~"),
                    ".ams_project",
                    "avenants",
                )
                os.makedirs(base_dir, exist_ok=True)
                numero = detail.get('numero_avenant', f'AV-{avenant_id}')
                output_path = os.path.join(base_dir, f"{numero}.pdf")

            # 3. Informations cabinet (à adapter à votre configuration)
            if cabinet_info is None:
                cabinet_info = {
                    'nom': 'AMS ASSURANCES',
                    'adresse': 'Yaoundé, Cameroun',
                    'telephone': '+237 6 XX XX XX XX',
                    'email': 'contact@ams-assurances.cm',
                    'agrement': 'N° AGR-2024-001',
                }

            # 4. Générer
            generate_avenant_pdf(detail, output_path, cabinet_info)
            return True, output_path

        except Exception as e:
            logger.error(f"Erreur generer_document_avenant: {e}")
            import traceback
            traceback.print_exc()
            return False, str(e)

    def generer_recu_paiement(
        self,
        paiement_id: int,
        output_path: str = None,
        cabinet_info: dict = None,
    ) -> tuple[bool, str]:
        """
        Génère le PDF du reçu pour un paiement donné.

        Returns:
            (succès, chemin_du_fichier_ou_message_erreur)
        """
        try:
            from addons.Automobiles.views.utils.recu_pdf import generate_recu_pdf
            import os

            paiement = self.db.query(Paiement).filter(Paiement.id == paiement_id).first()
            if not paiement:
                return False, "Paiement introuvable"

            # Récupérer les infos contextuelles
            contrat = paiement.contrat
            avenant = paiement.avenant
            caissier = paiement.caissier

            detail = {
                'numero_recu': paiement.numero_recu or f"REC-{paiement.id}",
                'montant': float(paiement.montant or 0),
                'mode_paiement': (
                    paiement.mode_paiement.value
                    if hasattr(paiement.mode_paiement, 'value')
                    else str(paiement.mode_paiement)
                ),
                'statut': (
                    paiement.statut.value
                    if hasattr(paiement.statut, 'value')
                    else str(paiement.statut)
                ),
                'date_paiement': (
                    paiement.date_paiement.strftime('%d/%m/%Y %H:%M')
                    if paiement.date_paiement else '—'
                ),
                'contrat_numero_police': (
                    contrat.numero_police if contrat else '—'
                ),
                'avenant_numero': (
                    avenant.numero_avenant if avenant else '—'
                ),
                'owner_name': (
                    contrat.owner.nom
                    if contrat and contrat.owner else '—'
                ),
                'caissier_name': (
                    getattr(caissier, 'nom', '—') if caissier else '—'
                ),
                'reference_externe': paiement.reference_externe or '—',
                'notes': paiement.notes or '',
            }

            if not output_path:
                base_dir = os.path.join(
                    os.path.expanduser("~"), ".ams_project", "recus"
                )
                os.makedirs(base_dir, exist_ok=True)
                output_path = os.path.join(
                    base_dir, f"{detail['numero_recu']}.pdf"
                )

            if cabinet_info is None:
                cabinet_info = {
                    'nom': 'AMS ASSURANCES',
                    'adresse': 'Yaoundé, Cameroun',
                    'telephone': '+237 6 XX XX XX XX',
                    'email': 'contact@ams-assurances.cm',
                }

            generate_recu_pdf(detail, output_path, cabinet_info)

            # Mettre à jour le chemin sur le paiement
            paiement.recu_pdf_path = output_path
            self.db.commit()

            return True, output_path

        except Exception as e:
            logger.error(f"Erreur generer_recu_paiement: {e}")
            import traceback
            traceback.print_exc()
            return False, str(e)

    def _validate_date_effet(self, contract, date_effet) -> tuple[bool, str]:
        if not date_effet:
            return False, "Date d'effet requise"
        # Support datetime ou date
        d_effet = date_effet.date() if isinstance(date_effet, datetime) else date_effet
        if contract.date_debut:
            d_debut = contract.date_debut.date() if isinstance(contract.date_debut, datetime) else contract.date_debut
            if d_effet < d_debut:
                return False, "Date d'effet antérieure au début du contrat"
        if contract.date_fin:
            d_fin = contract.date_fin.date() if isinstance(contract.date_fin, datetime) else contract.date_fin
            if d_effet > d_fin:
                return False, "Date d'effet postérieure à la fin du contrat"
        return True, ""

    def _validate_dates_duree(self, data: dict) -> tuple[bool, str]:
        type_av = data.get('type_avenant')
        if isinstance(type_av, str):
            type_av = AvenantType(type_av)
        if type_av != AvenantType.DUREE:
            return True, ""
        ds = data.get('date_suspension')
        dr = data.get('date_reprise')
        if ds and dr and dr < ds:
            return False, "Date de reprise antérieure à la suspension"
        return True, ""

    def _compute_prime_from_data(self, donnees_apres: dict, contract) -> float:
        # ✅ Nouveau
        garanties = donnees_apres.get('garanties', {})
        if garanties:
            return sum(float(v or 0) for v in garanties.values())
        return float(contract.prime_totale_ttc or 0)

    def _compute_champs_modifies(self, avant: dict, apres: dict) -> list:
        # ✅ Nouveau
        if not avant or not apres:
            return []
        return [k for k in apres if avant.get(k) != apres.get(k)]

    def _audit(self, action: str, avenant: ContratAvenant, old=None, new=None) -> None:
        try:
            from addons.Automobiles.models.automobile_models import AuditVehicleLog
            self.db.add(AuditVehicleLog(
                user_id=self.current_user_id,
                action=action,
                module="AVENANT",
                item_id=avenant.id,
                old_values=json.dumps(old or {}, default=str),
                new_values=json.dumps(new or {}, default=str),
                ip_local=self._get_local_ip(),
                ip_public=self._get_network_ip(),
            ))
        except Exception as e:
            logger.error(f"Erreur audit: {e}")

    def _handle_sqlalchemy_error(self, e: SQLAlchemyError) -> str:
        if isinstance(e, IntegrityError):
            return "Conflit de données (doublon ou contrainte)"
        return "Erreur base de données"

    def _safe_json_load(self, value):
        if not value:
            return None
        try:
            return json.loads(value)
        except Exception:
            return None

    def _get_local_ip(self) -> str:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"

    def _get_network_ip(self) -> str:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return self._get_local_ip()

    def _to_summary(self, a: ContratAvenant) -> dict:
        return {
            'id': a.id,
            'numero_avenant': a.numero_avenant,
            'contract_id': a.contract_id,
            'numero_police': a.contract.numero_police if a.contract else '-',
            'owner_name': a.contract.owner.nom if a.contract and a.contract.owner else '-',
            'vehicle_immat': a.vehicle.immatriculation if a.vehicle else '-',
            'fleet_code': a.fleet.code_flotte if a.fleet else '-',
            'type_avenant': a.type_avenant.value if hasattr(a.type_avenant, 'value') else str(a.type_avenant),
            'sous_type': a.sous_type,
            'date_effet': a.date_effet.strftime('%d/%m/%Y') if a.date_effet else '-',
            'motif': a.motif or '',
            'prime_avant': int(a.prime_avant or 0),
            'prime_apres': int(a.prime_apres or 0),
            'delta_prime': int(a.delta_prime or 0),
            'statut': a.statut.value if hasattr(a.statut, 'value') else str(a.statut),
            'created_at': a.created_at.strftime('%d/%m/%Y %H:%M') if a.created_at else '-',
        }