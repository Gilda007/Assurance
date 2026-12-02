# # addons/Automobiles/views/avenant_dialog.py
# """
# Dialogue de création d'avenant — Design aligné sur EvaluationsPage.

# Gère les 8 types d'avenants CIMA :
#   VEHICULE, ASSURE, GARANTIES, USAGE, PRIME, DUREE, RESILIATION, RECTIFICATION

# Workflow :
#   1. Sélection du contrat + type + sous-type + date d'effet
#   2. Modifications conditionnelles selon le type (véhicule, assuré, garanties, usage, prime…)
#   3. Impact financier (prime avant/après + delta temps réel)
#   4. Pièces justificatives à fournir
#   5. Création → BROUILLON (pièces auto-générées)
# """

# from datetime import datetime, date

# from PySide6.QtWidgets import (
#     QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
#     QLabel, QLineEdit, QComboBox, QDateEdit, QTextEdit,
#     QDoubleSpinBox, QSpinBox, QPushButton, QFrame, QGroupBox,
#     QGraphicsDropShadowEffect, QScrollArea, QWidget,
#     QSizePolicy, QMessageBox, QCheckBox,
#     QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
#     QStackedWidget,
# )
# from PySide6.QtCore import Qt, QDate, QSize
# from PySide6.QtGui import QColor, QFont

# import qtawesome as qta

# from addons.Automobiles.models.avenant_models import AvenantType
# from addons.Automobiles.views.fleet_vehicles_manager import FleetVehiclesManager


# AVENANT_TYPE_LABELS = {
#     AvenantType.VEHICULE:      "1. Modification du véhicule",
#     AvenantType.ASSURE:        "2. Modification de l'assuré",
#     AvenantType.GARANTIES:     "3. Modification des garanties",
#     AvenantType.USAGE:         "4. Modification de l'usage",
#     AvenantType.PRIME:         "5. Modification de la prime",
#     AvenantType.DUREE:         "6. Durée (prorogation / suspension)",
#     AvenantType.RESILIATION:   "7. Résiliation / annulation",
#     AvenantType.RECTIFICATION: "8. Rectification",
# }

# # Codes de garanties utilisés par VehicleGuarantee / VehicleGuaranteeOption
# GARANTIES_LIST = [
#     ("rc",          "RC / RTI"),
#     ("dr",          "Défense et Recours"),
#     ("vol",         "Vol"),
#     ("vb",          "Vol Braquage"),
#     ("in_garantie", "Incendie"),
#     ("bris",        "Bris de Glaces"),
#     ("ar",          "Assistance Réparation"),
#     ("dta",         "Dommages Tous Accidents"),
#     ("ipt",         "IPT + Conducteur"),
# ]

# # Usages / zones (extraits de l'enum, valeurs utiles au guichet)
# USAGES_LIST = [
#     ("UV001", "Promenade / Affaires"),
#     ("UV201", "Transport privé marchandises"),
#     ("UV203", "Véhicule utilitaire"),
#     ("UV301", "Commercial"),
#     ("UV304", "Transport public marchandises"),
#     ("UV4B02","Transport public voyageurs"),
#     ("UV701", "Auto-école"),
#     ("UV801", "Location"),
#     ("UV901", "Engin de chantier"),
# ]

# ZONES_LIST = [
#     ("A", "Zone A"),
#     ("B", "Zone B"),
#     ("C", "Zone C"),
# ]


# class AvenantDialog(QDialog):
#     """Dialogue de création d'un avenant."""

#     def __init__(self, avenant_controller, contract_controller,
#                  user, parent=None, contract_id=None, vehicle_id=None, main_controller=None):
#         super().__init__(parent)
#         if avenant_controller is None:
#             raise ValueError("AvenantDialog : avenant_controller est None.")
#         if contract_controller is None:
#             raise ValueError("AvenantDialog : contract_controller est None.")

#         self.avenant_ctrl = avenant_controller
#         self.contract_ctrl = contract_controller
#         self.main_ctrl = main_controller
#         self.user = user
#         self._preselected_contract_id = contract_id
#         self._preselected_vehicle_id = vehicle_id

#         self._pieces_ref = []
#         self._current_contract = None
#         self._current_vehicle = None
#         self._target_vehicle_id = None
#         self._target_fleet_id = None
#         self._fleet_vehicles_before = []   # IDs des véhicules de la flotte avant ouverture du manager
#         self._fleet_vehicles_after = []    # IDs après fermeture


#         self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
#         self.setAttribute(Qt.WA_TranslucentBackground)
#         self.setMinimumSize(950, 820)

#         self._drag_pos = None
#         self._setup_ui()

#         if self._preselected_contract_id:
#             idx = self.contract_combo.findData(self._preselected_contract_id)
#             if idx >= 0:
#                 self.contract_combo.setCurrentIndex(idx)

#     # ═══════════════════════════════════════════════════════════════
#     # UI
#     # ═══════════════════════════════════════════════════════════════

#     def _setup_ui(self):
#         outer = QVBoxLayout(self)
#         outer.setContentsMargins(20, 20, 20, 20)

#         self.card = QFrame()
#         self.card.setObjectName("MainCard")
#         self.card.setStyleSheet("""
#             QFrame#MainCard { background: white; border-radius: 20px; border: none; }
#         """)
#         shadow = QGraphicsDropShadowEffect()
#         shadow.setBlurRadius(40)
#         shadow.setColor(QColor(0, 0, 0, 40))
#         shadow.setOffset(0, 10)
#         self.card.setGraphicsEffect(shadow)

#         card_layout = QVBoxLayout(self.card)
#         card_layout.setContentsMargins(0, 0, 0, 0)
#         card_layout.setSpacing(0)

#         card_layout.addWidget(self._build_header())
#         card_layout.addWidget(self._build_content(), 1)
#         card_layout.addWidget(self._build_footer())

#         outer.addWidget(self.card)

#     def _build_header(self):
#         header = QFrame()
#         header.setFixedHeight(75)
#         header.setStyleSheet("""
#             QFrame {
#                 background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
#                     stop:0 #8b5cf6, stop:1 #6d28d9);
#                 border-top-left-radius: 20px;
#                 border-top-right-radius: 20px;
#             }
#         """)
#         layout = QHBoxLayout(header)
#         layout.setContentsMargins(28, 0, 20, 0)
#         layout.setSpacing(12)

#         icon_lbl = QLabel()
#         icon_lbl.setPixmap(
#             qta.icon('fa5s.file-signature', color='white').pixmap(QSize(26, 26))
#         )
#         layout.addWidget(icon_lbl)

#         title = QLabel("NOUVEL AVENANT")
#         title.setStyleSheet(
#             "color: white; font-size: 18px; font-weight: 800; letter-spacing: 1px;"
#         )
#         layout.addWidget(title)
#         layout.addStretch()

#         btn_close = QPushButton("✕")
#         btn_close.setCursor(Qt.PointingHandCursor)
#         btn_close.setFixedSize(32, 32)
#         btn_close.setStyleSheet("""
#             QPushButton {
#                 background: rgba(255,255,255,0.2); color: white;
#                 border: none; border-radius: 8px;
#                 font-size: 14px; font-weight: bold;
#             }
#             QPushButton:hover { background: #ef4444; }
#         """)
#         btn_close.clicked.connect(self.reject)
#         layout.addWidget(btn_close)

#         return header

#     def _build_content(self):
#         scroll = QScrollArea()
#         scroll.setWidgetResizable(True)
#         scroll.setFrameShape(QScrollArea.NoFrame)
#         scroll.setStyleSheet("""
#             QScrollArea { border: none; background: transparent; }
#             QScrollBar:vertical {
#                 border: none; background: #f1f5f9; width: 8px; border-radius: 4px;
#             }
#             QScrollBar::handle:vertical {
#                 background: #cbd5e1; border-radius: 4px; min-height: 20px;
#             }
#             QScrollBar::handle:vertical:hover { background: #94a3b8; }
#         """)

#         content = QWidget()
#         content.setStyleSheet("background: transparent;")
#         layout = QVBoxLayout(content)
#         layout.setContentsMargins(28, 24, 28, 24)
#         layout.setSpacing(20)

#         layout.addWidget(self._build_contract_section())
#         layout.addWidget(self._build_details_section())
#         layout.addWidget(self._build_modifs_section())      # ✅ NOUVEAU
#         layout.addWidget(self._build_finance_section())
#         layout.addWidget(self._build_pieces_section())
#         layout.addStretch()

#         scroll.setWidget(content)

#         # Rafraîchir les sections conditionnelles après construction complète
#         self._on_type_changed()
#         return scroll

#     # ───────────────────────────────────────────────────────────────
#     # SECTION 1 : Contrat + Type + Sous-type + Date d'effet
#     # ───────────────────────────────────────────────────────────────

#     def _build_contract_section(self):
#         group = QGroupBox("  Informations du contrat")
#         group.setStyleSheet(self._group_style())

#         form = QFormLayout(group)
#         form.setContentsMargins(24, 20, 24, 20)
#         form.setSpacing(14)

#         self.contract_combo = QComboBox()
#         self.contract_combo.setMinimumHeight(40)
#         self.contract_combo.setStyleSheet(self._field_style())
#         self.contract_combo.currentIndexChanged.connect(self._on_contract_changed)
#         self._load_contracts()
#         form.addRow(self._label("Contrat *"), self.contract_combo)

#         self.type_combo = QComboBox()
#         self.type_combo.setMinimumHeight(40)
#         self.type_combo.setStyleSheet(self._field_style())
#         for type_enum, label in AVENANT_TYPE_LABELS.items():
#             self.type_combo.addItem(label, type_enum)
#         self.type_combo.currentIndexChanged.connect(self._on_type_changed)
#         form.addRow(self._label("Type d'avenant *"), self.type_combo)

#         self.sous_type_combo = QComboBox()
#         self.sous_type_combo.setMinimumHeight(40)
#         self.sous_type_combo.setStyleSheet(self._field_style())
#         form.addRow(self._label("Sous-type *"), self.sous_type_combo)

#         self.date_effet = QDateEdit()
#         self.date_effet.setCalendarPopup(True)
#         self.date_effet.setMinimumHeight(40)
#         self.date_effet.setDate(QDate.currentDate())
#         self.date_effet.setStyleSheet(self._field_style())
#         form.addRow(self._label("Date d'effet *"), self.date_effet)

#         # Info cible
#         self.lbl_cible = QLabel("—")
#         self.lbl_cible.setStyleSheet(
#             "color: #8b5cf6; font-size: 11px; font-weight: 700;"
#         )
#         form.addRow(self._label("Cible"), self.lbl_cible)

#         self.btn_manage_fleet = QPushButton("  Gérer les véhicules de la flotte")
#         self.btn_manage_fleet.setCursor(Qt.PointingHandCursor)
#         self.btn_manage_fleet.setIcon(qta.icon('fa5s.truck', color='#8b5cf6'))
#         self.btn_manage_fleet.setIconSize(QSize(13, 13))
#         self.btn_manage_fleet.setStyleSheet("""
#             QPushButton {
#                 background: #f5f3ff; color: #6d28d9;
#                 border: 1px solid #ddd6fe; border-radius: 10px;
#                 padding: 9px 16px; font-size: 12px; font-weight: 700;
#                 text-align: left;
#             }
#             QPushButton:hover { background: #ede9fe; }
#             QPushButton:disabled {
#                 background: #f8fafc; color: #cbd5e1;
#                 border-color: #e2e8f0;
#             }
#         """)
#         self.btn_manage_fleet.setVisible(False)
#         self.btn_manage_fleet.clicked.connect(self._open_fleet_manager)
#         form.addRow(self._label("Flotte"), self.btn_manage_fleet)

#         return group

#     # ───────────────────────────────────────────────────────────────
#     # SECTION 2 : Motif + champs conditionnels date
#     # ───────────────────────────────────────────────────────────────

#     def _build_details_section(self):
#         group = QGroupBox("  Détails de la modification")
#         group.setStyleSheet(self._group_style())

#         layout = QVBoxLayout(group)
#         layout.setContentsMargins(24, 20, 24, 20)
#         layout.setSpacing(10)

#         layout.addWidget(self._label("Motif *"))
#         self.motif_input = QTextEdit()
#         self.motif_input.setPlaceholderText(
#             "Décrivez précisément la modification apportée au contrat…"
#         )
#         self.motif_input.setMinimumHeight(80)
#         self.motif_input.setMaximumHeight(120)
#         self.motif_input.setStyleSheet(self._field_style())
#         layout.addWidget(self.motif_input)

#         # ── Dates spécifiques (DUREE / RESILIATION) ──
#         self.dates_widget = QWidget()
#         dates_layout = QGridLayout(self.dates_widget)
#         dates_layout.setContentsMargins(0, 8, 0, 0)
#         dates_layout.setSpacing(10)

#         self.lbl_date_suspension = self._label("Date de suspension")
#         self.date_suspension = QDateEdit()
#         self.date_suspension.setCalendarPopup(True)
#         self.date_suspension.setStyleSheet(self._field_style())
#         self.date_suspension.setMinimumHeight(38)

#         self.lbl_date_reprise = self._label("Date de reprise")
#         self.date_reprise = QDateEdit()
#         self.date_reprise.setCalendarPopup(True)
#         self.date_reprise.setStyleSheet(self._field_style())
#         self.date_reprise.setMinimumHeight(38)

#         self.lbl_date_resiliation = self._label("Date de résiliation")
#         self.date_resiliation = QDateEdit()
#         self.date_resiliation.setCalendarPopup(True)
#         self.date_resiliation.setStyleSheet(self._field_style())
#         self.date_resiliation.setMinimumHeight(38)

#         dates_layout.addWidget(self.lbl_date_suspension, 0, 0)
#         dates_layout.addWidget(self.date_suspension, 0, 1)
#         dates_layout.addWidget(self.lbl_date_reprise, 1, 0)
#         dates_layout.addWidget(self.date_reprise, 1, 1)
#         dates_layout.addWidget(self.lbl_date_resiliation, 2, 0)
#         dates_layout.addWidget(self.date_resiliation, 2, 1)

#         self.dates_widget.setVisible(False)
#         layout.addWidget(self.dates_widget)

#         return group

#     # ───────────────────────────────────────────────────────────────
#     # SECTION 3 : Modifications conditionnelles (NOUVEAU)
#     # ───────────────────────────────────────────────────────────────

#     def _build_modifs_section(self):
#         """Contient un QStackedWidget avec un widget par type d'avenant."""
#         group = QGroupBox("  Modifications à appliquer")
#         group.setStyleSheet(self._group_style())

#         layout = QVBoxLayout(group)
#         layout.setContentsMargins(24, 20, 24, 20)
#         layout.setSpacing(10)

#         self.modifs_stack = QStackedWidget()
#         self.modifs_stack.setStyleSheet("QStackedWidget { background: transparent; }")

#         # Index 0 : placeholder (aucun type sélectionné)
#         placeholder = QLabel("Sélectionnez un type d'avenant.")
#         placeholder.setAlignment(Qt.AlignCenter)
#         placeholder.setStyleSheet("color: #94a3b8; padding: 20px;")
#         self.modifs_stack.addWidget(placeholder)

#         # Index 1 : VEHICULE
#         self.modifs_stack.addWidget(self._build_modifs_vehicule())

#         # Index 2 : ASSURE
#         self.modifs_stack.addWidget(self._build_modifs_assure())

#         # Index 3 : GARANTIES
#         self.modifs_stack.addWidget(self._build_modifs_garanties())

#         # Index 4 : USAGE
#         self.modifs_stack.addWidget(self._build_modifs_usage())

#         # Index 5 : PRIME
#         self.modifs_stack.addWidget(self._build_modifs_prime())

#         # Index 6 : DUREE
#         self.modifs_stack.addWidget(self._build_modifs_duree())

#         # Index 7 : RESILIATION
#         self.modifs_stack.addWidget(self._build_modifs_resiliation())

#         # Index 8 : RECTIFICATION
#         self.modifs_stack.addWidget(self._build_modifs_rectification())

#         layout.addWidget(self.modifs_stack)
#         return group

#     def _build_modifs_vehicule(self):
#         w = QWidget()
#         form = QGridLayout(w)
#         form.setContentsMargins(0, 0, 0, 0)
#         form.setSpacing(10)

#         self.v_immat = QLineEdit()
#         self.v_chassis = QLineEdit()
#         self.v_marque = QLineEdit()
#         self.v_modele = QLineEdit()
#         self.v_puissance = QSpinBox()
#         self.v_puissance.setRange(1, 50)
#         self.v_places = QSpinBox()
#         self.v_places.setRange(1, 100)
#         self.v_valeur_neuf = QDoubleSpinBox()
#         self.v_valeur_neuf.setRange(0, 1_000_000_000)
#         self.v_valeur_neuf.setDecimals(0)
#         self.v_valeur_venale = QDoubleSpinBox()
#         self.v_valeur_venale.setRange(0, 1_000_000_000)
#         self.v_valeur_venale.setDecimals(0)
#         self.v_categorie = QLineEdit()
#         self.v_genre = QLineEdit()
#         self.v_energie = QLineEdit()

#         for field in [self.v_immat, self.v_chassis, self.v_marque, self.v_modele,
#                       self.v_categorie, self.v_genre, self.v_energie]:
#             field.setStyleSheet(self._field_style())
#             field.setMinimumHeight(38)

#         form.addWidget(self._label("Immatriculation"), 0, 0)
#         form.addWidget(self.v_immat, 0, 1)
#         form.addWidget(self._label("Châssis"), 1, 0)
#         form.addWidget(self.v_chassis, 1, 1)
#         form.addWidget(self._label("Marque"), 2, 0)
#         form.addWidget(self.v_marque, 2, 1)
#         form.addWidget(self._label("Modèle"), 3, 0)
#         form.addWidget(self.v_modele, 3, 1)
#         form.addWidget(self._label("Puissance (CV)"), 4, 0)
#         form.addWidget(self.v_puissance, 4, 1)
#         form.addWidget(self._label("Places"), 5, 0)
#         form.addWidget(self.v_places, 5, 1)
#         form.addWidget(self._label("Valeur à neuf"), 6, 0)
#         form.addWidget(self.v_valeur_neuf, 6, 1)
#         form.addWidget(self._label("Valeur vénale"), 7, 0)
#         form.addWidget(self.v_valeur_venale, 7, 1)
#         form.addWidget(self._label("Catégorie"), 8, 0)
#         form.addWidget(self.v_categorie, 8, 1)
#         form.addWidget(self._label("Genre"), 9, 0)
#         form.addWidget(self.v_genre, 9, 1)
#         form.addWidget(self._label("Énergie"), 10, 0)
#         form.addWidget(self.v_energie, 10, 1)

#         return w

#     def _build_modifs_assure(self):
#         w = QWidget()
#         form = QGridLayout(w)
#         form.setContentsMargins(0, 0, 0, 0)
#         form.setSpacing(10)

#         self.a_nom = QLineEdit()
#         self.a_adresse = QLineEdit()
#         self.a_profession = QLineEdit()
#         self.a_conducteur = QLineEdit()
#         self.a_conducteur.setPlaceholderText("Nom du nouveau conducteur habituel")

#         for field in [self.a_nom, self.a_adresse, self.a_profession, self.a_conducteur]:
#             field.setStyleSheet(self._field_style())
#             field.setMinimumHeight(38)

#         form.addWidget(self._label("Nouveau nom"), 0, 0)
#         form.addWidget(self.a_nom, 0, 1)
#         form.addWidget(self._label("Nouvelle adresse"), 1, 0)
#         form.addWidget(self.a_adresse, 1, 1)
#         form.addWidget(self._label("Profession"), 2, 0)
#         form.addWidget(self.a_profession, 2, 1)
#         form.addWidget(self._label("Conducteur habituel"), 3, 0)
#         form.addWidget(self.a_conducteur, 3, 1)

#         return w

#     def _build_modifs_garanties(self):
#         w = QWidget()
#         grid = QGridLayout(w)
#         grid.setContentsMargins(0, 0, 0, 0)
#         grid.setSpacing(8)

#         self.garantie_checks = {}
#         self.garantie_amounts = {}

#         for i, (code, label) in enumerate(GARANTIES_LIST):
#             row = i // 2
#             col = (i % 2) * 3

#             cb = QCheckBox(label)
#             cb.setStyleSheet("font-size: 12px; font-weight: 600; padding: 4px;")
#             self.garantie_checks[code] = cb

#             amt = QDoubleSpinBox()
#             amt.setRange(0, 1_000_000_000)
#             amt.setDecimals(0)
#             amt.setStyleSheet(self._field_style())
#             amt.setMinimumHeight(36)
#             amt.setPrefix("FCFA ")
#             self.garantie_amounts[code] = amt

#             grid.addWidget(cb, row, col)
#             grid.addWidget(amt, row, col + 1)

#         return w

#     def _build_modifs_usage(self):
#         w = QWidget()
#         form = QGridLayout(w)
#         form.setContentsMargins(0, 0, 0, 0)
#         form.setSpacing(10)

#         self.u_usage = QComboBox()
#         for code, label in USAGES_LIST:
#             self.u_usage.addItem(label, code)
#         self.u_usage.setStyleSheet(self._field_style())
#         self.u_usage.setMinimumHeight(38)

#         self.u_zone = QComboBox()
#         for code, label in ZONES_LIST:
#             self.u_zone.addItem(label, code)
#         self.u_zone.setStyleSheet(self._field_style())
#         self.u_zone.setMinimumHeight(38)

#         form.addWidget(self._label("Nouvel usage"), 0, 0)
#         form.addWidget(self.u_usage, 0, 1)
#         form.addWidget(self._label("Nouvelle zone"), 1, 0)
#         form.addWidget(self.u_zone, 1, 1)

#         return w

#     def _build_modifs_prime(self):
#         w = QWidget()
#         form = QGridLayout(w)
#         form.setContentsMargins(0, 0, 0, 0)
#         form.setSpacing(10)

#         self.p_brute = QDoubleSpinBox()
#         self.p_brute.setRange(0, 1_000_000_000)
#         self.p_brute.setDecimals(0)
#         self.p_reduction = QDoubleSpinBox()
#         self.p_reduction.setRange(0, 100)
#         self.p_reduction.setDecimals(2)
#         self.p_reduction.setSuffix(" %")
#         self.p_nette = QDoubleSpinBox()
#         self.p_nette.setRange(0, 1_000_000_000)
#         self.p_nette.setDecimals(0)

#         for f in [self.p_brute, self.p_reduction, self.p_nette]:
#             f.setStyleSheet(self._field_style())
#             f.setMinimumHeight(38)

#         form.addWidget(self._label("Prime brute"), 0, 0)
#         form.addWidget(self.p_brute, 0, 1)
#         form.addWidget(self._label("Réduction"), 1, 0)
#         form.addWidget(self.p_reduction, 1, 1)
#         form.addWidget(self._label("Prime nette"), 2, 0)
#         form.addWidget(self.p_nette, 2, 1)

#         return w

#     def _build_modifs_duree(self):
#         w = QWidget()
#         lbl = QLabel(
#             "Renseignez les dates dans la section « Détails de la modification »."
#         )
#         lbl.setStyleSheet("color: #64748b; font-style: italic; padding: 10px;")
#         layout = QVBoxLayout(w)
#         layout.addWidget(lbl)
#         layout.addStretch()
#         return w

#     def _build_modifs_resiliation(self):
#         w = QWidget()
#         lbl = QLabel(
#             "Renseignez la date de résiliation dans la section « Détails de la modification »."
#         )
#         lbl.setStyleSheet("color: #64748b; font-style: italic; padding: 10px;")
#         layout = QVBoxLayout(w)
#         layout.addWidget(lbl)
#         layout.addStretch()
#         return w

#     def _build_modifs_rectification(self):
#         w = QWidget()
#         form = QGridLayout(w)
#         form.setContentsMargins(0, 0, 0, 0)
#         form.setSpacing(10)

#         self.r_champ = QComboBox()
#         self.r_champ.addItems([
#             "immatriculation", "chassis", "marque", "modele",
#             "nom_assure", "adresse_assure", "date_mise_circulation",
#         ])
#         self.r_champ.setStyleSheet(self._field_style())
#         self.r_champ.setMinimumHeight(38)

#         self.r_valeur = QLineEdit()
#         self.r_valeur.setStyleSheet(self._field_style())
#         self.r_valeur.setMinimumHeight(38)

#         form.addWidget(self._label("Champ à corriger"), 0, 0)
#         form.addWidget(self.r_champ, 0, 1)
#         form.addWidget(self._label("Nouvelle valeur"), 1, 0)
#         form.addWidget(self.r_valeur, 1, 1)

#         return w

#     # ───────────────────────────────────────────────────────────────
#     # SECTION 4 : Impact financier
#     # ───────────────────────────────────────────────────────────────

#     def _build_finance_section(self):
#         group = QGroupBox("  Impact financier")
#         group.setStyleSheet(self._group_style())

#         grid = QGridLayout(group)
#         grid.setContentsMargins(24, 20, 24, 20)
#         grid.setSpacing(16)

#         grid.addWidget(self._label("Prime avant (FCFA)"), 0, 0)
#         grid.addWidget(self._label("Prime après (FCFA)"), 0, 1)
#         grid.addWidget(self._label("Delta"), 0, 2)

#         self.prime_avant = QDoubleSpinBox()
#         self.prime_avant.setRange(0, 100_000_000_000)
#         self.prime_avant.setDecimals(0)
#         self.prime_avant.setMinimumHeight(42)
#         self.prime_avant.setStyleSheet(self._field_style())
#         self.prime_avant.valueChanged.connect(self._on_primes_changed)
#         grid.addWidget(self.prime_avant, 1, 0)

#         self.prime_apres = QDoubleSpinBox()
#         self.prime_apres.setRange(0, 100_000_000_000)
#         self.prime_apres.setDecimals(0)
#         self.prime_apres.setMinimumHeight(42)
#         self.prime_apres.setStyleSheet(self._field_style())
#         self.prime_apres.valueChanged.connect(self._on_primes_changed)
#         grid.addWidget(self.prime_apres, 1, 1)

#         self.delta_label = QLabel("—")
#         self.delta_label.setAlignment(Qt.AlignCenter)
#         self.delta_label.setMinimumHeight(42)
#         self.delta_label.setStyleSheet(self._delta_style("neutral"))
#         grid.addWidget(self.delta_label, 1, 2)

#         grid.setColumnStretch(0, 1)
#         grid.setColumnStretch(1, 1)
#         grid.setColumnStretch(2, 1)

#         return group

#     # ───────────────────────────────────────────────────────────────
#     # SECTION 5 : Pièces
#     # ───────────────────────────────────────────────────────────────

#     def _build_pieces_section(self):
#         group = QGroupBox("  Pièces justificatives à fournir")
#         group.setStyleSheet(self._group_style())

#         layout = QVBoxLayout(group)
#         layout.setContentsMargins(24, 20, 24, 20)
#         layout.setSpacing(10)

#         self.lbl_pieces_hint = QLabel(
#             "Les pièces obligatoires seront créées automatiquement à l'enregistrement."
#         )
#         self.lbl_pieces_hint.setStyleSheet(
#             "color: #64748b; font-size: 11px; font-style: italic;"
#         )
#         layout.addWidget(self.lbl_pieces_hint)

#         self.table_pieces = QTableWidget()
#         self.table_pieces.setColumnCount(2)
#         self.table_pieces.setHorizontalHeaderLabels(["Pièce", "Obligatoire"])
#         self.table_pieces.horizontalHeader().setSectionResizeMode(
#             0, QHeaderView.Stretch
#         )
#         self.table_pieces.horizontalHeader().setSectionResizeMode(
#             1, QHeaderView.ResizeToContents
#         )
#         self.table_pieces.verticalHeader().setVisible(False)
#         self.table_pieces.setEditTriggers(QAbstractItemView.NoEditTriggers)
#         # self.table_pieces.setMaximumHeight(180)
#         self.table_pieces.setStyleSheet("""
#             QTableWidget {
#                 background: #f8fafc; border: 1px solid #e2e8f0;
#                 border-radius: 8px; font-size: 12px;
#             }
#             QHeaderView::section {
#                 background: #eff6ff; padding: 6px 8px;
#                 font-weight: 600; font-size: 11px;
#                 color: #475569; border: none;
#             }
#         """)
#         layout.addWidget(self.table_pieces)

#         return group

#     # ───────────────────────────────────────────────────────────────
#     # FOOTER
#     # ───────────────────────────────────────────────────────────────

#     def _build_footer(self):
#         footer = QFrame()
#         footer.setFixedHeight(80)
#         footer.setStyleSheet("""
#             QFrame {
#                 background: #f8fafc; border-top: 1px solid #e2e8f0;
#                 border-bottom-left-radius: 20px;
#                 border-bottom-right-radius: 20px;
#             }
#         """)
#         layout = QHBoxLayout(footer)
#         layout.setContentsMargins(28, 0, 28, 0)
#         layout.setSpacing(12)
#         layout.addStretch()

#         btn_cancel = QPushButton("  Annuler")
#         btn_cancel.setCursor(Qt.PointingHandCursor)
#         btn_cancel.setFixedHeight(42)
#         btn_cancel.setIcon(qta.icon('fa5s.times', color='#64748b'))
#         btn_cancel.setIconSize(QSize(12, 12))
#         btn_cancel.setStyleSheet("""
#             QPushButton {
#                 background: white; border: 1px solid #e2e8f0;
#                 border-radius: 10px; padding: 8px 20px;
#                 font-size: 13px; font-weight: 600; color: #64748b;
#                 text-align: left;
#             }
#             QPushButton:hover {
#                 background: #f1f5f9; border-color: #cbd5e1; color: #0f172a;
#             }
#         """)
#         btn_cancel.clicked.connect(self.reject)
#         layout.addWidget(btn_cancel)

#         self.btn_save = QPushButton("  Créer l'avenant")
#         self.btn_save.setCursor(Qt.PointingHandCursor)
#         self.btn_save.setFixedHeight(42)
#         self.btn_save.setIcon(qta.icon('fa5s.check', color='white'))
#         self.btn_save.setIconSize(QSize(13, 13))
#         self.btn_save.setStyleSheet("""
#             QPushButton {
#                 background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
#                     stop:0 #8b5cf6, stop:1 #6d28d9);
#                 color: white; border: none; border-radius: 10px;
#                 padding: 8px 24px; font-size: 13px; font-weight: 700;
#                 text-align: left;
#             }
#             QPushButton:hover {
#                 background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
#                     stop:0 #7c3aed, stop:1 #5b21b6);
#             }
#         """)
#         self.btn_save.clicked.connect(self._save)
#         layout.addWidget(self.btn_save)

#         return footer

#     # ═══════════════════════════════════════════════════════════════
#     # STYLES
#     # ═══════════════════════════════════════════════════════════════

#     def _group_style(self):
#         return """
#             QGroupBox {
#                 font-size: 13px; font-weight: 800; color: #8b5cf6;
#                 border: 2px solid #e2e8f0; border-radius: 14px;
#                 margin-top: 12px; padding-top: 12px; background: white;
#             }
#             QGroupBox::title {
#                 subcontrol-origin: margin; left: 18px; padding: 0 10px;
#             }
#         """

#     def _field_style(self):
#         return """
#             QComboBox, QLineEdit, QDateEdit, QDoubleSpinBox, QSpinBox, QTextEdit {
#                 background: #f8fafc; border: 2px solid #e2e8f0;
#                 border-radius: 10px; padding: 9px 12px;
#                 font-size: 13px; color: #1e293b;
#             }
#             QComboBox:hover, QLineEdit:hover, QDateEdit:hover,
#             QDoubleSpinBox:hover, QSpinBox:hover, QTextEdit:hover {
#                 border-color: #cbd5e1;
#             }
#             QComboBox:focus, QLineEdit:focus, QDateEdit:focus,
#             QDoubleSpinBox:focus, QSpinBox:focus, QTextEdit:focus {
#                 border-color: #8b5cf6; background: white;
#             }
#         """

#     def _label(self, text: str) -> QLabel:
#         lbl = QLabel(text)
#         lbl.setStyleSheet(
#             "color: #475569; font-size: 12px; font-weight: 700;"
#             "background: transparent;"
#         )
#         return lbl

#     def _delta_style(self, kind: str) -> str:
#         if kind == "positive":
#             bg, border, color = "#fef2f2", "#fecaca", "#dc2626"
#         elif kind == "negative":
#             bg, border, color = "#f0fdf4", "#bbf7d0", "#16a34a"
#         else:
#             bg, border, color = "#f8fafc", "#e2e8f0", "#64748b"
#         return f"""
#             QLabel {{
#                 background: {bg}; border: 2px solid {border};
#                 border-radius: 10px; padding: 9px 12px;
#                 font-size: 14px; font-weight: 800; color: {color};
#             }}
#         """

#     # ═══════════════════════════════════════════════════════════════
#     # LOGIQUE
#     # ═══════════════════════════════════════════════════════════════

#     def _load_contracts(self):
#         try:
#             contracts = self.contract_ctrl.get_all_contracts(
#                 limit=200, with_relations=True
#             )
#             self.contract_combo.addItem("— Sélectionner un contrat —", None)
#             for c in contracts:
#                 owner_name = '-'
#                 if hasattr(c, 'owner') and c.owner:
#                     owner_name = getattr(c.owner, 'nom', '-')
#                 label = f"{c.numero_police} — {owner_name}"
#                 self.contract_combo.addItem(label, c.id)
#         except Exception as e:
#             print(f"⚠️ Erreur chargement contrats: {e}")

#     def _on_contract_changed(self):
#         """Préremplit les champs + résout la cible (véhicule/flotte)."""
#         contract_id = self.contract_combo.currentData()
#         if not contract_id:
#             self._current_contract = None
#             self._current_vehicle = None
#             self._target_vehicle_id = None
#             self._target_fleet_id = None
#             self.lbl_cible.setText("—")
#             return

#         # Récupérer le contrat
#         try:
#             self._current_contract = self.contract_ctrl.get_contract_by_id(contract_id)
#         except Exception:
#             try:
#                 self._current_contract = self.contract_ctrl.get_contract(contract_id)
#             except Exception:
#                 self._current_contract = None

#         if not self._current_contract:
#             self.lbl_cible.setText("⚠️ Contrat introuvable")
#             return

#         has_fleet = bool(self._target_fleet_id)
#         self.btn_manage_fleet.setVisible(has_fleet)

#         # Mémoriser l'état initial de la flotte
#         self._fleet_vehicles_before = []
#         self._fleet_vehicles_after = []
#         if has_fleet:
#             try:
#                 from addons.Automobiles.models.flottes_models import Fleet
#                 fleet = self.contract_ctrl.db.query(Fleet).filter_by(
#                     id=self._target_fleet_id
#                 ).first()
#                 if fleet and fleet.vehicles:
#                     self._fleet_vehicles_before = [v.id for v in fleet.vehicles]
#                     self._fleet_vehicles_after = list(self._fleet_vehicles_before)
#             except Exception:
#                 pass

#         # ✅ Résoudre la cible
#         self._target_vehicle_id = getattr(self._current_contract, 'vehicle_id', None)
#         self._target_fleet_id = getattr(self._current_contract, 'fleet_id', None)

#         if self._preselected_vehicle_id:
#             self._target_vehicle_id = self._preselected_vehicle_id

#         if self._target_vehicle_id:
#             # Charger le véhicule
#             try:
#                 from addons.Automobiles.models.automobile_models import Vehicle
#                 vehicle = self.contract_ctrl.db.query(Vehicle).filter_by(
#                     id=self._target_vehicle_id
#                 ).first()
#                 self._current_vehicle = vehicle
#             except Exception:
#                 self._current_vehicle = None

#             if self._current_vehicle:
#                 v = self._current_vehicle
#                 immat = getattr(v, 'immatriculation', '—') or '—'
#                 pttc = float(getattr(v, 'pttc', 0) or 0)
#                 pttc_str = f"{pttc:,.0f} FCFA".replace(",", " ")
#                 self.lbl_cible.setText(f"{immat} — {pttc_str}")
#             else:
#                 self.lbl_cible.setText(f"Véhicule ID {self._target_vehicle_id}")

#         elif self._target_fleet_id:
#             try:
#                 from addons.Automobiles.models.flottes_models import Fleet
#                 fleet = self.contract_ctrl.db.query(Fleet).filter_by(
#                     id=self._target_fleet_id
#                 ).first()
#                 if fleet:
#                     self.lbl_cible.setText(
#                         f"Flotte {fleet.code_flotte or fleet.nom_flotte} "
#                         f"— {float(fleet.total_pttc or 0):,.0f} FCFA".replace(",", " ")
#                     )
#                 else:
#                     self.lbl_cible.setText(f"Flotte ID {self._target_fleet_id}")
#             except Exception:
#                 self.lbl_cible.setText(f"Flotte ID {self._target_fleet_id}")
#         else:
#             self.lbl_cible.setText("⚠️ Aucun véhicule ni flotte associé")

#         # Préremplir la prime avant
#         prime = float(getattr(self._current_contract, 'prime_totale_ttc', 0) or 0)
#         self.prime_avant.setValue(prime)
#         self.prime_apres.setValue(prime)

#         # Préremplir la date d'effet
#         date_debut = getattr(self._current_contract, 'date_debut', None)
#         if date_debut:
#             if isinstance(date_debut, datetime):
#                 self.date_effet.setDate(
#                     QDate(date_debut.year, date_debut.month, date_debut.day)
#                 )
#             elif isinstance(date_debut, date):
#                 self.date_effet.setDate(
#                     QDate(date_debut.year, date_debut.month, date_debut.day)
#                 )

#         # Préremplir les champs VEHICULE si véhicule chargé
#         if self._current_vehicle:
#             v = self._current_vehicle
#             self.v_immat.setText(str(getattr(v, 'immatriculation', '') or ''))
#             self.v_chassis.setText(str(getattr(v, 'chassis', '') or ''))
#             self.v_marque.setText(str(getattr(v, 'marque', '') or ''))
#             self.v_modele.setText(str(getattr(v, 'modele', '') or ''))
#             self.v_puissance.setValue(int(getattr(v, 'puissance_fiscale', 0) or 0))
#             self.v_places.setValue(int(getattr(v, 'places', 5) or 5))
#             self.v_valeur_neuf.setValue(float(getattr(v, 'valeur_neuf', 0) or 0))
#             self.v_valeur_venale.setValue(float(getattr(v, 'valeur_venale', 0) or 0))
#             self.v_categorie.setText(str(getattr(v, 'categorie', '') or ''))
#             self.v_genre.setText(str(getattr(v, 'genre', '') or ''))
#             self.v_energie.setText(str(getattr(v, 'energie', '') or ''))

#         self._update_delta()

#     def _on_type_changed(self):
#         """Met à jour sous-types, champs conditionnels, modifs et pièces."""
#         type_enum = self.type_combo.currentData()

#         if self.avenant_ctrl is None:
#             return

#         # ✅ Garde-fou (widgets pas encore créés)
#         if not hasattr(self, 'dates_widget') or not hasattr(self, 'modifs_stack'):
#             return

#         # 1. Sous-types
#         self.sous_type_combo.clear()
#         if type_enum:
#             sous_types = self.avenant_ctrl.SOUS_TYPES.get(type_enum, set())
#             for st in sorted(sous_types):
#                 self.sous_type_combo.addItem(st, st)

#         # 2. Dates conditionnelles
#         is_duree = type_enum == AvenantType.DUREE
#         is_resiliation = type_enum == AvenantType.RESILIATION
#         self.dates_widget.setVisible(is_duree or is_resiliation)
#         self.lbl_date_suspension.setVisible(is_duree)
#         self.date_suspension.setVisible(is_duree)
#         self.lbl_date_reprise.setVisible(is_duree)
#         self.date_reprise.setVisible(is_duree)
#         self.lbl_date_resiliation.setVisible(is_resiliation)
#         self.date_resiliation.setVisible(is_resiliation)

#         # 3. Stack des modifications
#         mapping = {
#             AvenantType.VEHICULE:      1,
#             AvenantType.ASSURE:        2,
#             AvenantType.GARANTIES:     3,
#             AvenantType.USAGE:         4,
#             AvenantType.PRIME:         5,
#             AvenantType.DUREE:         6,
#             AvenantType.RESILIATION:   7,
#             AvenantType.RECTIFICATION: 8,
#         }
#         self.modifs_stack.setCurrentIndex(mapping.get(type_enum, 0))
#         # ✅ Afficher le bouton flotte pour RETRAIT_FLOTTE / AJOUT_FLOTTE
#         sous_type = self.sous_type_combo.currentData()
#         need_fleet_manager = (
#             type_enum == AvenantType.VEHICULE
#             and sous_type in ('RETRAIT_FLOTTE', 'AJOUT_FLOTTE')
#             and bool(self._target_fleet_id)
#         )
#         if hasattr(self, 'btn_manage_fleet'):
#             self.btn_manage_fleet.setVisible(need_fleet_manager)
#         # 4. Pièces
#         self._load_pieces_ref(type_enum)
#         self._prefill_fields_for_type(type_enum)

        
#         # 5. Recalculer la prime après
#         self._recalc_prime_apres()

#     def _load_pieces_ref(self, type_enum):
#         self.table_pieces.setRowCount(0)
#         if not type_enum:
#             return
#         try:
#             self._pieces_ref = self.avenant_ctrl.get_pieces_ref_for_type(type_enum)
#         except Exception:
#             self._pieces_ref = []
#         self.table_pieces.setRowCount(len(self._pieces_ref))
#         for i, p in enumerate(self._pieces_ref):
#             self.table_pieces.setItem(
#                 i, 0, QTableWidgetItem(f"  {p.get('libelle', p.get('code_piece'))}")
#             )
#             ob = QTableWidgetItem("Oui" if p.get('obligatoire') else "Non")
#             ob.setTextAlignment(Qt.AlignCenter)
#             ob.setForeground(QColor("#dc2626" if p.get('obligatoire') else "#94a3b8"))
#             self.table_pieces.setItem(i, 1, ob)

#     def _on_primes_changed(self):
#         self._update_delta()

#     def _prefill_fields_for_type(self, type_enum):
#         """Préremplit les champs du widget actif avec les données actuelles."""
#         if not self._current_vehicle:
#             return

#         v = self._current_vehicle

#         if type_enum == AvenantType.VEHICULE:
#             self.v_immat.setText(str(getattr(v, 'immatriculation', '') or ''))
#             self.v_chassis.setText(str(getattr(v, 'chassis', '') or ''))
#             self.v_marque.setText(str(getattr(v, 'marque', '') or ''))
#             self.v_modele.setText(str(getattr(v, 'modele', '') or ''))
#             self.v_puissance.setValue(int(getattr(v, 'puissance_fiscale', 0) or 0))
#             self.v_places.setValue(int(getattr(v, 'places', 5) or 5))
#             self.v_valeur_neuf.setValue(float(getattr(v, 'valeur_neuf', 0) or 0))
#             self.v_valeur_venale.setValue(float(getattr(v, 'valeur_venale', 0) or 0))
#             self.v_categorie.setText(str(getattr(v, 'categorie', '') or ''))
#             self.v_genre.setText(str(getattr(v, 'genre', '') or ''))
#             self.v_energie.setText(str(getattr(v, 'energie', '') or ''))

#         elif type_enum == AvenantType.GARANTIES:
#             # Remplir checkboxes + montants depuis les garanties actuelles
#             try:
#                 g = getattr(v, 'guarantees', None)
#                 opts = getattr(v, 'guarantee_options', None)
#                 if g:
#                     mapping = {
#                         'rc': 'rc', 'dr': 'dr', 'vol': 'vol', 'vb': 'vb',
#                         'in_garantie': 'in_garantie', 'bris': 'bris',
#                         'ar': 'ar', 'dta': 'dta', 'ipt': 'ipt',
#                     }
#                     for code, attr in mapping.items():
#                         amount = float(getattr(g, attr, 0) or 0)
#                         self.garantie_amounts[code].setValue(amount)
#                         if opts:
#                             checked = bool(getattr(opts, attr, False))
#                         else:
#                             checked = amount > 0
#                         self.garantie_checks[code].setChecked(checked)
#             except Exception as e:
#                 print(f"⚠️ Erreur préremplissage garanties : {e}")

#         elif type_enum == AvenantType.USAGE:
#             usage = getattr(v, 'usage', '') or ''
#             zone = getattr(v, 'zone', '') or ''
#             idx_u = self.u_usage.findData(usage)
#             if idx_u >= 0:
#                 self.u_usage.setCurrentIndex(idx_u)
#             idx_z = self.u_zone.findData(zone)
#             if idx_z >= 0:
#                 self.u_zone.setCurrentIndex(idx_z)

#         elif type_enum == AvenantType.PRIME:
#             self.p_brute.setValue(float(getattr(v, 'prime_brute', 0) or 0))
#             self.p_reduction.setValue(float(getattr(v, 'reduction', 0) or 0))
#             self.p_nette.setValue(float(getattr(v, 'prime_nette', 0) or 0))

#         elif type_enum == AvenantType.ASSURE:
#             c = self._current_contract
#             if c and getattr(c, 'owner', None):
#                 owner = c.owner
#                 self.a_nom.setText(str(getattr(owner, 'nom', '') or ''))
#                 self.a_adresse.setText(str(getattr(owner, 'adresse', '') or ''))
#                 self.a_profession.setText(str(getattr(owner, 'profession', '') or ''))

#     def _update_delta(self):
#         avant = self.prime_avant.value()
#         apres = self.prime_apres.value()
#         delta = apres - avant
#         if delta > 0:
#             self.delta_label.setText(f"+ {delta:,.0f} FCFA".replace(",", " "))
#             self.delta_label.setStyleSheet(self._delta_style("positive"))
#         elif delta < 0:
#             self.delta_label.setText(f"− {abs(delta):,.0f} FCFA".replace(",", " "))
#             self.delta_label.setStyleSheet(self._delta_style("negative"))
#         else:
#             self.delta_label.setText("—")
#             self.delta_label.setStyleSheet(self._delta_style("neutral"))

#     def _recalc_prime_apres(self):
#         """Recalcule prime_apres en fonction du type (approximatif)."""
#         type_enum = self.type_combo.currentData()
#         avant = self.prime_avant.value()

#         # Pour PRIME, on prend la prime nette saisie
#         if type_enum == AvenantType.PRIME:
#             nette = self.p_nette.value()
#             if nette > 0:
#                 self.prime_apres.setValue(nette)
#                 return

#         # Pour GARANTIES, on ajoute les montants cochés
#         if type_enum == AvenantType.GARANTIES:
#             total = 0
#             for code, cb in self.garantie_checks.items():
#                 if cb.isChecked():
#                     total += self.garantie_amounts[code].value()
#             if total > 0:
#                 self.prime_apres.setValue(avant + total)
#                 return

#         # Sinon on laisse l'utilisateur saisir manuellement
#         self._update_delta()

#     def _open_fleet_manager(self):
#         """
#         Ouvre FleetVehiclesManager sur la flotte du contrat.
#         À la fermeture, compare l'état avant/après et ajuste les montants.
#         """
#         if not self._target_fleet_id:
#             QMessageBox.warning(self, "Erreur", "Aucune flotte associée au contrat.")
#             return

#         # Récupérer l'objet Fleet
#         try:
#             from addons.Automobiles.models.flottes_models import Fleet
#             fleet = self.contract_ctrl.db.query(Fleet).filter_by(
#                 id=self._target_fleet_id
#             ).first()
#         except Exception as e:
#             QMessageBox.critical(self, "Erreur", f"Impossible de charger la flotte :\n{e}")
#             return

#         if not fleet:
#             QMessageBox.critical(self, "Erreur", "Flotte introuvable.")
#             return

#         # Mémoriser l'état avant
#         self._fleet_vehicles_before = [v.id for v in (fleet.vehicles or [])]

#         # Ouvrir le manager
#         manager = FleetVehiclesManager(
#             controller=self.contract_ctrl,   # doit exposer .vehicles et .fleets
#             fleet=fleet,
#             parent=self,
#         )

#         # Connecter le signal de mise à jour
#         manager.vehicles_updated.connect(self._on_fleet_vehicles_updated)
#         manager.exec()

#         # Après fermeture, récupérer l'état final
#         self._refresh_fleet_state()

#     def _on_fleet_vehicles_updated(self):
#         """Appelé quand FleetVehiclesManager valide les modifications."""
#         self._refresh_fleet_state()

#     def _refresh_fleet_state(self):
#         """
#         Recharge la flotte, compare avant/après, met à jour :
#           - self._fleet_vehicles_after
#           - les montants de la flotte (recalculer_totaux_depuis_vehicules)
#           - le libellé de la cible
#           - les snapshots donnees_avant / donnees_apres
#         """
#         if not self._target_fleet_id:
#             return

#         try:
#             from addons.Automobiles.models.flottes_models import Fleet
#             from addons.Automobiles.models.automobile_models import Vehicle
#             db = self.contract_ctrl.db

#             # Forcer un rafraîchissement de la session
#             db.expire_all()

#             fleet = db.query(Fleet).filter_by(id=self._target_fleet_id).first()
#             if not fleet:
#                 return

#             # IDs après
#             self._fleet_vehicles_after = [v.id for v in (fleet.vehicles or [])]

#             # ✅ Détecter les retraits / ajouts
#             retires = set(self._fleet_vehicles_before) - set(self._fleet_vehicles_after)
#             ajoutes = set(self._fleet_vehicles_after) - set(self._fleet_vehicles_before)

#             # ✅ Mettre à jour Vehicle.fleet_id pour chaque véhicule retiré
#             for vid in retires:
#                 v = db.query(Vehicle).filter_by(id=vid).first()
#                 if v and v.fleet_id == fleet.id:
#                     v.fleet_id = None
#                     # Supprimer les garanties flotte associées
#                     if v.fleet_guarantees:
#                         db.delete(v.fleet_guarantees)

#             # ✅ Pour les ajouts, fleet_id est déjà mis à jour par le manager

#             # ✅ Recalculer les totaux de la flotte
#             if hasattr(fleet, 'recalculer_totaux_depuis_vehicules'):
#                 db.flush()
#                 fleet.recalculer_totaux_depuis_vehicules()

#             db.commit()

#             # ✅ Mettre à jour le libellé de la cible
#             immat_list = [v.immatriculation for v in (fleet.vehicles or [])][:3]
#             immat_txt = ", ".join(immat_list)
#             if len(fleet.vehicles or []) > 3:
#                 immat_txt += "…"
#             self.lbl_cible.setText(
#                 f"Flotte {fleet.code_flotte or fleet.nom_flotte} — "
#                 f"{len(fleet.vehicles or [])} véhicule(s) : {immat_txt or '—'}  ·  "
#                 f"PTTC {float(fleet.total_pttc or 0):,.0f} FCFA".replace(",", " ")
#             )

#             # ✅ Préparer les snapshots pour l'avenant
#             self._prepare_fleet_snapshot(retires, ajoutes, fleet)

#         except Exception as e:
#             QMessageBox.critical(self, "Erreur", f"Erreur mise à jour flotte :\n{e}")
#             import traceback
#             traceback.print_exc()

#     def _prepare_fleet_snapshot(self, retires, ajoutes, fleet):
#         """
#         Met à jour les données internes pour que _build_donnees_apres()
#         reflète les changements de composition de la flotte.
#         """
#         self._pending_fleet_changes = {
#             'retires': list(retires),
#             'ajoutes': list(ajoutes),
#             'fleet_id': fleet.id,
#             'fleet_vehicles_after': list(self._fleet_vehicles_after),
#         }

#     # ═══════════════════════════════════════════════════════════════
#     # SAUVEGARDE
#     # ═══════════════════════════════════════════════════════════════

#     def _save(self):
#         contract_id = self.contract_combo.currentData()
#         if not contract_id:
#             QMessageBox.warning(self, "Champs manquants",
#                                 "Veuillez sélectionner un contrat.")
#             return

#         type_enum = self.type_combo.currentData()
#         if not type_enum:
#             QMessageBox.warning(self, "Champs manquants",
#                                 "Veuillez sélectionner un type d'avenant.")
#             return

#         sous_type = self.sous_type_combo.currentData()
#         if not sous_type:
#             QMessageBox.warning(self, "Champs manquants",
#                                 "Veuillez sélectionner un sous-type.")
#             return

#         motif = self.motif_input.toPlainText().strip()
#         if not motif:
#             QMessageBox.warning(self, "Champs manquants",
#                                 "Le motif de l'avenant est obligatoire.")
#             return

#         # ✅ Vérifier la cible
#         if not self._target_vehicle_id and not self._target_fleet_id:
#             QMessageBox.critical(
#                 self, "Cible manquante",
#                 "Ce contrat n'est associé à aucun véhicule ni flotte.\n"
#                 "Associez d'abord le contrat à un véhicule ou une flotte."
#             )
#             return

#         date_effet = self.date_effet.date().toPython()

#         # Dates spécifiques
#         date_suspension = date_reprise = date_resiliation = None
#         if type_enum == AvenantType.DUREE:
#             date_suspension = self.date_suspension.date().toPython()
#             date_reprise = self.date_reprise.date().toPython()
#         elif type_enum == AvenantType.RESILIATION:
#             date_resiliation = self.date_resiliation.date().toPython()

#         # ✅ Construire donnees_avant / donnees_apres selon le type
#         donnees_avant = self._build_donnees_avant()
#         donnees_apres = self._build_donnees_apres(type_enum)
#         champs = [k for k in donnees_apres if donnees_avant.get(k) != donnees_apres.get(k)]

#         data = {
#             'contract_id': contract_id,
#             'vehicle_id': self._target_vehicle_id,
#             'fleet_id': self._target_fleet_id,
#             'type_avenant': type_enum,
#             'sous_type': sous_type,
#             'date_effet': date_effet,
#             'motif': motif,
#             'prime_avant': self.prime_avant.value(),
#             'prime_apres': self.prime_apres.value(),
#             'donnees_avant': donnees_avant,
#             'donnees_apres': donnees_apres,
#             'champs_modifies': champs,
#             'date_suspension': date_suspension,
#             'date_reprise': date_reprise,
#             'date_resiliation': date_resiliation,
#         }

#         try:
#             success, msg = self.avenant_ctrl.create_avenant(data)
#         except Exception as e:
#             QMessageBox.critical(self, "Erreur", f"Erreur :\n{e}")
#             return

#         if success:
#             QMessageBox.information(
#                 self, "Succès",
#                 f"Avenant {msg} créé (statut BROUILLON).\n"
#                 f"Champs modifiés : {', '.join(champs) if champs else '—'}\n"
#                 f"Les pièces ont été auto-générées."
#             )
#             self.accept()
#         else:
#             QMessageBox.critical(self, "Erreur", msg or "Erreur inconnue.")

#     # def _build_donnees_avant(self) -> dict:
#     #     """Snapshot « avant » depuis le contrat + véhicule actuels."""
#     #     result = {}
#     #     if self._current_contract:
#     #         c = self._current_contract
#     #         result['prime_totale_ttc'] = float(getattr(c, 'prime_totale_ttc', 0) or 0)
#     #         result['date_debut'] = str(getattr(c, 'date_debut', '') or '')
#     #         result['date_fin'] = str(getattr(c, 'date_fin', '') or '')
#     #         result['statut'] = str(getattr(c, 'statut', '') or '')
#     #     if self._current_vehicle:
#     #         v = self._current_vehicle
#     #         result['immatriculation'] = str(getattr(v, 'immatriculation', '') or '')
#     #         result['chassis'] = str(getattr(v, 'chassis', '') or '')
#     #         result['marque'] = str(getattr(v, 'marque', '') or '')
#     #         result['modele'] = str(getattr(v, 'modele', '') or '')
#     #         result['puissance_fiscale'] = int(getattr(v, 'puissance_fiscale', 0) or 0)
#     #         result['places'] = int(getattr(v, 'places', 5) or 5)
#     #         result['valeur_neuf'] = float(getattr(v, 'valeur_neuf', 0) or 0)
#     #         result['valeur_venale'] = float(getattr(v, 'valeur_venale', 0) or 0)
#     #         result['categorie'] = str(getattr(v, 'categorie', '') or '')
#     #         result['genre'] = str(getattr(v, 'genre', '') or '')
#     #         result['energie'] = str(getattr(v, 'energie', '') or '')
#     #     return result

#     def _build_donnees_avant(self) -> dict:
#         """Snapshot « avant » depuis le contrat + véhicule actuels."""
#         result = {}
#         if self._current_contract:
#             c = self._current_contract
#             result['prime_totale_ttc'] = float(getattr(c, 'prime_totale_ttc', 0) or 0)

#             # ✅ Ne PAS sérialiser les dates en str
#             date_debut = getattr(c, 'date_debut', None)
#             if isinstance(date_debut, datetime):
#                 result['date_debut'] = date_debut.isoformat()
#             elif isinstance(date_debut, date):
#                 result['date_debut'] = date_debut.isoformat()

#             date_fin = getattr(c, 'date_fin', None)
#             if isinstance(date_fin, datetime):
#                 result['date_fin'] = date_fin.isoformat()
#             elif isinstance(date_fin, date):
#                 result['date_fin'] = date_fin.isoformat()

#             # ✅ Statut : extraire .value si enum
#             statut = getattr(c, 'statut', None)
#             if statut is not None:
#                 result['statut'] = statut.value if hasattr(statut, 'value') else str(statut)

#         if self._current_vehicle:
#             v = self._current_vehicle
#             result['immatriculation'] = str(getattr(v, 'immatriculation', '') or '')
#             result['chassis'] = str(getattr(v, 'chassis', '') or '')
#             result['marque'] = str(getattr(v, 'marque', '') or '')
#             result['modele'] = str(getattr(v, 'modele', '') or '')
#             result['puissance_fiscale'] = int(getattr(v, 'puissance_fiscale', 0) or 0)
#             result['places'] = int(getattr(v, 'places', 5) or 5)
#             result['valeur_neuf'] = float(getattr(v, 'valeur_neuf', 0) or 0)
#             result['valeur_venale'] = float(getattr(v, 'valeur_venale', 0) or 0)
#             result['categorie'] = str(getattr(v, 'categorie', '') or '')
#             result['genre'] = str(getattr(v, 'genre', '') or '')
#             result['energie'] = str(getattr(v, 'energie', '') or '')
#             result['fleet_id'] = v.fleet_id

#         if self._target_fleet_id:
#             result['fleet_id'] = self._target_fleet_id
#             result['fleet_vehicles_before'] = list(getattr(self, '_fleet_vehicles_before', []))
#         return result

#     def _build_donnees_apres(self, type_enum) -> dict:
#         """Snapshot « après » construit depuis les champs du type actif."""
#         result = self._build_donnees_avant()  # repartir de l'état actuel
#         result['prime_totale_ttc'] = self.prime_apres.value()

#         if type_enum == AvenantType.VEHICULE:
#             result['immatriculation'] = self.v_immat.text().strip().upper()
#             result['chassis'] = self.v_chassis.text().strip()
#             result['marque'] = self.v_marque.text().strip()
#             result['modele'] = self.v_modele.text().strip()
#             result['puissance_fiscale'] = self.v_puissance.value()
#             result['places'] = self.v_places.value()
#             result['valeur_neuf'] = self.v_valeur_neuf.value()
#             result['valeur_venale'] = self.v_valeur_venale.value()
#             result['categorie'] = self.v_categorie.text().strip()
#             result['genre'] = self.v_genre.text().strip()
#             result['energie'] = self.v_energie.text().strip()
#             sous_type = self.sous_type_combo.currentData()
#             if sous_type == 'RETRAIT_FLOTTE':
#                 result['fleet_id'] = None
#                 # ✅ Liste des véhicules de la flotte après retrait
#                 changes = getattr(self, '_pending_fleet_changes', None)
#                 if changes:
#                     result['fleet_vehicles_after'] = changes['fleet_vehicles_after']
#                     result['retires'] = changes['retires']
#             elif sous_type == 'AJOUT_FLOTTE':
#                 result['fleet_id'] = self._target_fleet_id
#                 changes = getattr(self, '_pending_fleet_changes', None)
#                 if changes:
#                     result['fleet_vehicles_after'] = changes['fleet_vehicles_after']
#                     result['ajoutes'] = changes['ajoutes']

#         elif type_enum == AvenantType.ASSURE:
#             result['nom'] = self.a_nom.text().strip()
#             result['adresse'] = self.a_adresse.text().strip()
#             result['profession'] = self.a_profession.text().strip()
#             result['conducteur_habituel'] = self.a_conducteur.text().strip()

#         elif type_enum == AvenantType.GARANTIES:
#             garanties = {}
#             for code, cb in self.garantie_checks.items():
#                 if cb.isChecked():
#                     garanties[code] = self.garantie_amounts[code].value()
#             result['garanties'] = garanties

#         elif type_enum == AvenantType.USAGE:
#             result['usage'] = self.u_usage.currentData()
#             result['zone'] = self.u_zone.currentData()

#         elif type_enum == AvenantType.PRIME:
#             result['prime_brute'] = self.p_brute.value()
#             result['reduction'] = self.p_reduction.value()
#             result['prime_nette'] = self.p_nette.value()

#         elif type_enum == AvenantType.DUREE:
#             result['date_suspension'] = str(self.date_suspension.date().toPython())
#             result['date_reprise'] = str(self.date_reprise.date().toPython())

#         elif type_enum == AvenantType.RESILIATION:
#             result['date_resiliation'] = str(self.date_resiliation.date().toPython())

#         elif type_enum == AvenantType.RECTIFICATION:
#             champ = self.r_champ.currentText()
#             result[champ] = self.r_valeur.text().strip()

#         return result

#     # ═══════════════════════════════════════════════════════════════
#     # DRAG
#     # ═══════════════════════════════════════════════════════════════

#     def mousePressEvent(self, event):
#         if event.button() == Qt.LeftButton:
#             self._drag_pos = (
#                 event.globalPosition().toPoint() - self.frameGeometry().topLeft()
#             )
#             event.accept()

#     def mouseMoveEvent(self, event):
#         if event.buttons() == Qt.LeftButton and self._drag_pos:
#             self.move(event.globalPosition().toPoint() - self._drag_pos)
#             event.accept()

#     def mouseReleaseEvent(self, event):
#         self._drag_pos = None


# addons/Automobiles/views/avenant_dialog.py
"""
Dialogue de création d'avenant — Design aligné sur EvaluationsPage.

Gère les 8 types d'avenants CIMA :
  VEHICULE, ASSURE, GARANTIES, USAGE, PRIME, DUREE, RESILIATION, RECTIFICATION

Workflow :
  1. Sélection du contrat + type + sous-type + date d'effet
  2. Modifications conditionnelles selon le type / sous-type
  3. Impact financier (prime avant/après + delta temps réel)
  4. Pièces justificatives à fournir
  5. Création → BROUILLON (pièces auto-générées)

Principes de cette version :
  - AUCUNE écriture en base avant le clic sur « Créer l'avenant ». La composition
    de flotte choisie dans FleetVehiclesManager est seulement mémorisée (mode
    différé) ; AvenantController l'applique à la validation de l'avenant.
  - Les snapshots donnees_avant / donnees_apres ne contiennent que des valeurs
    JSON-compatibles. Les infos du contrat sont isolées sous la clé « contrat »
    pour ne pas être appliquées au véhicule par _apply_vehicle_data().
  - Un champ n'est déclaré « modifié » que si sa valeur diffère de celle
    affichée au préremplissage (baseline).
"""

import logging
from datetime import datetime, date

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
    QLabel, QLineEdit, QComboBox, QDateEdit, QTextEdit,
    QDoubleSpinBox, QSpinBox, QPushButton, QFrame, QGroupBox,
    QGraphicsDropShadowEffect, QScrollArea, QWidget,
    QMessageBox, QCheckBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QStackedWidget,
)
from PySide6.QtCore import Qt, QDate, QSize
from PySide6.QtGui import QColor, QGuiApplication

import qtawesome as qta

from addons.Automobiles.models.avenant_models import AvenantType
from addons.Automobiles.views.fleet_vehicles_manager import FleetVehiclesManager

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════
# CONSTANTES
# ═══════════════════════════════════════════════════════════════════

AVENANT_TYPE_LABELS = {
    AvenantType.VEHICULE:      "1. Modification du véhicule",
    AvenantType.ASSURE:        "2. Modification de l'assuré",
    AvenantType.GARANTIES:     "3. Modification des garanties",
    AvenantType.USAGE:         "4. Modification de l'usage",
    AvenantType.PRIME:         "5. Modification de la prime",
    AvenantType.DUREE:         "6. Durée (prorogation / suspension)",
    AvenantType.RESILIATION:   "7. Résiliation / annulation",
    AvenantType.RECTIFICATION: "8. Rectification",
}

# Sous-types : libellés + ordre métier.
# La liste de référence reste AvenantController.SOUS_TYPES : un code absent d'ici
# est quand même proposé (libellé généré), un code absent du contrôleur est ignoré.
SOUS_TYPE_LABELS = {
    AvenantType.VEHICULE: [
        ("CHANGEMENT_VEHICULE",      "Changement de véhicule"),
        ("CHANGEMENT_IMMAT",         "Changement d'immatriculation"),
        ("CHANGEMENT_PUISSANCE",     "Changement de puissance"),
        ("CHANGEMENT_GENRE",         "Changement de genre"),
        ("CHANGEMENT_CARROSSERIE",   "Changement de carrosserie"),
        ("CHANGEMENT_VALEUR_NEUF",   "Changement de valeur à neuf"),
        ("CHANGEMENT_VALEUR_VENALE", "Changement de valeur vénale"),
        ("RETRAIT_FLOTTE",           "Retrait de véhicule(s) de la flotte"),
        ("AJOUT_FLOTTE",             "Ajout de véhicule(s) à la flotte"),
    ],
    AvenantType.ASSURE: [
        ("CHANGEMENT_NOM",         "Changement de nom"),
        ("CHANGEMENT_ADRESSE",     "Changement d'adresse"),
        ("CHANGEMENT_PROFESSION",  "Changement de profession"),
        ("TRANSFERT_PROPRIETE",    "Transfert de propriété"),
        ("CHANGEMENT_CONDUCTEUR",  "Changement de conducteur habituel"),
        ("AJOUT_JEUNE_CONDUCTEUR", "Ajout d'un jeune conducteur"),
    ],
    AvenantType.GARANTIES: [
        ("AJOUT_GARANTIE",         "Ajout de garantie"),
        ("RETRAIT_GARANTIE",       "Retrait de garantie"),
        ("MODIFICATION_CAPITAUX",  "Modification des capitaux"),
        ("MODIFICATION_FRANCHISE", "Modification des franchises"),
    ],
    AvenantType.USAGE: [
        ("CHANGEMENT_USAGE", "Changement d'usage"),
        ("CHANGEMENT_ZONE",  "Changement de zone"),
    ],
    AvenantType.PRIME: [
        ("AUGMENTATION_PRIME", "Augmentation de prime"),
        ("DIMINUTION_PRIME",   "Diminution de prime"),
        ("REGULARISATION",     "Régularisation"),
        ("RISTOURNE",          "Ristourne"),
    ],
    AvenantType.DUREE: [
        ("PROROGATION", "Prorogation"),
        ("SUSPENSION",  "Suspension"),
        ("REPRISE",     "Reprise après suspension"),
    ],
    AvenantType.RESILIATION: [
        ("NON_PAIEMENT",       "Non-paiement de la prime"),
        ("FAUSSE_DECLARATION", "Fausse déclaration"),
        ("ECHEANCE",           "À l'échéance"),
        ("APRES_SINISTRE",     "Après sinistre"),
        ("APRES_VENTE",        "Après vente du véhicule"),
    ],
    AvenantType.RECTIFICATION: [
        ("ERREUR_NOM",                  "Erreur sur le nom"),
        ("ERREUR_CHASSIS",              "Erreur sur le châssis"),
        ("ERREUR_DATE_MISE_CIRCULATION", "Erreur sur la date de mise en circulation"),
        ("ERREUR_AUTRE",                "Autre erreur"),
    ],
}

# Sous-types qui modifient l'appartenance à une flotte
FLEET_SOUS_TYPES = ("RETRAIT_FLOTTE", "AJOUT_FLOTTE")

# Codes de garanties utilisés par VehicleGuarantee / VehicleGuaranteeOption
GARANTIES_LIST = [
    ("rc",          "RC / RTI"),
    ("dr",          "Défense et Recours"),
    ("vol",         "Vol"),
    ("vb",          "Vol Braquage"),
    ("in_garantie", "Incendie"),
    ("bris",        "Bris de Glaces"),
    ("ar",          "Assistance Réparation"),
    ("dta",         "Dommages Tous Accidents"),
    ("ipt",         "IPT + Conducteur"),
]

# Usages / zones (extraits de l'enum, valeurs utiles au guichet).
# Une valeur inconnue du véhicule est ajoutée dynamiquement à la liste.
USAGES_LIST = [
    ("UV001",  "Promenade / Affaires"),
    ("UV201",  "Transport privé marchandises"),
    ("UV203",  "Véhicule utilitaire"),
    ("UV301",  "Commercial"),
    ("UV304",  "Transport public marchandises"),
    ("UV4B02", "Transport public voyageurs"),
    ("UV701",  "Auto-école"),
    ("UV801",  "Location"),
    ("UV901",  "Engin de chantier"),
]

ZONES_LIST = [
    ("A", "Zone A"),
    ("B", "Zone B"),
    ("C", "Zone C"),
]

# Rectification : (clé du snapshot, libellé). Clés alignées sur celles du
# type ASSURE (« nom », « adresse ») pour éviter deux noms pour un même champ.
RECTIFICATION_CHAMPS = [
    ("immatriculation",       "Immatriculation"),
    ("chassis",               "Châssis"),
    ("marque",                "Marque"),
    ("modele",                "Modèle"),
    ("nom",                   "Nom de l'assuré"),
    ("adresse",               "Adresse de l'assuré"),
    ("date_mise_circulation", "Date de mise en circulation (AAAA-MM-JJ)"),
]

# (clé du snapshot, attribut du widget) — champs du formulaire VEHICULE
VEHICLE_FIELDS = [
    ("immatriculation",   "v_immat"),
    ("chassis",           "v_chassis"),
    ("marque",            "v_marque"),
    ("modele",            "v_modele"),
    ("puissance_fiscale", "v_puissance"),
    ("places",            "v_places"),
    ("valeur_neuf",       "v_valeur_neuf"),
    ("valeur_venale",     "v_valeur_venale"),
    ("categorie",         "v_categorie"),
    ("genre",             "v_genre"),
    ("energie",           "v_energie"),
]
ASSURE_FIELDS = [
    ("nom",                 "a_nom"),
    ("adresse",             "a_adresse"),
    ("profession",          "a_profession"),
    ("conducteur_habituel", "a_conducteur"),
]
PRIME_FIELDS = [
    ("prime_brute", "p_brute"),
    ("reduction",   "p_reduction"),
    ("prime_nette", "p_nette"),
]

PAGE_FLOTTE = "FLOTTE"   # clé de la page « flotte » dans le QStackedWidget


# ═══════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════

def _plain(value) -> str:
    """Valeur texte sérialisable : None → '', Enum → .value, sinon str()."""
    if value is None:
        return ''
    if hasattr(value, 'value'):
        value = value.value
    return str(value)


def _iso(value):
    """date / datetime → 'YYYY-MM-DD…' ; autre → None (datetime est une date)."""
    return value.isoformat() if isinstance(value, date) else None


def _as_date(value):
    """datetime → date ; date → date ; autre → None."""
    if isinstance(value, datetime):
        return value.date()
    return value if isinstance(value, date) else None


def _to_qdate(value):
    d = _as_date(value)
    return QDate(d.year, d.month, d.day) if d else None


def _num(obj, name, cast=float, default=0):
    try:
        return cast(getattr(obj, name, default) or default)
    except (TypeError, ValueError):
        return default


def _fmt_money(value) -> str:
    try:
        return f"{float(value or 0):,.0f}".replace(",", " ") + " FCFA"
    except (TypeError, ValueError):
        return "0 FCFA"


# ═══════════════════════════════════════════════════════════════════
# PROXYS POUR FleetVehiclesManager (mode différé)
# ═══════════════════════════════════════════════════════════════════

class _DeferredFleets:
    """
    Remplace `controller.fleets` pour FleetVehiclesManager.

    Le gestionnaire appelle update_fleet_vehicles() quand l'utilisateur clique
    sur « Enregistrer » : ici on se contente de mémoriser la sélection
    (aucune écriture en base). L'application réelle est faite par
    AvenantController à la validation de l'avenant.
    """

    def __init__(self, on_update):
        self._on_update = on_update

    def update_fleet_vehicles(self, fleet_id, vehicle_ids, user_id=None):
        self._on_update(list(vehicle_ids))
        return True


class _DeferredFleetController:
    """Expose `.vehicles` (lecture) et `.fleets` (différé) comme le gestionnaire l'attend."""

    def __init__(self, vehicles, on_update):
        self.vehicles = vehicles
        self.fleets = _DeferredFleets(on_update)


class _FleetView:
    """
    Vue d'une flotte avec une liste de véhicules « simulée » (sélection en
    attente). Tout autre attribut est délégué à la vraie flotte.
    """

    def __init__(self, fleet, vehicles):
        self._fleet = fleet
        self.vehicles = list(vehicles)

    def __getattr__(self, name):          # appelé seulement si l'attribut manque
        return getattr(self._fleet, name)


# ═══════════════════════════════════════════════════════════════════
# DIALOGUE
# ═══════════════════════════════════════════════════════════════════

class AvenantDialog(QDialog):
    """Dialogue de création d'un avenant."""

    CONTRACTS_LIMIT = 200

    def __init__(self, avenant_controller, contract_controller,
                 user, parent=None, contract_id=None, vehicle_id=None,
                 main_controller=None):
        super().__init__(parent)
        if avenant_controller is None:
            raise ValueError("AvenantDialog : avenant_controller est None.")
        if contract_controller is None:
            raise ValueError("AvenantDialog : contract_controller est None.")

        self.avenant_ctrl = avenant_controller
        self.contract_ctrl = contract_controller
        self.main_ctrl = main_controller      # expose .vehicles / .fleets (FleetVehiclesManager)
        self.user = user
        self._preselected_contract_id = contract_id
        self._preselected_vehicle_id = vehicle_id

        # État du contrat sélectionné (réinitialisé à chaque changement de contrat)
        self._pieces_ref = []
        self._current_contract = None
        self._current_vehicle = None
        self._target_vehicle_id = None
        self._target_fleet_id = None
        self._fleet_vehicles_before = []     # IDs des véhicules de la flotte à l'ouverture
        self._fleet_vehicles_after = []      # IDs après sélection dans le gestionnaire
        self._pending_fleet_changes = None   # dict retires/ajoutes/… ou None
        self._fleet_prime_delta = 0.0
        self._baseline = {}                  # valeurs affichées au préremplissage

        self._loading = False                # True pendant les mises à jour programmatiques
        self._saving = False
        self._drag_pos = None

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumSize(900, 560)
        screen = QGuiApplication.primaryScreen()
        max_h = screen.availableGeometry().height() - 40 if screen else 820
        self.resize(950, min(820, max_h))

        self._setup_ui()
        self._on_type_changed()              # après construction complète de l'UI

        if self._preselected_contract_id:
            self._select_contract(self._preselected_contract_id)

    # ═══════════════════════════════════════════════════════════════
    # UI
    # ═══════════════════════════════════════════════════════════════

    def _setup_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)

        self.card = QFrame()
        self.card.setObjectName("MainCard")
        self.card.setStyleSheet("""
            QFrame#MainCard { background: white; border-radius: 20px; border: none; }
        """)
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(40)
        shadow.setColor(QColor(0, 0, 0, 40))
        shadow.setOffset(0, 10)
        self.card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        card_layout.addWidget(self._build_header())
        card_layout.addWidget(self._build_content(), 1)
        card_layout.addWidget(self._build_footer())

        outer.addWidget(self.card)

    def _build_header(self):
        header = QFrame()
        header.setObjectName("AvenantHeader")
        header.setFixedHeight(75)
        # Sélecteur par objectName : « QFrame { … } » s'appliquerait aussi aux
        # QLabel enfants (QLabel hérite de QFrame) et dessinerait un dégradé par label.
        header.setStyleSheet("""
            QFrame#AvenantHeader {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #8b5cf6, stop:1 #6d28d9);
                border-top-left-radius: 20px;
                border-top-right-radius: 20px;
            }
        """)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(28, 0, 20, 0)
        layout.setSpacing(12)

        icon_lbl = QLabel()
        icon_lbl.setStyleSheet("background: transparent;")
        icon_lbl.setPixmap(
            qta.icon('fa5s.file-signature', color='white').pixmap(QSize(26, 26))
        )
        layout.addWidget(icon_lbl)

        title = QLabel("NOUVEL AVENANT")
        title.setStyleSheet(
            "color: white; font-size: 18px; font-weight: 800; letter-spacing: 1px;"
            "background: transparent;"
        )
        layout.addWidget(title)
        layout.addStretch()

        btn_close = QPushButton("✕")
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.setFixedSize(32, 32)
        btn_close.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.2); color: white;
                border: none; border-radius: 8px;
                font-size: 14px; font-weight: bold;
            }
            QPushButton:hover { background: #ef4444; }
        """)
        btn_close.clicked.connect(self.reject)
        layout.addWidget(btn_close)

        return header

    def _build_content(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea { border: none; background: transparent; }
            QScrollBar:vertical {
                border: none; background: #f1f5f9; width: 8px; border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #cbd5e1; border-radius: 4px; min-height: 20px;
            }
            QScrollBar::handle:vertical:hover { background: #94a3b8; }
        """)

        content = QWidget()
        content.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(20)

        layout.addWidget(self._build_contract_section())
        layout.addWidget(self._build_details_section())
        layout.addWidget(self._build_modifs_section())
        layout.addWidget(self._build_finance_section())
        layout.addWidget(self._build_pieces_section())
        layout.addStretch()

        scroll.setWidget(content)
        return scroll

    # ───────────────────────────────────────────────────────────────
    # Fabriques de widgets
    # ───────────────────────────────────────────────────────────────

    def _money_spin(self, maximum=1_000_000_000, min_height=38):
        spin = QDoubleSpinBox()
        spin.setRange(0, maximum)
        spin.setDecimals(0)
        spin.setSingleStep(1000)
        spin.setGroupSeparatorShown(True)
        spin.setSuffix(" FCFA")
        spin.setStyleSheet(self._field_style())
        spin.setMinimumHeight(min_height)
        return spin

    def _date_edit(self, min_height=38):
        edit = QDateEdit()
        edit.setCalendarPopup(True)
        edit.setDate(QDate.currentDate())
        edit.setStyleSheet(self._field_style())
        edit.setMinimumHeight(min_height)
        return edit

    @staticmethod
    def _fill_combo(combo, items):
        combo.clear()
        for code, label in items:
            combo.addItem(label, code)

    # ───────────────────────────────────────────────────────────────
    # SECTION 1 : Contrat + Type + Sous-type + Date d'effet
    # ───────────────────────────────────────────────────────────────

    def _build_contract_section(self):
        group = QGroupBox("  Informations du contrat")
        group.setStyleSheet(self._group_style())

        form = QFormLayout(group)
        form.setContentsMargins(24, 20, 24, 20)
        form.setSpacing(14)

        self.contract_combo = QComboBox()
        self.contract_combo.setMinimumHeight(40)
        self.contract_combo.setStyleSheet(self._field_style())
        self._load_contracts()
        # Connecté APRÈS le chargement : sinon le 1er addItem déclenche le slot
        # alors que les autres widgets n'existent pas encore.
        self.contract_combo.currentIndexChanged.connect(self._on_contract_changed)
        form.addRow(self._label("Contrat *"), self.contract_combo)

        self.type_combo = QComboBox()
        self.type_combo.setMinimumHeight(40)
        self.type_combo.setStyleSheet(self._field_style())
        for type_enum, label in AVENANT_TYPE_LABELS.items():
            self.type_combo.addItem(label, type_enum)
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        form.addRow(self._label("Type d'avenant *"), self.type_combo)

        self.sous_type_combo = QComboBox()
        self.sous_type_combo.setMinimumHeight(40)
        self.sous_type_combo.setStyleSheet(self._field_style())
        self.sous_type_combo.currentIndexChanged.connect(self._on_sous_type_changed)
        form.addRow(self._label("Sous-type *"), self.sous_type_combo)

        self.date_effet = self._date_edit(min_height=40)
        form.addRow(self._label("Date d'effet *"), self.date_effet)

        # Info cible
        self.lbl_cible = QLabel("—")
        self.lbl_cible.setWordWrap(True)
        self.lbl_cible.setStyleSheet(
            "color: #8b5cf6; font-size: 11px; font-weight: 700;"
        )
        form.addRow(self._label("Cible"), self.lbl_cible)

        self.btn_manage_fleet = QPushButton("  Gérer les véhicules de la flotte")
        self.btn_manage_fleet.setCursor(Qt.PointingHandCursor)
        self.btn_manage_fleet.setIcon(qta.icon('fa5s.truck', color='#8b5cf6'))
        self.btn_manage_fleet.setIconSize(QSize(13, 13))
        self.btn_manage_fleet.setStyleSheet("""
            QPushButton {
                background: #f5f3ff; color: #6d28d9;
                border: 1px solid #ddd6fe; border-radius: 10px;
                padding: 9px 16px; font-size: 12px; font-weight: 700;
                text-align: left;
            }
            QPushButton:hover { background: #ede9fe; }
            QPushButton:disabled {
                background: #f8fafc; color: #cbd5e1;
                border-color: #e2e8f0;
            }
        """)
        self.btn_manage_fleet.setVisible(False)
        self.btn_manage_fleet.clicked.connect(self._open_fleet_manager)
        form.addRow(self._label("Flotte"), self.btn_manage_fleet)

        return group

    # ───────────────────────────────────────────────────────────────
    # SECTION 2 : Motif + champs conditionnels date
    # ───────────────────────────────────────────────────────────────

    def _build_details_section(self):
        group = QGroupBox("  Détails de la modification")
        group.setStyleSheet(self._group_style())

        layout = QVBoxLayout(group)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(10)

        layout.addWidget(self._label("Motif *"))
        self.motif_input = QTextEdit()
        self.motif_input.setPlaceholderText(
            "Décrivez précisément la modification apportée au contrat…"
        )
        self.motif_input.setMinimumHeight(80)
        self.motif_input.setMaximumHeight(120)
        self.motif_input.setStyleSheet(self._field_style())
        layout.addWidget(self.motif_input)

        # ── Dates spécifiques (DUREE / RESILIATION) ──
        self.dates_widget = QWidget()
        dates_layout = QGridLayout(self.dates_widget)
        dates_layout.setContentsMargins(0, 8, 0, 0)
        dates_layout.setSpacing(10)

        self.lbl_date_suspension = self._label("Date de suspension")
        self.date_suspension = self._date_edit()
        self.lbl_date_reprise = self._label("Date de reprise")
        self.date_reprise = self._date_edit()
        self.lbl_date_nouvelle_fin = self._label("Nouvelle date de fin")
        self.date_nouvelle_fin = self._date_edit()
        self.lbl_date_resiliation = self._label("Date de résiliation")
        self.date_resiliation = self._date_edit()

        rows = [
            (self.lbl_date_suspension, self.date_suspension),
            (self.lbl_date_reprise, self.date_reprise),
            (self.lbl_date_nouvelle_fin, self.date_nouvelle_fin),
            (self.lbl_date_resiliation, self.date_resiliation),
        ]
        for r, (lbl, edit) in enumerate(rows):
            dates_layout.addWidget(lbl, r, 0)
            dates_layout.addWidget(edit, r, 1)

        self.dates_widget.setVisible(False)
        layout.addWidget(self.dates_widget)

        return group

    # ───────────────────────────────────────────────────────────────
    # SECTION 3 : Modifications conditionnelles
    # ───────────────────────────────────────────────────────────────

    def _build_modifs_section(self):
        """Contient un QStackedWidget avec une page par type d'avenant."""
        group = QGroupBox("  Modifications à appliquer")
        group.setStyleSheet(self._group_style())

        layout = QVBoxLayout(group)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(10)

        self.modifs_stack = QStackedWidget()
        self.modifs_stack.setStyleSheet("QStackedWidget { background: transparent; }")

        # Les index sont mémorisés à l'ajout : plus de numéros codés en dur.
        self._stack_index = {}

        def add_page(key, widget):
            self._stack_index[key] = self.modifs_stack.addWidget(widget)

        placeholder = QLabel("Sélectionnez un type d'avenant.")
        placeholder.setAlignment(Qt.AlignCenter)
        placeholder.setStyleSheet("color: #94a3b8; padding: 20px;")
        add_page(None, placeholder)

        add_page(AvenantType.VEHICULE,      self._build_modifs_vehicule())
        add_page(AvenantType.ASSURE,        self._build_modifs_assure())
        add_page(AvenantType.GARANTIES,     self._build_modifs_garanties())
        add_page(AvenantType.USAGE,         self._build_modifs_usage())
        add_page(AvenantType.PRIME,         self._build_modifs_prime())
        add_page(AvenantType.DUREE,         self._build_modifs_duree())
        add_page(AvenantType.RESILIATION,   self._build_modifs_resiliation())
        add_page(AvenantType.RECTIFICATION, self._build_modifs_rectification())
        add_page(PAGE_FLOTTE,               self._build_modifs_flotte())

        layout.addWidget(self.modifs_stack)
        return group

    def _build_modifs_vehicule(self):
        w = QWidget()
        form = QGridLayout(w)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(10)

        self.v_immat = QLineEdit()
        self.v_chassis = QLineEdit()
        self.v_marque = QLineEdit()
        self.v_modele = QLineEdit()
        self.v_puissance = QSpinBox()
        self.v_puissance.setRange(0, 50)          # 0 = non renseigné
        self.v_places = QSpinBox()
        self.v_places.setRange(0, 100)
        self.v_valeur_neuf = self._money_spin()
        self.v_valeur_venale = self._money_spin()
        self.v_categorie = QLineEdit()
        self.v_genre = QLineEdit()
        self.v_energie = QLineEdit()

        for field in [self.v_immat, self.v_chassis, self.v_marque, self.v_modele,
                      self.v_puissance, self.v_places,
                      self.v_categorie, self.v_genre, self.v_energie]:
            field.setStyleSheet(self._field_style())
            field.setMinimumHeight(38)

        rows = [
            ("Immatriculation", self.v_immat),
            ("Châssis", self.v_chassis),
            ("Marque", self.v_marque),
            ("Modèle", self.v_modele),
            ("Puissance (CV)", self.v_puissance),
            ("Places", self.v_places),
            ("Valeur à neuf", self.v_valeur_neuf),
            ("Valeur vénale", self.v_valeur_venale),
            ("Catégorie", self.v_categorie),
            ("Genre", self.v_genre),
            ("Énergie", self.v_energie),
        ]
        for r, (text, widget) in enumerate(rows):
            form.addWidget(self._label(text), r, 0)
            form.addWidget(widget, r, 1)

        return w

    def _build_modifs_assure(self):
        w = QWidget()
        form = QGridLayout(w)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(10)

        self.a_nom = QLineEdit()
        self.a_adresse = QLineEdit()
        self.a_profession = QLineEdit()
        self.a_conducteur = QLineEdit()
        self.a_conducteur.setPlaceholderText("Nom du nouveau conducteur habituel")

        for field in [self.a_nom, self.a_adresse, self.a_profession, self.a_conducteur]:
            field.setStyleSheet(self._field_style())
            field.setMinimumHeight(38)

        rows = [
            ("Nouveau nom", self.a_nom),
            ("Nouvelle adresse", self.a_adresse),
            ("Profession", self.a_profession),
            ("Conducteur habituel", self.a_conducteur),
        ]
        for r, (text, widget) in enumerate(rows):
            form.addWidget(self._label(text), r, 0)
            form.addWidget(widget, r, 1)

        return w

    def _build_modifs_garanties(self):
        w = QWidget()
        grid = QGridLayout(w)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(8)

        self.garantie_checks = {}
        self.garantie_amounts = {}

        for i, (code, label) in enumerate(GARANTIES_LIST):
            row = i // 2
            col = (i % 2) * 2

            cb = QCheckBox(label)
            cb.setStyleSheet("font-size: 12px; font-weight: 600; padding: 4px;")
            self.garantie_checks[code] = cb

            amt = self._money_spin(min_height=36)
            amt.setEnabled(False)                       # actif seulement si cochée
            self.garantie_amounts[code] = amt

            cb.toggled.connect(amt.setEnabled)
            cb.toggled.connect(self._on_garanties_changed)
            amt.valueChanged.connect(self._on_garanties_changed)

            grid.addWidget(cb, row, col)
            grid.addWidget(amt, row, col + 1)

        return w

    def _build_modifs_usage(self):
        w = QWidget()
        form = QGridLayout(w)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(10)

        self.u_usage = QComboBox()
        self._fill_combo(self.u_usage, USAGES_LIST)
        self.u_usage.setStyleSheet(self._field_style())
        self.u_usage.setMinimumHeight(38)

        self.u_zone = QComboBox()
        self._fill_combo(self.u_zone, ZONES_LIST)
        self.u_zone.setStyleSheet(self._field_style())
        self.u_zone.setMinimumHeight(38)

        form.addWidget(self._label("Nouvel usage"), 0, 0)
        form.addWidget(self.u_usage, 0, 1)
        form.addWidget(self._label("Nouvelle zone"), 1, 0)
        form.addWidget(self.u_zone, 1, 1)

        return w

    def _build_modifs_prime(self):
        w = QWidget()
        form = QGridLayout(w)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(10)

        self.p_brute = self._money_spin()
        self.p_reduction = QDoubleSpinBox()
        self.p_reduction.setRange(0, 100)
        self.p_reduction.setDecimals(2)
        self.p_reduction.setSuffix(" %")
        self.p_reduction.setStyleSheet(self._field_style())
        self.p_reduction.setMinimumHeight(38)
        self.p_nette = self._money_spin()
        self.p_nette.valueChanged.connect(self._on_p_nette_changed)

        form.addWidget(self._label("Prime brute"), 0, 0)
        form.addWidget(self.p_brute, 0, 1)
        form.addWidget(self._label("Réduction"), 1, 0)
        form.addWidget(self.p_reduction, 1, 1)
        form.addWidget(self._label("Prime nette"), 2, 0)
        form.addWidget(self.p_nette, 2, 1)

        return w

    def _info_page(self, text):
        w = QWidget()
        lbl = QLabel(text)
        lbl.setWordWrap(True)
        lbl.setStyleSheet("color: #64748b; font-style: italic; padding: 10px;")
        layout = QVBoxLayout(w)
        layout.addWidget(lbl)
        layout.addStretch()
        return w

    def _build_modifs_duree(self):
        return self._info_page(
            "Renseignez les dates dans la section « Détails de la modification »."
        )

    def _build_modifs_resiliation(self):
        return self._info_page(
            "Renseignez la date de résiliation dans la section "
            "« Détails de la modification »."
        )

    def _build_modifs_rectification(self):
        w = QWidget()
        form = QGridLayout(w)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(10)

        self.r_champ = QComboBox()
        self._fill_combo(self.r_champ, RECTIFICATION_CHAMPS)
        self.r_champ.setStyleSheet(self._field_style())
        self.r_champ.setMinimumHeight(38)

        self.r_valeur = QLineEdit()
        self.r_valeur.setStyleSheet(self._field_style())
        self.r_valeur.setMinimumHeight(38)

        form.addWidget(self._label("Champ à corriger"), 0, 0)
        form.addWidget(self.r_champ, 0, 1)
        form.addWidget(self._label("Nouvelle valeur"), 1, 0)
        form.addWidget(self.r_valeur, 1, 1)

        return w

    def _build_modifs_flotte(self):
        """Page affichée pour RETRAIT_FLOTTE / AJOUT_FLOTTE (remplace le formulaire véhicule)."""
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.lbl_fleet_hint = QLabel("")
        self.lbl_fleet_hint.setWordWrap(True)
        self.lbl_fleet_hint.setStyleSheet("color: #64748b; font-style: italic; padding: 6px 0;")
        layout.addWidget(self.lbl_fleet_hint)

        self.lbl_fleet_summary = QLabel("")
        self.lbl_fleet_summary.setWordWrap(True)
        self.lbl_fleet_summary.setStyleSheet(
            "color: #6d28d9; font-size: 12px; font-weight: 700; padding: 6px 0;"
        )
        layout.addWidget(self.lbl_fleet_summary)
        layout.addStretch()
        return w

    # ───────────────────────────────────────────────────────────────
    # SECTION 4 : Impact financier
    # ───────────────────────────────────────────────────────────────

    def _build_finance_section(self):
        group = QGroupBox("  Impact financier")
        group.setStyleSheet(self._group_style())

        grid = QGridLayout(group)
        grid.setContentsMargins(24, 20, 24, 20)
        grid.setSpacing(16)

        grid.addWidget(self._label("Prime avant"), 0, 0)
        grid.addWidget(self._label("Prime après (estimation modifiable)"), 0, 1)
        grid.addWidget(self._label("Delta"), 0, 2)

        self.prime_avant = self._money_spin(maximum=100_000_000_000, min_height=42)
        self.prime_avant.valueChanged.connect(self._on_primes_changed)
        grid.addWidget(self.prime_avant, 1, 0)

        self.prime_apres = self._money_spin(maximum=100_000_000_000, min_height=42)
        self.prime_apres.valueChanged.connect(self._on_primes_changed)
        grid.addWidget(self.prime_apres, 1, 1)

        self.delta_label = QLabel("—")
        self.delta_label.setAlignment(Qt.AlignCenter)
        self.delta_label.setMinimumHeight(42)
        self.delta_label.setStyleSheet(self._delta_style("neutral"))
        grid.addWidget(self.delta_label, 1, 2)

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(2, 1)

        return group

    # ───────────────────────────────────────────────────────────────
    # SECTION 5 : Pièces
    # ───────────────────────────────────────────────────────────────

    def _build_pieces_section(self):
        group = QGroupBox("  Pièces justificatives à fournir")
        group.setStyleSheet(self._group_style())

        layout = QVBoxLayout(group)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(10)

        self.lbl_pieces_hint = QLabel(
            "Les pièces obligatoires seront créées automatiquement à l'enregistrement."
        )
        self.lbl_pieces_hint.setStyleSheet(
            "color: #64748b; font-size: 11px; font-style: italic;"
        )
        layout.addWidget(self.lbl_pieces_hint)

        self.table_pieces = QTableWidget()
        self.table_pieces.setColumnCount(2)
        self.table_pieces.setHorizontalHeaderLabels(["Pièce", "Obligatoire"])
        self.table_pieces.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.Stretch
        )
        self.table_pieces.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeToContents
        )
        self.table_pieces.verticalHeader().setVisible(False)
        self.table_pieces.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_pieces.setMinimumHeight(140)
        self.table_pieces.setStyleSheet("""
            QTableWidget {
                background: #f8fafc; border: 1px solid #e2e8f0;
                border-radius: 8px; font-size: 12px;
            }
            QHeaderView::section {
                background: #f5f3ff; padding: 6px 8px;
                font-weight: 600; font-size: 11px;
                color: #475569; border: none;
            }
        """)
        layout.addWidget(self.table_pieces)

        return group

    # ───────────────────────────────────────────────────────────────
    # FOOTER
    # ───────────────────────────────────────────────────────────────

    def _build_footer(self):
        footer = QFrame()
        footer.setObjectName("AvenantFooter")
        footer.setFixedHeight(80)
        footer.setStyleSheet("""
            QFrame#AvenantFooter {
                background: #f8fafc; border-top: 1px solid #e2e8f0;
                border-bottom-left-radius: 20px;
                border-bottom-right-radius: 20px;
            }
        """)
        layout = QHBoxLayout(footer)
        layout.setContentsMargins(28, 0, 28, 0)
        layout.setSpacing(12)
        layout.addStretch()

        btn_cancel = QPushButton("  Annuler")
        btn_cancel.setCursor(Qt.PointingHandCursor)
        btn_cancel.setFixedHeight(42)
        btn_cancel.setIcon(qta.icon('fa5s.times', color='#64748b'))
        btn_cancel.setIconSize(QSize(12, 12))
        btn_cancel.setStyleSheet("""
            QPushButton {
                background: white; border: 1px solid #e2e8f0;
                border-radius: 10px; padding: 8px 20px;
                font-size: 13px; font-weight: 600; color: #64748b;
                text-align: left;
            }
            QPushButton:hover {
                background: #f1f5f9; border-color: #cbd5e1; color: #0f172a;
            }
        """)
        btn_cancel.clicked.connect(self.reject)
        layout.addWidget(btn_cancel)

        self.btn_save = QPushButton("  Créer l'avenant")
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.setFixedHeight(42)
        self.btn_save.setIcon(qta.icon('fa5s.check', color='white'))
        self.btn_save.setIconSize(QSize(13, 13))
        self.btn_save.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #8b5cf6, stop:1 #6d28d9);
                color: white; border: none; border-radius: 10px;
                padding: 8px 24px; font-size: 13px; font-weight: 700;
                text-align: left;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #7c3aed, stop:1 #5b21b6);
            }
            QPushButton:disabled { background: #cbd5e1; }
        """)
        self.btn_save.clicked.connect(self._save)
        layout.addWidget(self.btn_save)

        return footer

    # ═══════════════════════════════════════════════════════════════
    # STYLES
    # ═══════════════════════════════════════════════════════════════

    def _group_style(self):
        return """
            QGroupBox {
                font-size: 13px; font-weight: 800; color: #8b5cf6;
                border: 2px solid #e2e8f0; border-radius: 14px;
                margin-top: 12px; padding-top: 12px; background: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin; left: 18px; padding: 0 10px;
            }
        """

    def _field_style(self):
        return """
            QComboBox, QLineEdit, QDateEdit, QDoubleSpinBox, QSpinBox, QTextEdit {
                background: #f8fafc; border: 2px solid #e2e8f0;
                border-radius: 10px; padding: 9px 12px;
                font-size: 13px; color: #1e293b;
            }
            QComboBox:hover, QLineEdit:hover, QDateEdit:hover,
            QDoubleSpinBox:hover, QSpinBox:hover, QTextEdit:hover {
                border-color: #cbd5e1;
            }
            QComboBox:focus, QLineEdit:focus, QDateEdit:focus,
            QDoubleSpinBox:focus, QSpinBox:focus, QTextEdit:focus {
                border-color: #8b5cf6; background: white;
            }
            QComboBox:disabled, QDoubleSpinBox:disabled {
                background: #f1f5f9; color: #94a3b8;
            }
        """

    def _label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(
            "color: #475569; font-size: 12px; font-weight: 700;"
            "background: transparent;"
        )
        return lbl

    def _delta_style(self, kind: str) -> str:
        # Point de vue assureur : hausse de prime = rouge (à payer), baisse = vert.
        if kind == "positive":
            bg, border, color = "#fef2f2", "#fecaca", "#dc2626"
        elif kind == "negative":
            bg, border, color = "#f0fdf4", "#bbf7d0", "#16a34a"
        else:
            bg, border, color = "#f8fafc", "#e2e8f0", "#64748b"
        return f"""
            QLabel {{
                background: {bg}; border: 2px solid {border};
                border-radius: 10px; padding: 9px 12px;
                font-size: 14px; font-weight: 800; color: {color};
            }}
        """

    # ═══════════════════════════════════════════════════════════════
    # ACCÈS AUX DONNÉES (lecture seule — la vue n'écrit jamais en base)
    # ═══════════════════════════════════════════════════════════════

    def _db(self):
        return getattr(self.contract_ctrl, 'db', None)

    def _get_vehicle(self, vehicle_id):
        db = self._db()
        if db is None or not vehicle_id:
            return None
        try:
            from addons.Automobiles.models.automobile_models import Vehicle
            return db.query(Vehicle).filter_by(id=vehicle_id).first()
        except Exception:
            logger.exception("Chargement du véhicule %s impossible", vehicle_id)
            return None

    def _get_vehicles(self, vehicle_ids):
        db = self._db()
        ids = list(vehicle_ids or [])
        if db is None or not ids:
            return []
        try:
            from addons.Automobiles.models.automobile_models import Vehicle
            return db.query(Vehicle).filter(Vehicle.id.in_(ids)).all()
        except Exception:
            logger.exception("Chargement des véhicules %s impossible", ids)
            return []

    def _get_fleet(self, fleet_id):
        db = self._db()
        if db is None or not fleet_id:
            return None
        try:
            from addons.Automobiles.models.flottes_models import Fleet
            return db.query(Fleet).filter_by(id=fleet_id).first()
        except Exception:
            logger.exception("Chargement de la flotte %s impossible", fleet_id)
            return None

    def _fetch_contract(self, contract_id):
        for name in ('get_contract_by_id', 'get_contract'):
            getter = getattr(self.contract_ctrl, name, None)
            if getter is None:
                continue
            try:
                return getter(contract_id)
            except Exception:
                logger.exception("%s(%s) a échoué", name, contract_id)
                return None
        logger.error("Aucune méthode de lecture de contrat sur le contrôleur")
        return None

    @staticmethod
    def _sum_pttc(vehicles) -> float:
        return sum(_num(v, 'pttc') for v in vehicles)

    # ═══════════════════════════════════════════════════════════════
    # LECTURE / ÉCRITURE GÉNÉRIQUE DES WIDGETS
    # ═══════════════════════════════════════════════════════════════

    @staticmethod
    def _read(widget):
        if isinstance(widget, QLineEdit):
            return widget.text().strip()
        if isinstance(widget, (QSpinBox, QDoubleSpinBox)):
            return widget.value()
        if isinstance(widget, QComboBox):
            return widget.currentData()
        if isinstance(widget, QCheckBox):
            return widget.isChecked()
        return None

    @staticmethod
    def _write(widget, value):
        if isinstance(widget, QLineEdit):
            widget.setText('' if value is None else str(value))
        elif isinstance(widget, (QSpinBox, QDoubleSpinBox)):
            cast = int if isinstance(widget, QSpinBox) else float
            try:
                widget.setValue(cast(value or 0))
            except (TypeError, ValueError):
                widget.setValue(0)
        elif isinstance(widget, QComboBox):
            has_value = value not in (None, '')
            idx = widget.findData(value) if has_value else -1
            if idx < 0 and has_value:
                # Valeur inconnue de la liste : on l'ajoute pour ne pas afficher
                # (et donc enregistrer) un autre choix que la valeur réelle.
                widget.addItem(f"{value} (actuel)", value)
                idx = widget.count() - 1
            widget.setCurrentIndex(idx if idx >= 0 else 0)
        elif isinstance(widget, QCheckBox):
            widget.setChecked(bool(value))

    @staticmethod
    def _norm(key, value):
        """Normalisation appliquée de la même façon à la baseline et à la saisie."""
        if key == 'immatriculation' and isinstance(value, str):
            return value.strip().upper()
        return value

    def _current_garanties(self) -> dict:
        return {
            code: (float(self.garantie_amounts[code].value())
                   if self.garantie_checks[code].isChecked() else 0.0)
            for code, _label in GARANTIES_LIST
        }

    def _current_options(self) -> dict:
        return {code: self.garantie_checks[code].isChecked()
                for code, _label in GARANTIES_LIST}

    # ═══════════════════════════════════════════════════════════════
    # CONTRATS
    # ═══════════════════════════════════════════════════════════════

    def _load_contracts(self):
        self.contract_combo.addItem("— Sélectionner un contrat —", None)
        try:
            contracts = self.contract_ctrl.get_all_contracts(
                limit=self.CONTRACTS_LIMIT, with_relations=True
            )
        except Exception:
            logger.exception("Chargement des contrats impossible")
            return
        for c in contracts:
            self._add_contract_item(c)

    def _add_contract_item(self, contract):
        owner = getattr(contract, 'owner', None)
        owner_name = getattr(owner, 'nom', None) or '-'
        self.contract_combo.addItem(
            f"{contract.numero_police} — {owner_name}", contract.id
        )

    def _select_contract(self, contract_id):
        """Sélectionne un contrat, en l'ajoutant à la liste s'il dépasse la limite de chargement."""
        idx = self.contract_combo.findData(contract_id)
        if idx < 0:
            contract = self._fetch_contract(contract_id)
            if contract is None:
                QMessageBox.warning(
                    self, "Contrat introuvable",
                    f"Le contrat présélectionné (ID {contract_id}) est introuvable."
                )
                return
            self._add_contract_item(contract)
            idx = self.contract_combo.findData(contract_id)
        if idx >= 0:
            self.contract_combo.setCurrentIndex(idx)

    def _on_contract_changed(self, *_):
        contract_id = self.contract_combo.currentData()

        self._loading = True            # coupe les recalculs pendant la mise à jour
        try:
            self._reset_contract_state()
            if contract_id:
                self._load_contract_state(contract_id)
        finally:
            self._loading = False

        self._refresh_conditional_ui()
        self._set_prime_apres(self.prime_avant.value())
        self._recalc_prime_apres()

    def _reset_contract_state(self):
        """Remet à zéro TOUT l'état lié au contrat (plus de valeurs périmées)."""
        self._current_contract = None
        self._current_vehicle = None
        self._target_vehicle_id = None
        self._target_fleet_id = None
        self._fleet_vehicles_before = []
        self._fleet_vehicles_after = []
        self._pending_fleet_changes = None
        self._fleet_prime_delta = 0.0

        self.lbl_cible.setText("—")
        self.prime_avant.setValue(0)
        self.prime_apres.setValue(0)
        self._clear_widgets()
        self._snapshot_baseline()
        self._refresh_fleet_summary()

    def _clear_widgets(self):
        for _key, wname in VEHICLE_FIELDS + ASSURE_FIELDS + PRIME_FIELDS:
            self._write(getattr(self, wname), None)
        self._fill_combo(self.u_usage, USAGES_LIST)     # retire les valeurs « (actuel) »
        self._fill_combo(self.u_zone, ZONES_LIST)
        for code, _label in GARANTIES_LIST:
            self.garantie_checks[code].setChecked(False)
            self.garantie_amounts[code].setValue(0)
        self.r_valeur.clear()

    def _load_contract_state(self, contract_id):
        contract = self._fetch_contract(contract_id)
        if not contract:
            self.lbl_cible.setText("⚠️ Contrat introuvable")
            return
        self._current_contract = contract

        # 1. Cible (véhicule / flotte) — résolue AVANT tout usage
        self._target_vehicle_id = getattr(contract, 'vehicle_id', None)
        self._target_fleet_id = getattr(contract, 'fleet_id', None)
        pre = self._preselected_vehicle_id
        # Même règle que AvenantController._validate_cible : le véhicule
        # présélectionné ne remplace pas celui d'un autre contrat.
        if pre and self._target_vehicle_id in (None, pre):
            self._target_vehicle_id = pre

        self._current_vehicle = (
            self._get_vehicle(self._target_vehicle_id)
            if self._target_vehicle_id else None
        )

        # 2. État initial de la flotte (capturé une seule fois par contrat)
        if self._target_fleet_id:
            fleet = self._get_fleet(self._target_fleet_id)
            ids = [v.id for v in (getattr(fleet, 'vehicles', None) or [])] if fleet else []
            self._fleet_vehicles_before = ids
            self._fleet_vehicles_after = list(ids)

        self._refresh_cible_label()

        # 3. Primes
        prime = _num(contract, 'prime_totale_ttc')
        self.prime_avant.setValue(prime)
        self.prime_apres.setValue(prime)

        # 4. Dates par défaut + préremplissage de TOUS les formulaires
        self._set_default_dates(contract)
        self._prefill_all_widgets()
        self._snapshot_baseline()
        self._refresh_fleet_summary()

    def _set_default_dates(self, contract):
        """Date d'effet = aujourd'hui, ramenée dans la période du contrat."""
        d_debut = _as_date(getattr(contract, 'date_debut', None))
        d_fin = _as_date(getattr(contract, 'date_fin', None))
        effet = date.today()
        if d_debut and effet < d_debut:
            effet = d_debut
        if d_fin and effet > d_fin:
            effet = d_fin

        q_effet = _to_qdate(effet)
        self.date_effet.setDate(q_effet)
        self.date_suspension.setDate(q_effet)
        self.date_reprise.setDate(q_effet.addMonths(1))
        self.date_resiliation.setDate(q_effet)
        self.date_nouvelle_fin.setDate(_to_qdate(d_fin) or q_effet.addYears(1))

    def _prefill_all_widgets(self):
        """Préremplit tous les formulaires (indépendamment du type affiché)."""
        v = self._current_vehicle
        c = self._current_contract

        if v is not None:
            for key, wname in VEHICLE_FIELDS:
                widget = getattr(self, wname)
                raw = getattr(v, key, None)
                self._write(widget, _plain(raw) if isinstance(widget, QLineEdit) else raw)

            self._write(self.u_usage, _plain(getattr(v, 'usage', None)))
            self._write(self.u_zone, _plain(getattr(v, 'zone', None)))

            for key, wname in PRIME_FIELDS:
                self._write(getattr(self, wname), getattr(v, key, None))

            self._write(self.a_conducteur, _plain(getattr(v, 'conducteur_habituel', None)))

            g = getattr(v, 'guarantees', None)
            opts = getattr(v, 'guarantee_options', None)
            for code, _label in GARANTIES_LIST:
                amount = _num(g, code) if g is not None else 0.0
                checked = (bool(getattr(opts, code, False)) if opts is not None
                           else amount > 0)
                self.garantie_amounts[code].setValue(amount)
                self.garantie_checks[code].setChecked(checked)

        owner = getattr(c, 'owner', None) if c is not None else None
        if owner is not None:           # indépendant du véhicule (contrats flotte inclus)
            assure = dict(ASSURE_FIELDS)
            for key in ('nom', 'adresse', 'profession'):
                self._write(getattr(self, assure[key]), _plain(getattr(owner, key, None)))

    def _snapshot_baseline(self):
        """Mémorise ce que l'utilisateur voit juste après préremplissage."""
        base = {}
        for key, wname in VEHICLE_FIELDS + ASSURE_FIELDS + PRIME_FIELDS:
            base[key] = self._norm(key, self._read(getattr(self, wname)))
        base['usage'] = self._read(self.u_usage)
        base['zone'] = self._read(self.u_zone)
        base['garanties'] = self._current_garanties()
        base['guarantee_options'] = self._current_options()
        self._baseline = base

    def _refresh_cible_label(self):
        v = self._current_vehicle
        if self._target_vehicle_id:
            if v is not None:
                immat = _plain(getattr(v, 'immatriculation', None)) or '—'
                self.lbl_cible.setText(f"{immat} — {_fmt_money(getattr(v, 'pttc', 0))}")
            else:
                self.lbl_cible.setText(f"Véhicule ID {self._target_vehicle_id}")
        elif self._target_fleet_id:
            fleet = self._get_fleet(self._target_fleet_id)
            if fleet is None:
                self.lbl_cible.setText(f"Flotte ID {self._target_fleet_id}")
                return
            label = getattr(fleet, 'code_flotte', None) or getattr(fleet, 'nom_flotte', '')
            text = (f"Flotte {label} — {len(self._fleet_vehicles_before)} véhicule(s) — "
                    f"PTTC {_fmt_money(getattr(fleet, 'total_pttc', 0))}")
            if self._pending_fleet_changes:
                text += f"  →  {len(self._fleet_vehicles_after)} véhicule(s) après avenant"
            self.lbl_cible.setText(text)
        elif self._current_contract is not None:
            self.lbl_cible.setText("⚠️ Aucun véhicule ni flotte associé")
        else:
            self.lbl_cible.setText("—")

    # ═══════════════════════════════════════════════════════════════
    # TYPE / SOUS-TYPE
    # ═══════════════════════════════════════════════════════════════

    def _sous_types_for(self, type_enum):
        """[(code, libellé)] dans l'ordre métier, filtré par AvenantController.SOUS_TYPES."""
        if not type_enum:
            return []
        allowed = set(getattr(self.avenant_ctrl, 'SOUS_TYPES', {}).get(type_enum, set()))
        known = SOUS_TYPE_LABELS.get(type_enum, [])
        items = [(c, l) for c, l in known if not allowed or c in allowed]
        known_codes = {c for c, _ in known}
        for code in sorted(allowed - known_codes):      # code inconnu de la vue
            items.append((code, code.replace('_', ' ').capitalize()))
        return items

    def _on_type_changed(self, *_):
        type_enum = self.type_combo.currentData()

        self.sous_type_combo.blockSignals(True)
        self._fill_combo(self.sous_type_combo, self._sous_types_for(type_enum))
        self.sous_type_combo.blockSignals(False)

        self._load_pieces_ref(type_enum)
        self._after_selection_changed()

    def _on_sous_type_changed(self, *_):
        self._after_selection_changed()

    def _after_selection_changed(self):
        self._refresh_conditional_ui()
        if self._loading:
            return
        self._set_prime_apres(self.prime_avant.value())     # repart de « avant »
        self._recalc_prime_apres()

    def _refresh_conditional_ui(self):
        """Page des modifications, dates conditionnelles, bouton flotte."""
        type_enum = self.type_combo.currentData()
        sous_type = self.sous_type_combo.currentData()
        is_fleet_op = (type_enum == AvenantType.VEHICULE
                       and sous_type in FLEET_SOUS_TYPES)

        page_key = PAGE_FLOTTE if is_fleet_op else type_enum
        self.modifs_stack.setCurrentIndex(self._stack_index.get(page_key, 0))

        self.btn_manage_fleet.setVisible(is_fleet_op and bool(self._target_fleet_id))
        if is_fleet_op:
            self._refresh_fleet_hint(sous_type)

        is_duree = type_enum == AvenantType.DUREE
        flags = [
            (self.lbl_date_suspension, self.date_suspension,
             is_duree and sous_type == 'SUSPENSION'),
            (self.lbl_date_reprise, self.date_reprise,
             is_duree and sous_type in ('SUSPENSION', 'REPRISE')),
            (self.lbl_date_nouvelle_fin, self.date_nouvelle_fin,
             is_duree and sous_type == 'PROROGATION'),
            (self.lbl_date_resiliation, self.date_resiliation,
             type_enum == AvenantType.RESILIATION),
        ]
        for lbl, edit, visible in flags:
            lbl.setVisible(visible)
            edit.setVisible(visible)
        self.dates_widget.setVisible(any(f[2] for f in flags))

    def _refresh_fleet_hint(self, sous_type):
        verb = "retirer" if sous_type == 'RETRAIT_FLOTTE' else "ajouter"
        if self._target_fleet_id:
            text = (f"Cliquez sur « Gérer les véhicules de la flotte » (section "
                    f"« Informations du contrat ») pour {verb} des véhicules. "
                    f"Rien n'est appliqué à la flotte avant la validation de l'avenant.")
        elif sous_type == 'AJOUT_FLOTTE':
            text = "Ce contrat n'est associé à aucune flotte : l'ajout n'est pas possible."
        elif self._target_vehicle_id:
            text = "Ce contrat n'est rattaché à aucune flotte : l'opération portera sur le véhicule ciblé."
        else:
            text = "Sélectionnez d'abord un contrat."
        self.lbl_fleet_hint.setText(text)

    def _load_pieces_ref(self, type_enum):
        self.table_pieces.setRowCount(0)
        self._pieces_ref = []
        if not type_enum:
            return
        try:
            self._pieces_ref = self.avenant_ctrl.get_pieces_ref_for_type(type_enum)
        except Exception:
            logger.exception("Chargement des pièces de référence impossible")
            self._pieces_ref = []
        self.table_pieces.setRowCount(len(self._pieces_ref))
        for i, p in enumerate(self._pieces_ref):
            self.table_pieces.setItem(
                i, 0, QTableWidgetItem(f"  {p.get('libelle') or p.get('code_piece')}")
            )
            ob = QTableWidgetItem("Oui" if p.get('obligatoire') else "Non")
            ob.setTextAlignment(Qt.AlignCenter)
            ob.setForeground(QColor("#dc2626" if p.get('obligatoire') else "#94a3b8"))
            self.table_pieces.setItem(i, 1, ob)

    # ═══════════════════════════════════════════════════════════════
    # PRIMES
    # ═══════════════════════════════════════════════════════════════

    def _on_primes_changed(self, *_):
        self._update_delta()

    def _on_garanties_changed(self, *_):
        self._recalc_prime_apres()

    def _on_p_nette_changed(self, *_):
        self._recalc_prime_apres()

    def _set_prime_apres(self, value):
        self.prime_apres.blockSignals(True)
        self.prime_apres.setValue(value)
        self.prime_apres.blockSignals(False)
        self._update_delta()

    def _update_delta(self):
        delta = self.prime_apres.value() - self.prime_avant.value()
        if delta > 0:
            self.delta_label.setText(f"+ {delta:,.0f} FCFA".replace(",", " "))
            self.delta_label.setStyleSheet(self._delta_style("positive"))
        elif delta < 0:
            self.delta_label.setText(f"− {abs(delta):,.0f} FCFA".replace(",", " "))
            self.delta_label.setStyleSheet(self._delta_style("negative"))
        else:
            self.delta_label.setText("—")
            self.delta_label.setStyleSheet(self._delta_style("neutral"))

    def _recalc_prime_apres(self):
        """
        Estimation de la prime après = prime avant + variation constatée.

        La variation (et non la valeur absolue) évite de compter deux fois
        l'existant : delta = 0 tant que l'utilisateur n'a rien changé.
          - PRIME     : variation de la prime nette saisie
          - GARANTIES : variation de la somme des montants cochés
          - FLOTTE    : PTTC des véhicules ajoutés − PTTC des véhicules retirés
        Les autres types : saisie manuelle de « Prime après ».
        """
        if self._loading:
            return
        type_enum = self.type_combo.currentData()
        sous_type = self.sous_type_combo.currentData()
        has_vehicle = self._current_vehicle is not None
        delta = None

        if has_vehicle and type_enum == AvenantType.PRIME:
            delta = self.p_nette.value() - (self._baseline.get('prime_nette') or 0.0)
        elif has_vehicle and type_enum == AvenantType.GARANTIES:
            delta = (sum(self._current_garanties().values())
                     - sum((self._baseline.get('garanties') or {}).values()))
        elif type_enum == AvenantType.VEHICULE and sous_type in FLEET_SOUS_TYPES:
            delta = self._fleet_prime_delta

        if delta is not None:
            self._set_prime_apres(max(0.0, self.prime_avant.value() + delta))

    # ═══════════════════════════════════════════════════════════════
    # FLOTTE (mode différé : aucune écriture avant la création de l'avenant)
    # ═══════════════════════════════════════════════════════════════

    def _resolve_vehicles_controller(self):
        """Premier contrôleur qui expose `.vehicles.get_vehicles_by_owner_id`."""
        for ctrl in (self.main_ctrl, self.contract_ctrl):
            vehicles = getattr(ctrl, 'vehicles', None)
            if vehicles is not None and hasattr(vehicles, 'get_vehicles_by_owner_id'):
                return vehicles
        return None

    def _open_fleet_manager(self):
        """Ouvre FleetVehiclesManager en mode différé et mémorise la sélection."""
        if not self._target_fleet_id:
            QMessageBox.warning(self, "Erreur", "Aucune flotte associée au contrat.")
            return

        fleet = self._get_fleet(self._target_fleet_id)
        if fleet is None:
            QMessageBox.critical(self, "Erreur", "Flotte introuvable.")
            return

        vehicles_ctrl = self._resolve_vehicles_controller()
        if vehicles_ctrl is None:
            QMessageBox.critical(
                self, "Erreur",
                "Le contrôleur des véhicules est indisponible "
                "(main_controller attendu avec l'attribut « vehicles »)."
            )
            return

        # Rouvrir le gestionnaire affiche la sélection en attente, pas l'état en base.
        if self._pending_fleet_changes:
            current_vehicles = self._get_vehicles(self._fleet_vehicles_after)
        else:
            current_vehicles = list(getattr(fleet, 'vehicles', None) or [])

        proxy = _DeferredFleetController(vehicles_ctrl, self._on_fleet_selection_saved)
        manager = FleetVehiclesManager(
            controller=proxy,
            fleet=_FleetView(fleet, current_vehicles),
            parent=self,
        )
        if manager.exec():                 # accepté = « Enregistrer » cliqué
            self._apply_fleet_selection()

    def _on_fleet_selection_saved(self, vehicle_ids):
        """Appelé par le gestionnaire à l'enregistrement : mémorise seulement."""
        self._fleet_vehicles_after = [int(i) for i in vehicle_ids]

    def _apply_fleet_selection(self):
        """Compare avant/après (l'« avant » n'est capturé qu'une fois par contrat)."""
        before = set(self._fleet_vehicles_before)
        after = set(self._fleet_vehicles_after)
        retires = sorted(before - after)
        ajoutes = sorted(after - before)

        if not retires and not ajoutes:
            self._pending_fleet_changes = None
            self._fleet_prime_delta = 0.0
        else:
            self._pending_fleet_changes = {
                'retires': retires,
                'ajoutes': ajoutes,
                'fleet_id': self._target_fleet_id,
                'fleet_vehicles_after': sorted(after),
            }
            self._fleet_prime_delta = (
                self._sum_pttc(self._get_vehicles(ajoutes))
                - self._sum_pttc(self._get_vehicles(retires))
            )

        self._refresh_cible_label()
        self._refresh_fleet_summary()
        self._recalc_prime_apres()

    def _refresh_fleet_summary(self):
        ch = self._pending_fleet_changes
        if not ch:
            self.lbl_fleet_summary.setText("Aucune modification de la composition pour l'instant.")
            return
        sign = "+" if self._fleet_prime_delta >= 0 else "−"
        self.lbl_fleet_summary.setText(
            f"Composition modifiée : {len(ch['retires'])} retrait(s), "
            f"{len(ch['ajoutes'])} ajout(s) — {len(ch['fleet_vehicles_after'])} "
            f"véhicule(s) après avenant. Impact estimé sur la prime : "
            f"{sign} {_fmt_money(abs(self._fleet_prime_delta))}"
        )

    # ═══════════════════════════════════════════════════════════════
    # SNAPSHOTS donnees_avant / donnees_apres
    # ═══════════════════════════════════════════════════════════════

    def _build_donnees_avant(self) -> dict:
        """
        Snapshot « avant ».
        - Clés de premier niveau = celles que AvenantController._apply_vehicle_data
          sait appliquer au véhicule (et restaurer à l'annulation).
        - Infos du contrat isolées sous « contrat » (jamais appliquées au véhicule).
        """
        result = {}
        c = self._current_contract
        if c is not None:
            contrat = {'prime_totale_ttc': _num(c, 'prime_totale_ttc')}
            for key in ('date_debut', 'date_fin'):
                iso = _iso(getattr(c, key, None))
                if iso:
                    contrat[key] = iso
            statut = getattr(c, 'statut', None)
            if statut is not None:
                contrat['statut'] = _plain(statut)
            result['contrat'] = contrat

            owner = getattr(c, 'owner', None)
            if owner is not None:
                for key in ('nom', 'adresse', 'profession'):
                    result[key] = _plain(getattr(owner, key, None))

        v = self._current_vehicle
        if v is not None:
            for key, wname in VEHICLE_FIELDS:
                widget = getattr(self, wname)
                if isinstance(widget, QSpinBox):
                    result[key] = _num(v, key, int)
                elif isinstance(widget, QDoubleSpinBox):
                    result[key] = _num(v, key, float)
                else:
                    result[key] = _plain(getattr(v, key, None))
            result['usage'] = _plain(getattr(v, 'usage', None))
            result['zone'] = _plain(getattr(v, 'zone', None))
            for key, _w in PRIME_FIELDS:
                result[key] = _num(v, key)
            result['garanties'] = dict(self._baseline.get('garanties') or {})
            result['guarantee_options'] = dict(self._baseline.get('guarantee_options') or {})
            iso_fin = _iso(getattr(v, 'date_fin', None))
            if iso_fin:
                result['date_fin'] = iso_fin
            result['fleet_id'] = getattr(v, 'fleet_id', None)

        if self._target_fleet_id:
            result['fleet_id'] = self._target_fleet_id
            result['fleet_vehicles_before'] = list(self._fleet_vehicles_before)
        return result

    def _build_donnees_apres(self, type_enum, sous_type):
        """
        Snapshot « après » + liste des champs réellement modifiés.

        Part de « avant » et ne remplace une clé que si la valeur saisie diffère
        de la baseline : plus de faux « champs modifiés » dus aux valeurs par
        défaut des widgets, à la casse ou aux bornes des spinboxes.
        """
        apres = self._build_donnees_avant()
        champs = []
        base = self._baseline

        def changed(key, current):
            current = self._norm(key, current)
            if current != self._norm(key, base.get(key)):
                apres[key] = current
                champs.append(key)

        if type_enum == AvenantType.VEHICULE:
            if sous_type in FLEET_SOUS_TYPES:
                ch = self._pending_fleet_changes
                if ch:
                    apres['fleet_vehicles_after'] = list(ch['fleet_vehicles_after'])
                    apres['retires'] = list(ch['retires'])
                    apres['ajoutes'] = list(ch['ajoutes'])
                    champs.append('fleet_vehicles_after')
                elif sous_type == 'RETRAIT_FLOTTE':
                    apres['fleet_id'] = None
                    champs.append('fleet_id')
                else:
                    apres['fleet_id'] = self._target_fleet_id
                    champs.append('fleet_id')
            else:
                for key, wname in VEHICLE_FIELDS:
                    changed(key, self._read(getattr(self, wname)))

        elif type_enum == AvenantType.ASSURE:
            for key, wname in ASSURE_FIELDS:
                changed(key, self._read(getattr(self, wname)))

        elif type_enum == AvenantType.GARANTIES:
            garanties = self._current_garanties()
            options = self._current_options()
            if (garanties != base.get('garanties')
                    or options != base.get('guarantee_options')):
                # Dictionnaires COMPLETS (0 / False pour les garanties décochées) :
                # le contrôleur n'applique que les clés présentes.
                apres['garanties'] = garanties
                apres['guarantee_options'] = options
                champs.append('garanties')

        elif type_enum == AvenantType.USAGE:
            changed('usage', self._read(self.u_usage))
            changed('zone', self._read(self.u_zone))

        elif type_enum == AvenantType.PRIME:
            for key, wname in PRIME_FIELDS:
                changed(key, self._read(getattr(self, wname)))

        elif type_enum == AvenantType.DUREE:
            if sous_type == 'PROROGATION':
                new_fin = _iso(self.date_nouvelle_fin.date().toPython())
                apres['date_fin'] = new_fin
                if 'contrat' in apres:
                    apres['contrat']['date_fin'] = new_fin
                champs.append('date_fin')
            else:
                if sous_type == 'SUSPENSION':
                    apres['date_suspension'] = _iso(self.date_suspension.date().toPython())
                    champs.append('date_suspension')
                apres['date_reprise'] = _iso(self.date_reprise.date().toPython())
                champs.append('date_reprise')

        elif type_enum == AvenantType.RESILIATION:
            apres['date_resiliation'] = _iso(self.date_resiliation.date().toPython())
            champs.append('date_resiliation')

        elif type_enum == AvenantType.RECTIFICATION:
            key = self.r_champ.currentData()
            value = self.r_valeur.text().strip()
            if key and value:
                apres[key] = value
                champs.append(key)

        # Prime : isolée sous « contrat » (non appliquée au véhicule)
        prime_apres = self.prime_apres.value()
        contrat = apres.get('contrat')
        if contrat is not None:
            if abs(prime_apres - contrat.get('prime_totale_ttc', 0.0)) >= 0.5:
                champs.append('prime_totale_ttc')
            contrat['prime_totale_ttc'] = prime_apres

        return apres, champs

    # ═══════════════════════════════════════════════════════════════
    # VALIDATION + SAUVEGARDE
    # ═══════════════════════════════════════════════════════════════

    def _validate_form(self, type_enum, sous_type, date_effet):
        """Retourne (titre, message) en cas d'erreur, sinon None."""
        if not self._target_vehicle_id and not self._target_fleet_id:
            return ("Cible manquante",
                    "Ce contrat n'est associé à aucun véhicule ni flotte.\n"
                    "Associez d'abord le contrat à un véhicule ou une flotte.")

        c = self._current_contract
        d_debut = _as_date(getattr(c, 'date_debut', None))
        d_fin = _as_date(getattr(c, 'date_fin', None))
        if d_debut and date_effet < d_debut:
            return ("Date d'effet invalide",
                    f"La date d'effet est antérieure au début du contrat "
                    f"({d_debut:%d/%m/%Y}).")
        if d_fin and date_effet > d_fin:
            return ("Date d'effet invalide",
                    f"La date d'effet est postérieure à la fin du contrat "
                    f"({d_fin:%d/%m/%Y}).")

        if type_enum == AvenantType.DUREE:
            if sous_type == 'SUSPENSION':
                if (self.date_reprise.date().toPython()
                        < self.date_suspension.date().toPython()):
                    return ("Dates invalides",
                            "La date de reprise est antérieure à la date de suspension.")
            elif sous_type == 'PROROGATION':
                ref = d_fin or date_effet
                if self.date_nouvelle_fin.date().toPython() <= ref:
                    return ("Date de fin invalide",
                            "La nouvelle date de fin doit être postérieure à la "
                            "fin actuelle du contrat.")

        if type_enum == AvenantType.VEHICULE and sous_type in FLEET_SOUS_TYPES:
            ch = self._pending_fleet_changes
            if self._target_fleet_id:
                if not ch:
                    return ("Flotte non modifiée",
                            "Utilisez « Gérer les véhicules de la flotte » pour "
                            "sélectionner les véhicules concernés, puis enregistrez.")
                if sous_type == 'RETRAIT_FLOTTE' and (not ch['retires'] or ch['ajoutes']):
                    return ("Sélection incohérente",
                            "Un retrait de flotte ne doit contenir que des véhicules retirés.")
                if sous_type == 'AJOUT_FLOTTE' and (not ch['ajoutes'] or ch['retires']):
                    return ("Sélection incohérente",
                            "Un ajout à la flotte ne doit contenir que des véhicules ajoutés.")
            elif sous_type == 'AJOUT_FLOTTE':
                return ("Flotte cible manquante",
                        "Ce contrat n'est associé à aucune flotte : ajout impossible.")

        if type_enum == AvenantType.RECTIFICATION:
            value = self.r_valeur.text().strip()
            if not value:
                return ("Champs manquants", "Renseignez la nouvelle valeur à corriger.")
            if self.r_champ.currentData() == 'date_mise_circulation':
                try:
                    date.fromisoformat(value)
                except ValueError:
                    return ("Format invalide", "Date attendue au format AAAA-MM-JJ.")
        return None

    def _save(self):
        if self._saving:
            return

        contract_id = self.contract_combo.currentData()
        if not contract_id:
            QMessageBox.warning(self, "Champs manquants",
                                "Veuillez sélectionner un contrat.")
            return

        type_enum = self.type_combo.currentData()
        if not type_enum:
            QMessageBox.warning(self, "Champs manquants",
                                "Veuillez sélectionner un type d'avenant.")
            return

        sous_type = self.sous_type_combo.currentData()
        if not sous_type:
            QMessageBox.warning(self, "Champs manquants",
                                "Veuillez sélectionner un sous-type.")
            return

        motif = self.motif_input.toPlainText().strip()
        if not motif:
            QMessageBox.warning(self, "Champs manquants",
                                "Le motif de l'avenant est obligatoire.")
            return

        date_effet = self.date_effet.date().toPython()

        error = self._validate_form(type_enum, sous_type, date_effet)
        if error:
            QMessageBox.warning(self, error[0], error[1])
            return

        donnees_avant = self._build_donnees_avant()
        donnees_apres, champs = self._build_donnees_apres(type_enum, sous_type)
        if not champs:
            QMessageBox.warning(self, "Aucune modification",
                                "Aucun champ n'a été modifié : l'avenant serait vide.")
            return

        # Dates portées par l'avenant lui-même
        date_suspension = date_reprise = date_resiliation = None
        if type_enum == AvenantType.DUREE:
            if sous_type == 'SUSPENSION':
                date_suspension = self.date_suspension.date().toPython()
            if sous_type in ('SUSPENSION', 'REPRISE'):
                date_reprise = self.date_reprise.date().toPython()
        elif type_enum == AvenantType.RESILIATION:
            date_resiliation = self.date_resiliation.date().toPython()

        data = {
            'contract_id': contract_id,
            'vehicle_id': self._target_vehicle_id,
            'fleet_id': self._target_fleet_id,
            'type_avenant': type_enum,
            'sous_type': sous_type,
            'date_effet': date_effet,
            'motif': motif,
            'prime_avant': self.prime_avant.value(),
            'prime_apres': self.prime_apres.value(),
            'donnees_avant': donnees_avant,
            'donnees_apres': donnees_apres,
            'champs_modifies': champs,
            'date_suspension': date_suspension,
            'date_reprise': date_reprise,
            'date_resiliation': date_resiliation,
        }

        self._saving = True
        self.btn_save.setEnabled(False)
        try:
            success, msg = self.avenant_ctrl.create_avenant(data)
        except Exception as e:
            logger.exception("create_avenant a levé une exception")
            QMessageBox.critical(self, "Erreur", f"Erreur :\n{e}")
            return
        finally:
            self._saving = False
            self.btn_save.setEnabled(True)

        if success:
            QMessageBox.information(
                self, "Succès",
                f"Avenant {msg} créé (statut BROUILLON).\n"
                f"Champs modifiés : {', '.join(champs)}\n"
                f"Les pièces ont été auto-générées."
            )
            self.accept()
        else:
            QMessageBox.critical(self, "Erreur", msg or "Erreur inconnue.")

    # ═══════════════════════════════════════════════════════════════
    # DRAG
    # ═══════════════════════════════════════════════════════════════

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = (
                event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            )
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None