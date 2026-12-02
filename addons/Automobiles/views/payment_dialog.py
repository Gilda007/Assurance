# addons/Automobiles/views/payment_dialog.py
"""
Dialogue d'enregistrement d'un paiement pour un contrat véhicule.

Le numéro de police est attribué automatiquement (premier numéro libre de la
plage de la compagnie) et affiché en lecture seule.
"""

import socket

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit,
    QComboBox, QPushButton, QFrame, QMessageBox, QDoubleSpinBox,
    QTextEdit, QGroupBox, QGraphicsDropShadowEffect, QApplication
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor

from addons.Automobiles.controllers.paiement_controller import PaymentController


class PaymentDialog(QDialog):
    """
    Dialogue d'enregistrement d'un paiement.

    Paramètres
    ----------
    controller : PaymentController
        Contrôleur de paiement (session ouverte, fermée par l'appelant).
    vehicle : objet véhicule
    payment_info : dict
        Retour de PaymentController.get_total_paiement_for_vehicle().
    current_user : utilisateur courant
    vehicle_controller : contrôleur principal (avec .vehicles)
        Utilisé pour get_available_numbers / generate_police_number.
    compagnie_id : int | None
        Id de la compagnie pour calculer le n° de police.

    Signaux
    -------
    payment_saved(dict)
    """

    payment_saved = Signal(dict)

    MODES_PAIEMENT = [
        ("Espèces",         "CASH"),
        ("Carte bancaire",  "CARD"),
        ("Virement",        "TRANSFER"),
        ("Chèque",          "CHECK"),
        ("Orange Money",    "ORANGE_MONEY"),
        ("MTN Money",       "MTN_MONEY"),
        ("Wave",            "WAVE"),
        ("Dépôt bancaire",  "BANK_DEPOSIT"),
    ]

    def __init__(self, controller: PaymentController, vehicle,
                 payment_info: dict, current_user=None, parent=None,
                 vehicle_controller=None, compagnie_id=None):
        super().__init__(parent)
        self.controller = controller
        self.vehicle = vehicle
        self.payment_info = payment_info or {}
        self.current_user = current_user
        self.vehicle_controller = vehicle_controller
        self.compagnie_id = compagnie_id

        self._police_number = ""
        self._police_available = False
        self._police_message = ""

        immat = getattr(vehicle, 'immatriculation', '') or 'Véhicule'
        self.setWindowTitle(f"Paiement — {immat}")
        self.setModal(True)
        self.setMinimumWidth(620)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)

        # 1. Calculer le n° de police AVANT de construire l'UI (utilisé dedans)
        self._load_police_number()

        # 2. Construire l'UI
        self._build_ui()

        # 3. Pré-remplir
        self._prefill()

    # ==================================================================
    # Numéro de police (logique PoliceNumberSelector simplifiée)
    # ==================================================================
    def _load_police_number(self):
        """Détermine le prochain numéro de police disponible pour la compagnie."""
        info = self.payment_info

        # Si le contrat possède déjà un numéro → on le garde
        existing = (info.get('numero_police') or '').strip()
        if existing:
            self._police_number = existing
            self._police_available = True
            self._police_message = "Numéro déjà attribué au contrat."
            return

        if not self.compagnie_id or not self.vehicle_controller:
            self._police_available = False
            self._police_message = "Impossible de déterminer la compagnie."
            return

        try:
            available, total, used = self.vehicle_controller.vehicles.get_available_numbers(
                self.compagnie_id
            )
        except Exception as e:
            self._police_available = False
            self._police_message = f"Erreur de chargement des plages : {e}"
            return

        if not available:
            self._police_available = False
            self._police_message = (
                f"Aucun numéro de police disponible "
                f"({used}/{total} utilisés). Contactez l'administrateur."
            )
            return

        next_num = available[0]
        try:
            self._police_number = self.vehicle_controller.vehicles.generate_police_number(
                self.compagnie_id, next_num
            )
            self._police_available = True
            self._police_message = (
                f"Prochain numéro de la plage "
                f"({total - used} restants sur {total})."
            )
        except Exception as e:
            self._police_available = False
            self._police_message = f"Erreur de génération du numéro : {e}"

    # ==================================================================
    # Construction UI
    # ==================================================================
    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(0)

        self.card = QFrame()
        self.card.setObjectName("MainCard")
        self.card.setStyleSheet("""
            QFrame#MainCard {
                background: #ffffff;
                border-radius: 20px;
            }
        """)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(40)
        shadow.setOffset(0, 12)
        shadow.setColor(QColor(0, 0, 0, 60))
        self.card.setGraphicsEffect(shadow)
        outer.addWidget(self.card)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        # Header
        self._build_header(card_layout)

        # Body
        body = QFrame()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(28, 22, 28, 24)
        body_layout.setSpacing(16)

        self._build_contract_group(body_layout)
        self._build_payment_group(body_layout)
        self._build_buttons(body_layout)

        card_layout.addWidget(body)

    def _build_header(self, parent_layout):
        header = QFrame()
        header.setFixedHeight(84)
        header.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #3b82f6, stop:1 #6366f1);
                border-top-left-radius: 20px;
                border-top-right-radius: 20px;
            }
        """)

        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(24, 0, 20, 0)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        immat = getattr(self.vehicle, 'immatriculation', 'N/A')
        title = QLabel(f"Paiement — {immat}")
        title.setStyleSheet(
            "color: white; font-size: 18px; font-weight: 800; letter-spacing: 0.4px;"
        )

        marque = getattr(self.vehicle, 'marque', '') or ''
        modele = getattr(self.vehicle, 'modele', '') or ''
        subtitle_txt = f"{marque} {modele}".strip() or "Véhicule"
        subtitle = QLabel(subtitle_txt)
        subtitle.setStyleSheet("color: rgba(255,255,255,0.85); font-size: 12px;")

        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(32, 32)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.18);
                border: none;
                border-radius: 16px;
                color: white;
                font-size: 14px;
                font-weight: 700;
            }
            QPushButton:hover { background: rgba(255,255,255,0.30); }
        """)
        close_btn.clicked.connect(self.reject)

        h_layout.addLayout(title_box)
        h_layout.addStretch()
        h_layout.addWidget(close_btn)

        parent_layout.addWidget(header)

    # ------------------ Groupe "Contrat & solde" ---------------------
    def _build_contract_group(self, parent_layout):
        group = QGroupBox("Contrat & solde")
        group.setStyleSheet(self._group_style())

        grid = QGridLayout(group)
        grid.setContentsMargins(16, 14, 16, 16)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)

        label_style = "color:#475569; font-size:12px; font-weight:600;"
        value_style = "color:#0f172a; font-size:14px; font-weight:700;"

        # ✅ N° de police — lecture seule
        lbl_police = QLabel("N° de police :")
        lbl_police.setStyleSheet(label_style)
        grid.addWidget(lbl_police, 0, 0)

        police_box = QFrame()
        police_box.setStyleSheet("""
            QFrame {
                background: #eef2ff;
                border: 1px solid #c7d2fe;
                border-radius: 10px;
                padding: 8px 12px;
            }
        """)
        police_layout = QHBoxLayout(police_box)
        police_layout.setContentsMargins(12, 8, 12, 8)
        police_layout.setSpacing(8)

        self.lbl_police_number = QLabel(self._police_number or "—")
        self.lbl_police_number.setStyleSheet("""
            color: #3730a3;
            font-family: monospace;
            font-size: 15px;
            font-weight: 800;
            letter-spacing: 0.6px;
        """)
        self.lbl_police_number.setTextInteractionFlags(Qt.TextSelectableByMouse)

        lock_badge = QLabel("🔒")
        lock_badge.setStyleSheet("font-size: 14px; color: #6d28d9; padding: 0 4px;")
        lock_badge.setToolTip(
            "Numéro de police attribué automatiquement (non modifiable)."
        )

        police_layout.addWidget(self.lbl_police_number, 1)
        police_layout.addWidget(lock_badge)
        grid.addWidget(police_box, 0, 1)

        # Message d'aide / avertissement
        self.lbl_police_hint = QLabel(self._police_message or "")
        self.lbl_police_hint.setWordWrap(True)
        if self._police_available:
            self.lbl_police_hint.setStyleSheet(
                "color:#4338ca; font-size:11px; padding-top:2px;"
            )
        else:
            self.lbl_police_hint.setStyleSheet(
                "color:#b91c1c; font-size:11px; font-weight:600; padding-top:2px;"
            )
        grid.addWidget(self.lbl_police_hint, 1, 0, 1, 2)

        # Statut
        lbl_statut = QLabel("Statut :")
        lbl_statut.setStyleSheet(label_style)
        grid.addWidget(lbl_statut, 2, 0)

        self.lbl_statut = QLabel("—")
        self.lbl_statut.setStyleSheet(value_style)
        grid.addWidget(self.lbl_statut, 2, 1)

        # Prime totale
        lbl_prime = QLabel("Prime totale TTC :")
        lbl_prime.setStyleSheet(label_style)
        grid.addWidget(lbl_prime, 3, 0)

        self.lbl_prime = QLabel("0 FCFA")
        self.lbl_prime.setStyleSheet("color:#0f172a; font-size:15px; font-weight:700;")
        grid.addWidget(self.lbl_prime, 3, 1)

        # Déjà payé
        lbl_paye = QLabel("Déjà payé :")
        lbl_paye.setStyleSheet(label_style)
        grid.addWidget(lbl_paye, 4, 0)

        self.lbl_paye = QLabel("0 FCFA")
        self.lbl_paye.setStyleSheet("color:#059669; font-size:14px; font-weight:700;")
        grid.addWidget(self.lbl_paye, 4, 1)

        # Bandeau montant à payer
        banner = QFrame()
        banner.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #fef3c7, stop:1 #fed7aa);
                border-radius: 10px;
                border: 1px solid #fcd34d;
            }
        """)
        banner_layout = QHBoxLayout(banner)
        banner_layout.setContentsMargins(14, 10, 14, 10)

        lbl_due = QLabel("Montant à payer")
        lbl_due.setStyleSheet(
            "color:#92400e; font-size:12px; font-weight:700; "
            "letter-spacing:0.4px; text-transform:uppercase;"
        )

        self.lbl_montant_a_payer = QLabel("0 FCFA")
        self.lbl_montant_a_payer.setStyleSheet(
            "color:#b45309; font-size:20px; font-weight:800;"
        )
        self.lbl_montant_a_payer.setAlignment(Qt.AlignRight)

        banner_layout.addWidget(lbl_due)
        banner_layout.addStretch()
        banner_layout.addWidget(self.lbl_montant_a_payer)

        grid.addWidget(banner, 5, 0, 1, 2)

        parent_layout.addWidget(group)

    # ------------------ Groupe "Nouveau paiement" --------------------
    def _build_payment_group(self, parent_layout):
        group = QGroupBox("Nouveau paiement")
        group.setStyleSheet(self._group_style())

        grid = QGridLayout(group)
        grid.setContentsMargins(16, 14, 16, 16)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(12)

        label_style = "color:#475569; font-size:12px; font-weight:600;"

        lbl_montant = QLabel("Montant *")
        lbl_montant.setStyleSheet(label_style)
        grid.addWidget(lbl_montant, 0, 0)

        self.montant_input = QDoubleSpinBox()
        self.montant_input.setRange(0, 999_999_999)
        self.montant_input.setDecimals(0)
        self.montant_input.setSuffix(" FCFA")
        self.montant_input.setGroupSeparatorShown(True)
        self.montant_input.setStyleSheet(self._input_style(bold=True))
        self.montant_input.valueChanged.connect(self._on_montant_changed)
        grid.addWidget(self.montant_input, 0, 1)

        lbl_mode = QLabel("Mode de paiement *")
        lbl_mode.setStyleSheet(label_style)
        grid.addWidget(lbl_mode, 1, 0)

        self.mode_combo = QComboBox()
        for label, code in self.MODES_PAIEMENT:
            self.mode_combo.addItem(label, code)
        self.mode_combo.setStyleSheet(self._input_style())
        grid.addWidget(self.mode_combo, 1, 1)

        lbl_ref = QLabel("Référence")
        lbl_ref.setStyleSheet(label_style)
        grid.addWidget(lbl_ref, 2, 0)

        self.reference_input = QLineEdit()
        self.reference_input.setPlaceholderText(
            "N° de transaction, chèque, virement (optionnel)"
        )
        self.reference_input.setStyleSheet(self._input_style())
        grid.addWidget(self.reference_input, 2, 1)

        lbl_notes = QLabel("Notes")
        lbl_notes.setStyleSheet(label_style)
        grid.addWidget(lbl_notes, 3, 0, Qt.AlignTop)

        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("Commentaires éventuels...")
        self.notes_input.setFixedHeight(72)
        self.notes_input.setStyleSheet(self._input_style())
        grid.addWidget(self.notes_input, 3, 1)

        self.lbl_summary = QLabel("")
        self.lbl_summary.setStyleSheet(
            "color:#64748b; font-size:12px; padding-top:4px;"
        )
        grid.addWidget(self.lbl_summary, 4, 0, 1, 2)

        parent_layout.addWidget(group)

    # ------------------ Boutons --------------------------------------
    def _build_buttons(self, parent_layout):
        row = QHBoxLayout()
        row.setSpacing(10)

        self.btn_cancel = QPushButton("Annuler")
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.setFixedHeight(42)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background: #f1f5f9;
                color: #475569;
                border: 1px solid #e2e8f0;
                border-radius: 10px;
                padding: 0 22px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover { background: #e2e8f0; }
        """)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_save = QPushButton(" Enregistrer le paiement")
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.setFixedHeight(42)
        self.btn_save.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #10b981, stop:1 #059669);
                color: white;
                border: none;
                border-radius: 10px;
                padding: 0 26px;
                font-weight: 700;
                font-size: 13px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #059669, stop:1 #047857);
            }
            QPushButton:disabled {
                background: #cbd5e1;
                color: #94a3b8;
            }
        """)
        self.btn_save.clicked.connect(self._save_payment)

        row.addStretch()
        row.addWidget(self.btn_cancel)
        row.addWidget(self.btn_save)
        parent_layout.addLayout(row)

    # ==================================================================
    # Styles réutilisables
    # ==================================================================
    @staticmethod
    def _group_style() -> str:
        return """
            QGroupBox {
                font-weight: 700;
                font-size: 13px;
                color: #0f172a;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
                margin-top: 12px;
                padding: 16px 14px 12px 14px;
                background: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 8px;
                color: #3b82f6;
            }
        """

    @staticmethod
    def _input_style(bold: bool = False) -> str:
        weight = "700" if bold else "500"
        return f"""
            QLineEdit, QComboBox, QDoubleSpinBox, QTextEdit {{
                border: 2px solid #e2e8f0;
                border-radius: 10px;
                padding: 8px 12px;
                font-size: 13px;
                font-weight: {weight};
                background: #ffffff;
                color: #0f172a;
            }}
            QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {{
                border-color: #3b82f6;
                background: #f0f9ff;
            }}
            QComboBox::drop-down {{
                border: none;
                width: 24px;
            }}
        """

    # ==================================================================
    # Pré-remplissage
    # ==================================================================
    def _prefill(self):
        info = self.payment_info

        statut = info.get('statut_paiement', 'NON_PAYE')
        self.lbl_statut.setText(self._statut_label(statut))
        self._color_statut(statut)

        self.lbl_prime.setText(self._fmt(info.get('prime_totale_ttc', 0)))
        self.lbl_paye.setText(self._fmt(info.get('montant_paye', 0)))
        self.lbl_montant_a_payer.setText(
            self._fmt(info.get('montant_a_payer', info.get('prime_totale_ttc', 0)))
        )

        montant_max = float(info.get('prime_totale_ttc', 0) or 0)
        self.montant_input.setMaximum(montant_max)
        self.montant_input.setValue(montant_max)

        if not self._police_available:
            self.btn_save.setEnabled(False)
            self.btn_save.setToolTip(self._police_message or "N° de police indisponible")
        elif not info.get('has_contract'):
            self.btn_save.setEnabled(False)
            self.montant_input.setEnabled(False)
            self.mode_combo.setEnabled(False)
            QMessageBox.warning(
                self, "Aucun contrat",
                "Aucun contrat associé à ce véhicule.\n"
                "Créez d'abord un contrat avant d'enregistrer un paiement."
            )

        self._on_montant_changed(self.montant_input.value())

    def _statut_label(self, statut: str) -> str:
        return {
            'PAYE': '✔ Payé',
            'PARTIEL': '⏳ Partiellement payé',
            'NON_PAYE': '❌ Non payé',
            'SANS_CONTRAT': '— Sans contrat',
        }.get(statut, statut)

    def _color_statut(self, statut: str):
        colors = {
            'PAYE': '#059669',
            'PARTIEL': '#d97706',
            'NON_PAYE': '#dc2626',
            'SANS_CONTRAT': '#64748b',
        }
        self.lbl_statut.setStyleSheet(
            f"color:{colors.get(statut, '#0f172a')}; "
            f"font-size:14px; font-weight:700;"
        )

    # ==================================================================
    # Interactivité
    # ==================================================================
    def _on_montant_changed(self, value: float):
        prime = float(self.payment_info.get('prime_totale_ttc', 0) or 0)
        deja_paye = float(self.payment_info.get('montant_paye', 0) or 0)
        nouveau_total = deja_paye + float(value or 0)
        reste = max(0.0, prime - nouveau_total)

        if value <= 0:
            self.lbl_summary.setText("")
            self.btn_save.setEnabled(False)
            return

        # Ne réactive que si la police est disponible
        if self._police_available:
            self.btn_save.setEnabled(True)

        parts = [
            f"Après ce paiement : "
            f"<b>{self._fmt(nouveau_total)}</b> / {self._fmt(prime)}"
        ]
        if reste > 0:
            parts.append(f"Reste : <b style='color:#dc2626;'>{self._fmt(reste)}</b>")
        else:
            parts.append("<b style='color:#059669;'>✔ Soldé</b>")

        self.lbl_summary.setText(" &nbsp;·&nbsp; ".join(parts))

    # ==================================================================
    # Sauvegarde
    # ==================================================================
    def _save_payment(self):
        montant = float(self.montant_input.value())
        if montant <= 0:
            QMessageBox.warning(self, "Montant invalide",
                                "Le montant doit être supérieur à 0.")
            return

        if not self._police_number or not self._police_available:
            QMessageBox.warning(
                self, "N° de police indisponible",
                self._police_message or
                "Impossible d'attribuer un numéro de police pour ce paiement."
            )
            return

        contrat = self.payment_info.get('contrat')
        if not contrat:
            QMessageBox.critical(self, "Erreur", "Contrat introuvable.")
            return

        reply = QMessageBox.question(
            self, "Confirmation",
            f"Enregistrer un paiement de {self._fmt(montant)} ?\n\n"
            f"Police : {self._police_number}\n"
            f"Mode : {self.mode_combo.currentText()}",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        user_id = getattr(self.current_user, 'id', 1) if self.current_user else 1
        ip_local = self._get_local_ip()

        # Persistance du n° de police
        try:
            if self._police_number != (contrat.numero_police or ''):
                contrat.numero_police = self._police_number
                self.controller.db.flush()
        except Exception as e:
            QMessageBox.critical(
                self, "Erreur",
                f"Impossible d'enregistrer le numéro de police : {e}"
            )
            return

        data = {
            'contrat_id': contrat.id,
            'montant': montant,
            'mode_paiement': self.mode_combo.currentData(),
            'reference_externe': self.reference_input.text().strip() or None,
            'notes': self.notes_input.toPlainText().strip() or None,
        }

        QApplication.setOverrideCursor(Qt.WaitCursor)
        self.btn_save.setEnabled(False)
        self.btn_save.setText("Enregistrement...")
        try:
            success, paiement, message = self.controller.create_payment(
                data=data, user_id=user_id, ip=ip_local
            )
        finally:
            QApplication.restoreOverrideCursor()
            self.btn_save.setEnabled(True)
            self.btn_save.setText(" Enregistrer le paiement")

        if not success:
            QMessageBox.critical(self, "Erreur de paiement", message)
            return

        QMessageBox.information(
            self, "Paiement enregistré",
            f"✅ Paiement enregistré avec succès.\n\n"
            f"Reçu N° : {paiement.numero_recu}\n"
            f"Montant : {self._fmt(montant)}\n"
            f"Police : {self._police_number}\n"
            f"Mode : {self.mode_combo.currentText()}"
        )

        self.payment_saved.emit({
            'paiement_id': paiement.id,
            'numero_recu': paiement.numero_recu,
            'montant': montant,
            'numero_police': self._police_number,
        })
        self.accept()

    # ==================================================================
    # Utilitaires
    # ==================================================================
    @staticmethod
    def _fmt(value) -> str:
        try:
            return f"{float(value):,.0f} FCFA".replace(",", " ")
        except (TypeError, ValueError):
            return "0 FCFA"

    @staticmethod
    def _get_local_ip() -> str:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"