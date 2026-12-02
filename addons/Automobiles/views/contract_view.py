# addons/Automobiles/views/contract_view.py
"""
Vue de gestion des contrats d'assurance — Design aligné sur EvaluationsPage
"""

# ─── Standard library ───────────────────────────────────────────────
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import csv

# ─── PySide6 — Widgets ──────────────────────────────────────────────
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QLabel, QLineEdit, QComboBox, QDateEdit, QTextEdit,
    QPushButton, QToolButton, QFrame, QGroupBox,
    QTabWidget, QScrollArea, QSplitter, QStackedWidget,
    QListWidget, QListWidgetItem,
    QDialog, QDialogButtonBox, QMessageBox, QMenu,
    QDoubleSpinBox, QSpinBox, QProgressBar,
    QCheckBox, QRadioButton, QButtonGroup,
    QToolBar, QStyle, QSizePolicy,
    QAbstractItemView, QGraphicsDropShadowEffect,
)

# ─── PySide6 — Core ─────────────────────────────────────────────────
from PySide6.QtCore import (
    Qt, Signal, Slot,
    QDate, QDateTime, QTimer,
    QSize, QPropertyAnimation, QEasingCurve,
)

# ─── PySide6 — Gui ──────────────────────────────────────────────────
from PySide6.QtGui import (
    QColor, QFont, QIcon, QPixmap, QAction,
)

# ─── Icônes FontAwesome ─────────────────────────────────────────────
import qtawesome as qta

# ─── Styles & widgets maison ────────────────────────────────────────
from addons.Automobiles.views.style import Colors, Fonts, Spacing
from addons.Automobiles.views.widgets.modern_card import ModernCard
from addons.Automobiles.views.animations import PageTransitionManager

# ─── Widgets réutilisés depuis evaluation_page ──────────────────────
# StatCard, StatusBadge, BoolBadge, make_icon_label, _safe_bool
# sont définis dans sinistres/views/evaluation_page.py et réutilisables ici.



class StatCard(QFrame):
    """Carte statistique moderne avec icône FontAwesome"""
    
    def __init__(self, icon_name: str, title: str, value: str, 
                 color_bg: str, color_fg: str, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(90)
        self.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
            }
        """)
        
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(8)
        shadow.setColor(QColor(0, 0, 0, 12))
        shadow.setOffset(0, 2)
        self.setGraphicsEffect(shadow)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(14)
        
        # ✅ Conteneur d'icône avec FontAwesome
        icon_container = QFrame()
        icon_container.setFixedSize(48, 48)
        icon_container.setStyleSheet(f"""
            QFrame {{
                background: {color_bg};
                border-radius: 10px;
                border: none;
            }}
        """)
        icon_layout = QVBoxLayout(icon_container)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        icon_layout.setAlignment(Qt.AlignCenter)
        
        icon_label = QLabel()
        try:
            icon = qta.icon(icon_name, color=color_fg)
            icon_label.setPixmap(icon.pixmap(QSize(22, 22)))
        except Exception as e:
            print(f"⚠️ Icône '{icon_name}' introuvable : {e}")
            icon_label.setText("●")
            icon_label.setStyleSheet(f"color: {color_fg}; font-size: 18px;")
        
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setStyleSheet(icon_label.styleSheet() + "background: transparent; border: none;")
        icon_layout.addWidget(icon_label)
        
        layout.addWidget(icon_container)
        
        # Textes
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)
        
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("""
            color: #64748b;
            font-size: 12px;
            font-weight: 500;
            background: transparent;
            border: none;
        """)
        
        value_lbl = QLabel(str(value))
        value_lbl.setStyleSheet(f"""
            color: {color_fg};
            font-size: 22px;
            font-weight: 800;
            background: transparent;
            border: none;
        """)
        value_lbl.setObjectName("stat_value")
        
        text_layout.addWidget(title_lbl)
        text_layout.addWidget(value_lbl)
        
        layout.addLayout(text_layout, 1)


class StatusBadge(QLabel):
    """Badge arrondi pour le statut de validation avec icône FontAwesome"""
    
    def __init__(self, statut: str, parent=None):
        super().__init__(parent)
        config = {
            'BROUILLON':             ("#e2e8f0", "#475569", "Brouillon",      "fa5s.pencil-alt"),
            'AVIS_CLIENT_EN_ATTENTE':("#fef3c7", "#92400e", "Avis en attente","fa5s.hourglass-half"),
            'CLIENT_ACCEPTE':         ("#d1fae5", "#065f46", "Acceptée",        "fa5s.check"),
            'CLIENT_REFUSE':          ("#fee2e2", "#991b1b", "Refusée",         "fa5s.times"),
            'ACCEPTEE': ("#d1fae5", "#065f46", "Acceptée", "fa5s.check"),
            'REFUSEE':  ("#fee2e2", "#991b1b", "Refusée",  "fa5s.times"),   
            'VALIDEE':               ("#dbeafe", "#1e40af", "Validée",        "fa5s.check-double"),
            'ANNULEE':               ("#f1f5f9", "#64748b", "Annulée",        "fa5s.ban"),
        }
        bg, fg, label, icon = config.get(
            statut, ("#e2e8f0", "#475569", statut, "fa5s.circle")
        )
        self.setText(f"  {label}  ")
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet(f"""
            QLabel {{
                background: {bg};
                color: {fg};
                border-radius: 11px;
                padding: 3px 8px;
                font-size: 11px;
                font-weight: 600;
                border: none;
            }}
        """)
        self.setFixedHeight(22)
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)


class PaymentBadge(QLabel):
    """Badge pour le statut de paiement"""
    def __init__(self, statut: str, parent=None):
        super().__init__(parent)
        config = {
            'PAYE':     ("#d1fae5", "#065f46", "Payé",       "fa5s.check"),
            'PARTIEL':  ("#fef3c7", "#92400e", "Partiel",    "fa5s.hourglass-half"),
            'NON_PAYE': ("#fee2e2", "#991b1b", "En attente", "fa5s.clock"),
        }
        bg, fg, label, icon = config.get(statut, ("#e2e8f0", "#475569", statut, "fa5s.circle"))
        self.setText(f"  {label}  ")
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet(f"""
            QLabel {{
                background: {bg}; color: {fg};
                border-radius: 11px; padding: 3px 8px;
                font-size: 11px; font-weight: 600; border: none;
            }}
        """)
        self.setFixedHeight(22)
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)


class ContractView(QWidget):
    """Vue de gestion des contrats — Design moderne aligné sur EvaluationsPage"""

    def __init__(self, controller, user=None):
        super().__init__()
        self.controller = controller
        self.user = user
        self.contracts = []
        self.filtered_contracts = []

        # Récupération du contrôleur contrats
        self.contract_ctrl = (
            getattr(controller, 'contracts', None)
            or getattr(controller, 'contract_controller', None)
        )

                # Récupération du contrôleur avenants
        self.avenant_ctrl = (
            getattr(controller, 'avenants', None)
            or getattr(controller, 'avenant_controller', None)
        )

        # ✅ Fallback : instancier si absent
        if self.avenant_ctrl is None:
            try:
                from addons.Automobiles.controllers.avenant_controller import (
                    AvenantController,
                )
                # Récupérer la session DB depuis le contrôleur principal
                db_session = getattr(controller, 'db', None) or getattr(
                    controller, 'session', None
                )
                user_id = getattr(self.user, 'id', 1)
                if db_session is not None:
                    self.avenant_ctrl = AvenantController(db_session, user_id)
                    print("✅ AvenantController instancié dans ContractView")
                else:
                    print("⚠️ Impossible d'instancier AvenantController : session DB introuvable")
            except Exception as e:
                print(f"⚠️ Erreur instanciation AvenantController : {e}")

        # Pagination
        self._current_page = 1
        self._per_page = 15
        self._total = 0
        self.avenants = []
        self.filtered_avenants = []

        # Récupération du contrôleur avenants
        self._av_current_page = 1
        self._av_per_page = 15
        self._av_total = 0

        # Récupération du contrôleur avenants
        self.avenant_ctrl = getattr(controller, 'avenants', None)

        self.setup_ui()
        self.load_data()

        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.load_data)
        self.refresh_timer.start(60000)

    # ═══════════════════════════════════════════════════════════
    # CONSTRUCTION UI
    # ═══════════════════════════════════════════════════════════

    def setup_ui(self):
        self.setStyleSheet("background: #f1f5f9;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        layout.addWidget(self._build_header())
        layout.addWidget(self._build_stats_row())
        layout.addWidget(self._build_tabs_card(), 1)
        layout.addWidget(self._build_secondary_actions())

    def _build_header(self):
        """En-tête : icône + titre + filtre + refresh + bouton Nouveau"""
        frame = QFrame()
        frame.setStyleSheet("background: transparent; border: none;")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # Icône titre (fa5s.file-contract en bleu)
        icon_container = QFrame()
        icon_container.setFixedSize(48, 48)
        icon_container.setStyleSheet("""
            QFrame { background: #eff6ff; border-radius: 12px; border: 1px solid #dbeafe; }
        """)
        icon_layout = QVBoxLayout(icon_container)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        icon_layout.setAlignment(Qt.AlignCenter)
        icon_lbl = QLabel()
        icon_lbl.setPixmap(qta.icon('fa5s.file-contract', color='#2563eb').pixmap(QSize(24, 24)))
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_layout.addWidget(icon_lbl)
        layout.addWidget(icon_container)

        # Titre + sous-titre
        title_block = QVBoxLayout()
        title_block.setSpacing(2)
        title = QLabel("Gestion des Contrats")
        title.setStyleSheet("font-size: 24px; font-weight: 800; color: #0f172a; background: transparent;")
        title_block.addWidget(title)
        subtitle = QLabel("Suivi des contrats automobiles et échéances")
        subtitle.setStyleSheet("color: #64748b; font-size: 12px; background: transparent;")
        title_block.addWidget(subtitle)
        layout.addLayout(title_block)
        layout.addStretch()

        # Filtre statut
        status_lbl = QLabel("Statut :")
        status_lbl.setStyleSheet("color: #64748b; font-size: 12px; background: transparent;")
        layout.addWidget(status_lbl)

        self.status_filter = QComboBox()
        self.status_filter.addItems(["Tous", "ACTIF", "PROFORMAT", "EXPIRE", "RESILIE", "ANNULE"])
        self.status_filter.setMinimumWidth(140)
        self.status_filter.setStyleSheet("""
            QComboBox {
                background: white; border: 1px solid #e2e8f0; border-radius: 8px;
                padding: 6px 10px; font-size: 12px; color: #1e293b;
            }
            QComboBox:hover { border-color: #3b82f6; }
            QComboBox::drop-down { border: none; width: 20px; }
            QComboBox::down-arrow {
                image: none; border-left: 4px solid transparent;
                border-right: 4px solid transparent; border-top: 5px solid #64748b;
                margin-right: 6px;
            }
        """)
        self.status_filter.currentTextChanged.connect(self._on_filter_change)
        layout.addWidget(self.status_filter)

        # Refresh
        self.btn_refresh = QPushButton()
        self.btn_refresh.setFixedSize(34, 34)
        self.btn_refresh.setCursor(Qt.PointingHandCursor)
        self.btn_refresh.setToolTip("Actualiser")
        self.btn_refresh.setIcon(qta.icon('fa5s.sync-alt', color='#64748b'))
        self.btn_refresh.setIconSize(QSize(14, 14))
        self.btn_refresh.setStyleSheet("""
            QPushButton { background: white; border: 1px solid #e2e8f0; border-radius: 8px; }
            QPushButton:hover { background: #f8fafc; border-color: #cbd5e1; }
        """)
        self.btn_refresh.clicked.connect(self.load_data)
        layout.addWidget(self.btn_refresh)

        # Bouton Nouveau
        self.btn_new = QPushButton("  Nouveau Contrat")
        self.btn_new.setCursor(Qt.PointingHandCursor)
        self.btn_new.setFixedHeight(38)
        self.btn_new.setIcon(qta.icon('fa5s.plus-circle', color='white'))
        self.btn_new.setIconSize(QSize(14, 14))
        self.btn_new.setStyleSheet("""
            QPushButton {
                background: #2563eb; color: white; border: none; border-radius: 8px;
                padding: 8px 18px; font-size: 13px; font-weight: 700; text-align: left;
            }
            QPushButton:hover { background: #1d4ed8; }
            QPushButton:pressed { background: #1e40af; }
        """)
        self.btn_new.clicked.connect(self.on_renew_contract)
        layout.addWidget(self.btn_new)

        return frame

    def load_data(self):
        """Charge les contrats depuis la base et rafraîchit l'UI"""
        if not self.contract_ctrl:
            print("⚠️ Contrôleur contrats indisponible")
            return

        try:
            raw = self.controller.contracts.get_all_contracts(
                limit=100, with_relations=True
            )
            contracts = []
            for c in raw:
                summary = self.contract_ctrl.get_contract_summary(c.id)
                if summary:
                    contracts.append(summary)

            self.contracts = contracts
            self._update_stats(self.contracts)

            self._current_page = 1
            self._apply_filters()

        except Exception as e:
            print(f"❌ Erreur chargement contrats: {e}")
            import traceback
            traceback.print_exc()
        self.load_avenants()

    def _build_stats_row(self):
        """4 StatCards identiques à evaluation_page"""
        wrapper = QWidget()
        wrapper.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(wrapper)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        self.card_total = StatCard("fa5s.file-alt", "Total contrats", "0",
                                   "#dbeafe", "#1e40af")
        self.card_active = StatCard("fa5s.check-circle", "Actifs", "0",
                                    "#d1fae5", "#059669")
        self.card_expiring = StatCard("fa5s.clock", "Échéance < 30j", "0",
                                      "#fed7aa", "#ea580c")
        self.card_revenue = StatCard("fa5s.coins", "CA mensuel", "0 FCFA",
                                     "#ede9fe", "#6d28d9")
        self.card_avenants = StatCard("fa5s.file-signature", "Avenants en cours", "0",
                                    "#ede9fe", "#6d28d9")

        layout.addWidget(self.card_total)
        layout.addWidget(self.card_active)
        layout.addWidget(self.card_expiring)
        layout.addWidget(self.card_revenue)
        return wrapper

    def _build_tabs_card(self):
        """Carte avec tabs Contrats / Échéances / Statistiques"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame { background: white; border: 1px solid #e2e8f0; border-radius: 14px; }
        """)
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(12)
        shadow.setColor(QColor(0, 0, 0, 15))
        shadow.setOffset(0, 2)
        card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: none; background: transparent; }
            QTabBar { background: transparent; }
            QTabBar::tab {
                padding: 12px 24px; background-color: transparent; border: none;
                border-bottom: 2px solid transparent; color: #64748b;
                font-size: 13px; font-weight: 600; margin-right: 4px;
            }
            QTabBar::tab:hover { color: #1e293b; }
            QTabBar::tab:selected { color: #2563eb; border-bottom: 2px solid #2563eb; }
        """)
        self.tabs.addTab(self._build_contracts_tab(), "  Contrats  ")
        self.tabs.addTab(self._build_expiring_tab(), "  Échéances  ")
        self.tabs.addTab(self._build_stats_tab(), "  Statistiques  ")
        self.tabs.addTab(self._build_avenants_tab(), "  Avenants  ") 
        layout.addWidget(self.tabs)
        return card

    def _build_stats_tab(self):
        """Onglet Statistiques (placeholder)"""
        tab = QWidget()
        tab.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(16)

        placeholder = QLabel(
            "📊 Les statistiques détaillées (graphiques) seront ajoutées prochainement."
        )
        placeholder.setAlignment(Qt.AlignCenter)
        placeholder.setStyleSheet("color: #94a3b8; font-size: 13px;")
        layout.addWidget(placeholder)
        layout.addStretch()
        return tab

    def on_export(self):
        """Exporte les contrats filtrés en CSV"""
        from PySide6.QtWidgets import QFileDialog

        path, _ = QFileDialog.getSaveFileName(
            self, "Exporter les contrats",
            f"contrats_{datetime.now().strftime('%Y%m%d')}.csv",
            "CSV (*.csv)"
        )
        if not path:
            return

        try:
            with open(path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    "Police", "Souscripteur", "Véhicule", "Début", "Fin",
                    "Prime TTC", "Statut", "Paiement"
                ])
                for c in self.filtered_contracts:
                    writer.writerow([
                        c.get('numero_police', ''),
                        c.get('owner_name', ''),
                        c.get('vehicle_plate', ''),
                        c.get('date_debut', ''),
                        c.get('date_fin', ''),
                        c.get('prime_totale_ttc', 0),
                        str(c.get('statut', '')),
                        str(c.get('statut_paiement', '')),
                    ])
            QMessageBox.information(
                self, "Export réussi",
                f"{len(self.filtered_contracts)} contrats exportés"
            )
        except Exception as e:
            QMessageBox.critical(self, "Erreur export", str(e))

    def _build_contracts_tab(self):
        tab = QWidget()
        tab.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── Header ──
        header = QFrame()
        header.setStyleSheet("""
            QFrame { background: transparent; border: none; border-bottom: 1px solid #f1f5f9; }
        """)
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(20, 16, 20, 16)
        h_layout.setSpacing(10)

        # Titre avec icône liste
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        title_icon = QLabel()
        title_icon.setPixmap(qta.icon('fa5s.list', color='#2563eb').pixmap(QSize(14, 14)))
        title_row.addWidget(title_icon)
        title_lbl = QLabel("Liste des Contrats")
        title_lbl.setStyleSheet("font-size: 16px; font-weight: 700; color: #0f172a; background: transparent;")
        title_row.addWidget(title_lbl)
        title_row.addStretch()
        h_layout.addLayout(title_row)
        h_layout.addStretch()

        # Recherche
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Recherche")
        self.search_input.setFixedWidth(220)
        self.search_input.setStyleSheet("""
            QLineEdit {
                background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px;
                padding: 6px 12px; font-size: 12px; color: #1e293b;
            }
            QLineEdit:focus { border-color: #3b82f6; background: white; }
        """)
        self.search_input.textChanged.connect(self._on_search_changed)
        h_layout.addWidget(self.search_input)

        # Export
        btn_export = QPushButton("  Export")
        btn_export.setCursor(Qt.PointingHandCursor)
        btn_export.setIcon(qta.icon('fa5s.download', color='#1e293b'))
        btn_export.setIconSize(QSize(12, 12))
        btn_export.setStyleSheet("""
            QPushButton {
                background: white; border: 1px solid #e2e8f0; border-radius: 8px;
                padding: 6px 14px; font-size: 12px; color: #1e293b;
                font-weight: 500; text-align: left;
            }
            QPushButton:hover { background: #f8fafc; border-color: #cbd5e1; }
        """)
        btn_export.clicked.connect(self.on_export)
        h_layout.addWidget(btn_export)

        layout.addWidget(header)

        # ── Tableau (8 colonnes + actions) ──
        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels([
            "Police", "Souscripteur", "Véhicule", "Début", "Fin",
            "Prime TTC", "Statut", "Paiement", "Actions"
        ])

        # ── Styles identiques à evaluation_page ──
        self.table.setStyleSheet("""
            QTableWidget {
                background: white; border: none; gridline-color: transparent; outline: none;
            }
            QTableWidget::item {
                padding: 12px 8px; border-bottom: 1px solid #f1f5f9;
                color: #1e293b; font-size: 12px;
            }
            QTableWidget::item:selected { background: #eff6ff; color: #1e293b; }
            QTableWidget::item:hover { background: #f8fafc; }
            QHeaderView::section {
                background: #f8fafc; padding: 12px 8px; font-weight: 600;
                font-size: 12px; color: #475569; border: none;
                border-bottom: 1px solid #e2e8f0; border-top: 1px solid #f1f5f9;
            }
            QScrollBar:vertical {
                background: transparent; width: 8px; margin: 0;
            }
            QScrollBar::handle:vertical {
                background: #cbd5e1; border-radius: 4px; min-height: 30px;
            }
            QScrollBar::handle:vertical:hover { background: #94a3b8; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)
        self.table.setAlternatingRowColors(False)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(52)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setShowGrid(False)

        header_view = self.table.horizontalHeader()
        header_view.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(1, QHeaderView.Stretch)
        header_view.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(7, QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(8, QHeaderView.Fixed)
        self.table.setColumnWidth(8, 60)

        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        self.table.doubleClicked.connect(self._on_double_clicked)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)

        layout.addWidget(self.table)

        # ── Pagination ──
        layout.addWidget(self._build_pagination())

        return tab

    def _fill_contract_row(self, row: int, c: dict):
        # 0. Police
        police_item = QTableWidgetItem(c.get('numero_police', '-'))
        police_item.setFont(QFont("Segoe UI", 11, QFont.DemiBold))
        police_item.setForeground(QColor("#2563eb"))
        police_item.setData(Qt.UserRole, c)
        self.table.setItem(row, 0, police_item)

        # 1. Souscripteur
        self.table.setItem(row, 1, QTableWidgetItem(c.get('owner_name', '-')))

        # 2. Véhicule
        self.table.setItem(row, 2, QTableWidgetItem(c.get('vehicle_plate', '-')))

        # 3-4. Dates
        self.table.setItem(row, 3, QTableWidgetItem(c.get('date_debut', '-')))
        self.table.setItem(row, 4, QTableWidgetItem(c.get('date_fin', '-')))

        # 5. Prime TTC
        prime = c.get('prime_totale_ttc', 0) or 0
        prime_str = f"{float(prime):,.0f}".replace(",", " ")
        prime_item = QTableWidgetItem(f"{prime_str} FCFA")
        prime_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.table.setItem(row, 5, prime_item)

        # 6. Statut (badge)
        statut_raw = c.get('statut', 'INCONNU')
        statut_str = statut_raw.value if hasattr(statut_raw, 'value') else str(statut_raw)
        badge = StatusBadge(statut_str)
        badge_container = QWidget()
        bl = QHBoxLayout(badge_container)
        bl.setContentsMargins(4, 6, 4, 6)
        bl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        bl.addWidget(badge)
        bl.addStretch()
        self.table.setCellWidget(row, 6, badge_container)

        # 7. Paiement (badge)
        pay_raw = c.get('statut_paiement', 'NON_PAYE')
        pay_str = pay_raw.value if hasattr(pay_raw, 'value') else str(pay_raw)
        pay_badge = PaymentBadge(pay_str)
        pay_container = QWidget()
        pl = QHBoxLayout(pay_container)
        pl.setContentsMargins(4, 6, 4, 6)
        pl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        pl.addWidget(pay_badge)
        pl.addStretch()
        self.table.setCellWidget(row, 7, pay_container)

        # 8. Actions (bouton ⋯)
        btn_actions = QPushButton()
        btn_actions.setCursor(Qt.PointingHandCursor)
        btn_actions.setFixedSize(32, 28)
        btn_actions.setIcon(qta.icon('fa5s.ellipsis-h', color='#64748b'))
        btn_actions.setIconSize(QSize(14, 14))
        btn_actions.setStyleSheet("""
            QPushButton {
                background: transparent; border: 1px solid #e2e8f0; border-radius: 6px;
            }
            QPushButton:hover { background: #f1f5f9; border-color: #cbd5e1; }
            QPushButton:pressed { background: #e2e8f0; }
        """)
        btn_actions.setToolTip("Actions")
        btn_actions.clicked.connect(
            lambda checked=False, contract=c, b=btn_actions:
                self._show_row_actions_menu(contract, b)
        )
        ac = QWidget()
        al = QHBoxLayout(ac)
        al.setContentsMargins(4, 6, 4, 6)
        al.setAlignment(Qt.AlignCenter)
        al.addWidget(btn_actions)
        self.table.setCellWidget(row, 8, ac)

    def _menu_style(self) -> str:
        return """
            QMenu {
                background: white; border: 1px solid #e2e8f0; border-radius: 10px;
                padding: 6px; min-width: 230px;
            }
            QMenu::item {
                padding: 8px 16px; border-radius: 6px;
                font-size: 12px; color: #1e293b;
            }
            QMenu::item:selected { background: #eff6ff; color: #2563eb; }
            QMenu::item:disabled { color: #94a3b8; }
            QMenu::separator { height: 1px; background: #f1f5f9; margin: 4px 8px; }
        """

    def _show_row_actions_menu(self, c: dict, button: QPushButton):
        menu = QMenu(self)
        menu.setStyleSheet(self._menu_style())

        # Voir
        act_view = menu.addAction(
            qta.icon('fa5s.eye', color='#64748b'), "  Voir les détails"
        )
        act_view.triggered.connect(lambda: self.on_view_contract(c))

        # Modifier
        act_edit = menu.addAction(
            qta.icon('fa5s.edit', color='#f59e0b'), "  Modifier"
        )
        act_edit.triggered.connect(lambda: self.on_edit_contract(c))

        # Renouveler (seulement si échéance proche)
        if self._is_expiring(c):
            act_renew = menu.addAction(
                qta.icon('fa5s.redo', color='#22c55e'), "  Renouveler"
            )
            act_renew.triggered.connect(lambda: self.on_renew_contract(c))

        menu.addSeparator()

        # PDF
        act_pdf = menu.addAction(
            qta.icon('fa5s.file-pdf', color='#dc2626'), "  Télécharger la police"
        )
        act_pdf.triggered.connect(lambda: self._download_contract_pdf(c))

        # Paiement
        act_pay = menu.addAction(
            qta.icon('fa5s.money-bill-wave', color='#2563eb'), "  Enregistrer un paiement"
        )
        act_pay.triggered.connect(lambda: self._record_payment(c))

        menu.addSeparator()

        # Résilier
        act_cancel = menu.addAction(
            qta.icon('fa5s.ban', color='#ef4444'), "  Résilier le contrat"
        )
        act_cancel.triggered.connect(lambda: self.on_delete_contract(c))

        # Copier
        act_copy = menu.addAction(
            qta.icon('fa5s.copy', color='#64748b'), "  Copier le N° de police"
        )
        act_copy.triggered.connect(
            lambda: self._copy_to_clipboard(c.get('numero_police', ''))
        )

        menu.exec(button.mapToGlobal(button.rect().bottomLeft()))

    def on_renew_contract(self, c: dict):
        """Renouvelle un contrat (stub à compléter avec la logique de renouvellement)"""
        police = c.get('numero_police', 'N/A')
        reply = QMessageBox.question(
            self, "Renouvellement",
            f"Voulez-vous renouveler le contrat {police} pour une nouvelle période ?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        if self.contract_ctrl and hasattr(self.contract_ctrl, 'prepare_renewal'):
            try:
                success, msg = self.contract_ctrl.prepare_renewal(
                    contract_id=c.get('id'),
                    user_id=getattr(self.user, 'id', 1),
                )
                if success:
                    QMessageBox.information(self, "Succès", msg or "Renouvellement préparé")
                    self.load_data()
                else:
                    QMessageBox.warning(self, "Erreur", msg)
            except Exception as e:
                QMessageBox.critical(self, "Erreur", str(e))
        else:
            QMessageBox.information(
                self, "Renouvellement",
                f"Renouvellement du contrat {police}\n"
                f"(méthode 'prepare_renewal' à implémenter dans le contrôleur)"
            )

    def _build_secondary_actions(self):
        wrapper = QWidget()
        wrapper.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(wrapper)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        btn_style = """
            QPushButton {
                background: white; border: 1px solid #e2e8f0; border-radius: 8px;
                padding: 8px 16px; font-size: 12px; font-weight: 600;
                color: #1e293b; text-align: left;
            }
            QPushButton:hover {
                background: #f8fafc; border-color: %s; color: %s;
            }
            QPushButton:disabled {
                background: #f8fafc; color: #cbd5e1; border-color: #e2e8f0;
            }
        """

        self.btn_view = QPushButton("  Voir détails")
        self.btn_view.setCursor(Qt.PointingHandCursor)
        self.btn_view.setIcon(qta.icon('fa5s.eye', color='#64748b'))
        self.btn_view.setIconSize(QSize(14, 14))
        self.btn_view.setStyleSheet(btn_style % ("#94a3b8", "#0f172a"))
        self.btn_view.clicked.connect(self._view_selected)
        self.btn_view.setEnabled(False)
        layout.addWidget(self.btn_view)

        self.btn_edit = QPushButton("  Modifier")
        self.btn_edit.setCursor(Qt.PointingHandCursor)
        self.btn_edit.setIcon(qta.icon('fa5s.edit', color='#d97706'))
        self.btn_edit.setIconSize(QSize(14, 14))
        self.btn_edit.setStyleSheet(btn_style % ("#f59e0b", "#d97706"))
        self.btn_edit.clicked.connect(self._edit_selected)
        self.btn_edit.setEnabled(False)
        layout.addWidget(self.btn_edit)

        self.btn_renew = QPushButton("  Renouveler")
        self.btn_renew.setCursor(Qt.PointingHandCursor)
        self.btn_renew.setIcon(qta.icon('fa5s.redo', color='#16a34a'))
        self.btn_renew.setIconSize(QSize(14, 14))
        self.btn_renew.setStyleSheet(btn_style % ("#22c55e", "#16a34a"))
        self.btn_renew.clicked.connect(self._renew_selected)
        self.btn_renew.setEnabled(False)
        layout.addWidget(self.btn_renew)

        self.btn_cancel = QPushButton("  Résilier")
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.setIcon(qta.icon('fa5s.ban', color='#dc2626'))
        self.btn_cancel.setIconSize(QSize(14, 14))
        self.btn_cancel.setStyleSheet(btn_style % ("#ef4444", "#dc2626"))
        self.btn_cancel.clicked.connect(self._cancel_selected)
        self.btn_cancel.setEnabled(False)
        layout.addWidget(self.btn_cancel)

        layout.addStretch()

        # PDF
        self.btn_pdf = QPushButton("  Police PDF")
        self.btn_pdf.setCursor(Qt.PointingHandCursor)
        self.btn_pdf.setIcon(qta.icon('fa5s.file-pdf', color='#dc2626'))
        self.btn_pdf.setIconSize(QSize(14, 14))
        self.btn_pdf.setStyleSheet(btn_style % ("#ef4444", "#dc2626"))
        self.btn_pdf.clicked.connect(self._download_selected_pdf)
        self.btn_pdf.setEnabled(False)
        layout.addWidget(self.btn_pdf)

        return wrapper

    def _on_selection_changed(self):
        row = self.table.currentRow()
        if row < 0:
            self.btn_view.setEnabled(False)
            self.btn_edit.setEnabled(False)
            self.btn_renew.setEnabled(False)
            self.btn_cancel.setEnabled(False)
            self.btn_pdf.setEnabled(False)
            return

        item = self.table.item(row, 0)
        if not item:
            return
        c = item.data(Qt.UserRole)
        if not c:
            return

        statut = str(c.get('statut', '')).upper()
        est_actif = statut == 'ACTIF'
        est_expirant = self._is_expiring(c)

        self.btn_view.setEnabled(True)
        self.btn_edit.setEnabled(est_actif or statut == 'PROFORMAT')
        self.btn_renew.setEnabled(est_expirant or statut == 'EXPIRE')
        self.btn_cancel.setEnabled(est_actif)
        self.btn_pdf.setEnabled(True)

    def _is_expiring(self, c: dict) -> bool:
        """Vrai si le contrat expire dans les 30 prochains jours"""
        date_fin = c.get('date_fin')
        if not date_fin or date_fin == '-':
            return False
        try:
            end = datetime.strptime(date_fin, "%d/%m/%Y").date()
            delta = (end - datetime.now().date()).days
            return 0 <= delta <= 30
        except (ValueError, TypeError):
            return False
        
    def _update_stats(self, contracts: list):
        total = len(contracts)
        active = sum(1 for c in contracts if str(c.get('statut', '')).upper() == 'ACTIF')
        expiring = sum(1 for c in contracts if self._is_expiring(c))
        total_premium = sum(
            float(c.get('prime_totale_ttc', 0) or 0) for c in contracts
        )
        monthly = total_premium / 12 if total else 0

        def _set(card, value):
            for lbl in card.findChildren(QLabel):
                if lbl.objectName() == "stat_value":
                    lbl.setText(value)
                    break

        _set(self.card_total, str(total))
        _set(self.card_active, str(active))
        _set(self.card_expiring, str(expiring))
        _set(self.card_revenue, f"{monthly/1_000_000:.1f}M FCFA" if monthly >= 1_000_000
                                 else f"{monthly/1_000:.0f}k FCFA" if monthly >= 1_000
                                 else f"{monthly:.0f} FCFA")

    def _build_expiring_tab(self):
        tab = QWidget()
        tab.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header
        header = QFrame()
        header.setStyleSheet("""
            QFrame { background: transparent; border: none; border-bottom: 1px solid #f1f5f9; }
        """)
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(20, 16, 20, 16)
        h_layout.setSpacing(8)

        icon = QLabel()
        icon.setPixmap(qta.icon('fa5s.calendar-alt', color='#ea580c').pixmap(QSize(14, 14)))
        h_layout.addWidget(icon)
        title = QLabel("Contrats à renouveler (< 30 jours)")
        title.setStyleSheet("font-size: 16px; font-weight: 700; color: #0f172a; background: transparent;")
        h_layout.addWidget(title)
        h_layout.addStretch()
        layout.addWidget(header)

        # Tableau 5 colonnes
        self.expiring_table = QTableWidget()
        self.expiring_table.setColumnCount(5)
        self.expiring_table.setHorizontalHeaderLabels([
            "Police", "Souscripteur", "Date fin", "Jours restants", "Actions"
        ])
        self.expiring_table.setStyleSheet(self.table.styleSheet())
        self.expiring_table.verticalHeader().setVisible(False)
        self.expiring_table.verticalHeader().setDefaultSectionSize(52)
        self.expiring_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.expiring_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.expiring_table.setShowGrid(False)

        eh = self.expiring_table.horizontalHeader()
        eh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        eh.setSectionResizeMode(1, QHeaderView.Stretch)
        eh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        eh.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        eh.setSectionResizeMode(4, QHeaderView.Fixed)
        self.expiring_table.setColumnWidth(4, 60)

        layout.addWidget(self.expiring_table)
        return tab

    def on_new_contract(self):
        """Ouvre le dialogue de création d'un nouveau contrat"""
        try:
            from addons.Automobiles.views.contract_view import ContractDialog

            dialog = ContractDialog(self.contract_ctrl, parent=self)
            if dialog.exec() == QDialog.Accepted:
                self.load_data()
                QMessageBox.information(self, "Succès", "Contrat créé avec succès")

        except Exception as e:
            QMessageBox.critical(
                self, "Erreur",
                f"Impossible d'ouvrir le formulaire de création :\n{str(e)}"
            )
            import traceback
            traceback.print_exc()

    def on_view_contract(self, c: dict):
        """Affiche les détails d'un contrat dans une boîte de dialogue"""
        if not c:
            return

        police = c.get('numero_police', '-')
        owner = c.get('owner_name', '-')
        plate = c.get('vehicle_plate', '-')
        debut = c.get('date_debut', '-')
        fin = c.get('date_fin', '-')
        prime = float(c.get('prime_totale_ttc', 0) or 0)
        prime_str = f"{prime:,.0f}".replace(",", " ")

        statut_raw = c.get('statut', 'INCONNU')
        statut_str = statut_raw.value if hasattr(statut_raw, 'value') else str(statut_raw)

        pay_raw = c.get('statut_paiement', 'NON_PAYE')
        pay_str = pay_raw.value if hasattr(pay_raw, 'value') else str(pay_raw)

        # Calcul des jours restants
        try:
            end = datetime.strptime(fin, "%d/%m/%Y").date()
            jours = (end - datetime.now().date()).days
            jours_txt = f"{jours} jours" if jours >= 0 else f"Expiré depuis {abs(jours)} jours"
        except (ValueError, TypeError):
            jours_txt = "N/A"

        QMessageBox.information(
            self,
            f"Contrat {police}",
            f"<b>N° Police :</b> {police}<br>"
            f"<b>Souscripteur :</b> {owner}<br>"
            f"<b>Véhicule :</b> {plate}<br><br>"
            f"<b>Date début :</b> {debut}<br>"
            f"<b>Date fin :</b> {fin}<br>"
            f"<b>Échéance :</b> {jours_txt}<br><br>"
            f"<b>Prime TTC :</b> {prime_str} FCFA<br>"
            f"<b>Statut :</b> {statut_str}<br>"
            f"<b>Paiement :</b> {pay_str}"
        )

    def on_edit_contract(self, c: dict):
        """Ouvre le dialogue de modification d'un contrat existant"""
        if not c:
            return

        contract_id = c.get('id')
        if not contract_id:
            QMessageBox.warning(self, "Erreur", "ID du contrat manquant")
            return

        # Sécurité : refuser l'édition d'un contrat résilié/expiré
        statut = str(c.get('statut', '')).upper()
        if statut in ('RESILIE', 'ANNULE'):
            QMessageBox.warning(
                self, "Non autorisé",
                f"Un contrat {statut} ne peut plus être modifié."
            )
            return

        try:
            from addons.Automobiles.views.contract_view import ContractDialog

            dialog = ContractDialog(
                self.contract_ctrl,
                contract_id=contract_id,
                parent=self
            )
            if dialog.exec() == QDialog.Accepted:
                self.load_data()
                QMessageBox.information(self, "Succès", "Contrat modifié avec succès")

        except Exception as e:
            QMessageBox.critical(
                self, "Erreur",
                f"Impossible d'ouvrir le formulaire de modification :\n{str(e)}"
            )
            import traceback
            traceback.print_exc()

    def on_delete_contract(self, c: dict):
        """Résilie (suppression logique) un contrat"""
        if not c:
            return

        police = c.get('numero_police', 'N/A')
        contract_id = c.get('id')

        if not contract_id:
            QMessageBox.warning(self, "Erreur", "ID du contrat manquant")
            return

        reply = QMessageBox.question(
            self, "Confirmation",
            f"Voulez-vous vraiment résilier le contrat {police} ?\n\n"
            f"Cette action est irréversible (suppression logique).",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        if not self.contract_ctrl:
            QMessageBox.warning(self, "Erreur", "Contrôleur contrats indisponible")
            return

        try:
            user_id = getattr(self.user, 'id', 1)

            # Essayer la méthode dédiée 'resilier_contract' ou 'delete_contract'
            if hasattr(self.contract_ctrl, 'resilier_contract'):
                success, message = self.contract_ctrl.resilier_contract(
                    contract_id, user_id
                )
            elif hasattr(self.contract_ctrl, 'delete_contract'):
                success, message = self.contract_ctrl.delete_contract(
                    contract_id, user_id
                )
            else:
                QMessageBox.information(
                    self, "Info",
                    "Aucune méthode 'delete_contract' ou 'resilier_contract' "
                    "n'est disponible dans le contrôleur."
                )
                return

            if success:
                QMessageBox.information(self, "Succès", message or "Contrat résilié")
                self.load_data()
            else:
                QMessageBox.critical(self, "Erreur", message or "Échec de la résiliation")

        except Exception as e:
            QMessageBox.critical(self, "Erreur", str(e))
            import traceback
            traceback.print_exc()

    def _build_avenants_tab(self):
        """Onglet Avenants — liste des avenants avec recherche et filtres"""
        tab = QWidget()
        tab.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── Header ──
        header = QFrame()
        header.setStyleSheet("""
            QFrame { background: transparent; border: none; border-bottom: 1px solid #f1f5f9; }
        """)
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(20, 16, 20, 16)
        h_layout.setSpacing(10)

        # Titre
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        icon = QLabel()
        icon.setPixmap(qta.icon('fa5s.file-signature', color='#8b5cf6').pixmap(QSize(14, 14)))
        title_row.addWidget(icon)
        title_lbl = QLabel("Liste des Avenants")
        title_lbl.setStyleSheet(
            "font-size: 16px; font-weight: 700; color: #0f172a; background: transparent;"
        )
        title_row.addWidget(title_lbl)
        title_row.addStretch()
        h_layout.addLayout(title_row)
        h_layout.addStretch()

        # Recherche
        self.avenant_search = QLineEdit()
        self.avenant_search.setPlaceholderText("Recherche")
        self.avenant_search.setFixedWidth(220)
        self.avenant_search.setStyleSheet("""
            QLineEdit {
                background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px;
                padding: 6px 12px; font-size: 12px; color: #1e293b;
            }
            QLineEdit:focus { border-color: #3b82f6; background: white; }
        """)
        self.avenant_search.textChanged.connect(self._on_avenant_search_changed)
        h_layout.addWidget(self.avenant_search)

        # Filtre type
        self.avenant_type_filter = QComboBox()
        self.avenant_type_filter.addItems([
            "Tous types", "ADMINISTRATIF", "FINANCIER", "RISQUE", "GARANTIE"
        ])
        self.avenant_type_filter.setStyleSheet("""
            QComboBox {
                background: white; border: 1px solid #e2e8f0; border-radius: 8px;
                padding: 6px 10px; font-size: 12px; color: #1e293b; min-width: 150px;
            }
            QComboBox:hover { border-color: #3b82f6; }
            QComboBox::drop-down { border: none; width: 20px; }
            QComboBox::down-arrow {
                image: none; border-left: 4px solid transparent;
                border-right: 4px solid transparent; border-top: 5px solid #64748b;
                margin-right: 6px;
            }
        """)
        self.avenant_type_filter.currentTextChanged.connect(self._on_avenant_filter_changed)
        h_layout.addWidget(self.avenant_type_filter)

        # Filtre statut
        self.avenant_status_filter = QComboBox()
        self.avenant_status_filter.addItems([
            "Tous statuts", "BROUILLON", "VALIDE", "SIGNE", "ANNULE"
        ])
        self.avenant_status_filter.setStyleSheet(self.avenant_type_filter.styleSheet())
        self.avenant_status_filter.currentTextChanged.connect(self._on_avenant_filter_changed)
        h_layout.addWidget(self.avenant_status_filter)

        # Bouton Nouvel avenant
        self.btn_new_avenant = QPushButton("  Nouvel avenant")
        self.btn_new_avenant.setCursor(Qt.PointingHandCursor)
        self.btn_new_avenant.setFixedHeight(34)
        self.btn_new_avenant.setIcon(qta.icon('fa5s.plus-circle', color='white'))
        self.btn_new_avenant.setIconSize(QSize(12, 12))
        self.btn_new_avenant.setStyleSheet("""
            QPushButton {
                background: #8b5cf6; color: white; border: none; border-radius: 8px;
                padding: 6px 14px; font-size: 12px; font-weight: 700; text-align: left;
            }
            QPushButton:hover { background: #7c3aed; }
            QPushButton:pressed { background: #6d28d9; }
        """)
        self.btn_new_avenant.clicked.connect(self.on_new_avenant)
        h_layout.addWidget(self.btn_new_avenant)

        layout.addWidget(header)

        # ── Tableau ──
        self.table_avenants = QTableWidget()
        self.table_avenants.setColumnCount(8)
        self.table_avenants.setHorizontalHeaderLabels([
            "N° Avenant", "Police", "Type", "Date effet",
            "Prime avant", "Prime après", "Statut", "Actions"
        ])
        self.table_avenants.setStyleSheet(self.table.styleSheet())
        self.table_avenants.setAlternatingRowColors(False)
        self.table_avenants.verticalHeader().setVisible(False)
        self.table_avenants.verticalHeader().setDefaultSectionSize(52)
        self.table_avenants.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_avenants.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table_avenants.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_avenants.setShowGrid(False)

        ah = self.table_avenants.horizontalHeader()
        ah.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        ah.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        ah.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        ah.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        ah.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        ah.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        ah.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        ah.setSectionResizeMode(7, QHeaderView.Fixed)
        self.table_avenants.setColumnWidth(7, 60)

        self.table_avenants.itemSelectionChanged.connect(self._on_avenant_selection_changed)
        self.table_avenants.doubleClicked.connect(self._on_avenant_double_clicked)
        self.table_avenants.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table_avenants.customContextMenuRequested.connect(
            self._show_avenant_context_menu
        )

        layout.addWidget(self.table_avenants)

        # ── Pagination ──
        layout.addWidget(self._build_avenant_pagination())

        return tab

    def _build_avenant_pagination(self):
        pagination = QFrame()
        pagination.setStyleSheet("""
            QFrame { background: transparent; border: none; border-top: 1px solid #f1f5f9; }
        """)
        layout = QHBoxLayout(pagination)
        layout.setContentsMargins(20, 12, 20, 12)
        layout.setSpacing(10)
        layout.addStretch()

        self.lbl_pagination_avenant = QLabel("0-0 de 0")
        self.lbl_pagination_avenant.setStyleSheet(
            "color: #64748b; font-size: 12px; background: transparent;"
        )
        layout.addWidget(self.lbl_pagination_avenant)

        self.btn_prev_avenant = QPushButton("  Précédent")
        self.btn_prev_avenant.setCursor(Qt.PointingHandCursor)
        self.btn_prev_avenant.setIcon(qta.icon('fa5s.chevron-left', color='#8b5cf6'))
        self.btn_prev_avenant.setIconSize(QSize(10, 10))
        self.btn_prev_avenant.setStyleSheet("""
            QPushButton {
                background: transparent; border: none; color: #8b5cf6;
                font-size: 12px; font-weight: 600; padding: 4px 8px; text-align: left;
            }
            QPushButton:hover { color: #6d28d9; text-decoration: underline; }
            QPushButton:disabled { color: #cbd5e1; text-decoration: none; }
        """)
        self.btn_prev_avenant.clicked.connect(self._go_prev_avenant_page)
        layout.addWidget(self.btn_prev_avenant)

        self.btn_next_avenant = QPushButton("Suivant  ")
        self.btn_next_avenant.setCursor(Qt.PointingHandCursor)
        self.btn_next_avenant.setIcon(qta.icon('fa5s.chevron-right', color='#8b5cf6'))
        self.btn_next_avenant.setIconSize(QSize(10, 10))
        self.btn_next_avenant.setLayoutDirection(Qt.RightToLeft)
        self.btn_next_avenant.setStyleSheet(self.btn_prev_avenant.styleSheet())
        self.btn_next_avenant.clicked.connect(self._go_next_avenant_page)
        layout.addWidget(self.btn_next_avenant)

        return pagination

    def _fill_avenant_row(self, row: int, a: dict):
        """Remplit une ligne d'avenant"""
        # 0. N° Avenant
        num_item = QTableWidgetItem(a.get('numero_avenant', '-'))
        num_item.setFont(QFont("Segoe UI", 11, QFont.DemiBold))
        num_item.setForeground(QColor("#8b5cf6"))
        num_item.setData(Qt.UserRole, a)
        self.table_avenants.setItem(row, 0, num_item)

        # 1. Police
        self.table_avenants.setItem(row, 1, QTableWidgetItem(a.get('numero_police', '-')))

        # 2. Type
        self.table_avenants.setItem(row, 2, QTableWidgetItem(a.get('type_avenant', '-')))

        # 3. Date effet
        self.table_avenants.setItem(row, 3, QTableWidgetItem(a.get('date_effet', '-')))

        # 4. Prime avant
        pa = float(a.get('prime_avant', 0) or 0)
        pa_item = QTableWidgetItem(f"{pa:,.0f} FCFA".replace(",", " "))
        pa_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.table_avenants.setItem(row, 4, pa_item)

        # 5. Prime après + delta
        pb = float(a.get('prime_apres', 0) or 0)
        delta = float(a.get('delta_prime', 0) or 0)
        sign = "+" if delta > 0 else ""
        pb_item = QTableWidgetItem(
            f"{pb:,.0f} FCFA ({sign}{delta:,.0f})".replace(",", " ")
        )
        pb_item.setFont(QFont("Segoe UI", 11, QFont.DemiBold))
        pb_item.setForeground(QColor("#dc2626" if delta > 0 else "#16a34a" if delta < 0 else "#0f172a"))
        pb_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.table_avenants.setItem(row, 5, pb_item)

        # 6. Statut (badge)
        badge = self._avenant_status_badge(a.get('statut', 'BROUILLON'))
        badge_container = QWidget()
        bl = QHBoxLayout(badge_container)
        bl.setContentsMargins(4, 6, 4, 6)
        bl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        bl.addWidget(badge)
        bl.addStretch()
        self.table_avenants.setCellWidget(row, 6, badge_container)

        # 7. Actions ⋯
        btn = QPushButton()
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedSize(32, 28)
        btn.setIcon(qta.icon('fa5s.ellipsis-h', color='#64748b'))
        btn.setIconSize(QSize(14, 14))
        btn.setStyleSheet("""
            QPushButton {
                background: transparent; border: 1px solid #e2e8f0; border-radius: 6px;
            }
            QPushButton:hover { background: #f1f5f9; border-color: #cbd5e1; }
            QPushButton:pressed { background: #e2e8f0; }
        """)
        btn.clicked.connect(
            lambda checked=False, av=a, b=btn: self._show_avenant_row_menu(av, b)
        )
        wrap = QWidget()
        wl = QHBoxLayout(wrap)
        wl.setContentsMargins(4, 6, 4, 6)
        wl.setAlignment(Qt.AlignCenter)
        wl.addWidget(btn)
        self.table_avenants.setCellWidget(row, 7, wrap)

    def _avenant_status_badge(self, statut: str) -> QLabel:
        """Badge statut spécifique aux avenants"""
        config = {
            'BROUILLON': ("#e2e8f0", "#475569", "Brouillon"),
            'VALIDE':    ("#dbeafe", "#1e40af", "Validé"),
            'SIGNE':     ("#d1fae5", "#065f46", "Signé"),
            'ANNULE':    ("#f1f5f9", "#64748b", "Annulé"),
        }
        bg, fg, label = config.get(statut, ("#e2e8f0", "#475569", statut))
        badge = QLabel(f"  {label}  ")
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(f"""
            QLabel {{
                background: {bg}; color: {fg};
                border-radius: 11px; padding: 3px 8px;
                font-size: 11px; font-weight: 600; border: none;
            }}
        """)
        badge.setFixedHeight(22)
        badge.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        return badge

    # ═══════════════════════════════════════════════════════════
    # AVENANTS — CHARGEMENT / FILTRES
    # ═══════════════════════════════════════════════════════════

    def load_avenants(self):
        """Charge tous les avenants depuis le contrôleur"""
        if not self.avenant_ctrl:
            return
        try:
            self.avenants = self.avenant_ctrl.get_all_avenants(limit=500)
            self._apply_avenant_filters()
            self._update_avenant_stats()
        except Exception as e:
            print(f"❌ Erreur chargement avenants: {e}")
            import traceback
            traceback.print_exc()

    def _on_avenant_search_changed(self, text: str):
        self._av_current_page = 1
        self._apply_avenant_filters()

    def _on_avenant_filter_changed(self, text: str):
        self._av_current_page = 1
        self._apply_avenant_filters()

    def _apply_avenant_filters(self):
        """Applique recherche + filtres type/statut sur self.avenants"""
        avs = list(getattr(self, 'avenants', []))

        # Recherche
        q = self.avenant_search.text().strip().lower() if hasattr(self, 'avenant_search') else ""
        if q:
            avs = [
                a for a in avs
                if q in str(a.get('numero_avenant', '')).lower()
                or q in str(a.get('numero_police', '')).lower()
                or q in str(a.get('motif', '')).lower()
            ]

        # Filtre type
        type_filter = self.avenant_type_filter.currentText() if hasattr(self, 'avenant_type_filter') else "Tous types"
        if type_filter and type_filter != "Tous types":
            avs = [a for a in avs if a.get('type_avenant') == type_filter]

        # Filtre statut
        st_filter = self.avenant_status_filter.currentText() if hasattr(self, 'avenant_status_filter') else "Tous statuts"
        if st_filter and st_filter != "Tous statuts":
            avs = [a for a in avs if a.get('statut') == st_filter]

        self.filtered_avenants = avs
        self._av_total = len(avs)
        self._render_avenant_page()

    def _render_avenant_page(self):
        start = (self._av_current_page - 1) * self._av_per_page
        end = start + self._av_per_page
        page = self.filtered_avenants[start:end]

        self.table_avenants.setRowCount(len(page))
        for i, a in enumerate(page):
            self._fill_avenant_row(i, a)

        if hasattr(self, 'lbl_pagination_avenant'):
            if self._av_total > 0:
                self.lbl_pagination_avenant.setText(
                    f"{start + 1}-{min(end, self._av_total)} de {self._av_total:,}".replace(",", " ")
                )
            else:
                self.lbl_pagination_avenant.setText("0-0 de 0")
        if hasattr(self, 'btn_prev_avenant'):
            self.btn_prev_avenant.setEnabled(self._av_current_page > 1)
        if hasattr(self, 'btn_next_avenant'):
            self.btn_next_avenant.setEnabled(end < self._av_total)

    def _go_prev_avenant_page(self):
        if self._av_current_page > 1:
            self._av_current_page -= 1
            self._render_avenant_page()

    def _go_next_avenant_page(self):
        if self._av_current_page * self._av_per_page < self._av_total:
            self._av_current_page += 1
            self._render_avenant_page()

    def _update_avenant_stats(self):
        """Met à jour la carte stat 'Avenants en cours' (si elle existe)"""
        if not hasattr(self, 'card_avenants'):
            return
        en_cours = sum(
            1 for a in self.avenants
            if a.get('statut') in ('BROUILLON', 'VALIDE')
        )
        for lbl in self.card_avenants.findChildren(QLabel):
            if lbl.objectName() == "stat_value":
                lbl.setText(str(en_cours))
                break

    # ═══════════════════════════════════════════════════════════
    # AVENANTS — SÉLECTION / ACTIONS
    # ═══════════════════════════════════════════════════════════

    def _get_selected_avenant(self) -> Optional[dict]:
        row = self.table_avenants.currentRow()
        if row < 0:
            return None
        item = self.table_avenants.item(row, 0)
        if not item:
            return None
        return item.data(Qt.UserRole)

    def _on_avenant_selection_changed(self):
        """Active le bouton PDF selon la sélection"""
        a = self._get_selected_avenant()
        if hasattr(self, 'btn_pdf_avenant'):
            self.btn_pdf_avenant.setEnabled(a is not None)

    def _on_avenant_double_clicked(self, index):
        row = index.row()
        if row < 0:
            return
        item = self.table_avenants.item(row, 0)
        if item:
            a = item.data(Qt.UserRole)
            if a:
                self._show_avenant_detail(a)

    def on_new_avenant(self):
        """Ouvre le dialogue de création d'un avenant"""
        # ✅ Vérification préalable
        if self.avenant_ctrl is None:
            QMessageBox.critical(
                self, "Erreur",
                "Le contrôleur des avenants n'est pas initialisé.\n\n"
                "Vérifiez que l'application a bien chargé "
                "AvenantController et qu'il est accessible via "
                "controller.avenants ou controller.avenant_controller."
            )
            return

        if self.contract_ctrl is None:
            QMessageBox.critical(
                self, "Erreur",
                "Le contrôleur des contrats n'est pas initialisé."
            )
            return

        try:
            from addons.Automobiles.views.avenant_dialog import AvenantDialog
            dialog = AvenantDialog(
                avenant_controller=self.avenant_ctrl,
                contract_controller=self.contract_ctrl,
                user=self.user,
                parent=self,
                main_controller=self.controller,
            )
            if dialog.exec() == QDialog.Accepted:
                self.load_avenants()
                QMessageBox.information(self, "Succès", "Avenant créé avec succès")
        except ImportError as e:
            QMessageBox.critical(
                self, "Erreur",
                f"Le module AvenantDialog est introuvable :\n{e}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur inattendue :\n{e}")
            import traceback
            traceback.print_exc()

    def _show_avenant_detail(self, a: dict):
        """Ouvre le dialogue de détail de l'avenant"""
        if not a:
            return
        try:
            from addons.Automobiles.views.avenant_detail_dialog import (
                AvenantDetailDialog,
            )
            dialog = AvenantDetailDialog(
                avenant_controller=self.avenant_ctrl,
                avenant_id=a.get('id'),
                user=self.user,
                parent=self,
            )
            dialog.exec()
            # Recharger après fermeture (le statut a pu changer)
            self.load_avenants()
        except Exception as e:
            QMessageBox.critical(
                self, "Erreur",
                f"Impossible d'ouvrir le détail :\n{e}"
            )
            import traceback
            traceback.print_exc()

    def _valider_avenant(self, a: dict):
        if not a:
            return
        reply = QMessageBox.question(
            self, "Validation",
            f"Valider l'avenant {a.get('numero_avenant')} ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        if not self.avenant_ctrl:
            return

        try:
            success, msg = self.avenant_ctrl.valider_avenant(a.get('id'))
            if success:
                QMessageBox.information(self, "Succès", msg or "Avenant validé")
                self.load_avenants()
            else:
                QMessageBox.warning(self, "Erreur", msg)
        except Exception as e:
            QMessageBox.critical(self, "Erreur", str(e))

    def _annuler_avenant(self, a: dict):
        if not a:
            return
        reply = QMessageBox.question(
            self, "Annulation",
            f"Annuler l'avenant {a.get('numero_avenant')} ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        if not self.avenant_ctrl:
            return

        try:
            success, msg = self.avenant_ctrl.annuler_avenant(a.get('id'))
            if success:
                QMessageBox.information(self, "Succès", msg or "Avenant annulé")
                self.load_avenants()
            else:
                QMessageBox.warning(self, "Erreur", msg)
        except Exception as e:
            QMessageBox.critical(self, "Erreur", str(e))

    def _download_avenant_pdf(self, a: dict):
        if not a or not self.avenant_ctrl:
            return
        ok, result = self.avenant_ctrl.generer_document_avenant(a.get('id'))
        if ok:
            from PySide6.QtGui import QDesktopServices
            from PySide6.QtCore import QUrl
            QDesktopServices.openUrl(QUrl.fromLocalFile(result))
        else:
            QMessageBox.critical(self, "Erreur", f"Échec : {result}")

    def _show_avenant_context_menu(self, position):
        row = self.table_avenants.rowAt(position.y())
        if row < 0:
            menu = QMenu(self)
            menu.setStyleSheet(self._menu_style())
            act = menu.addAction(
                qta.icon('fa5s.sync-alt', color='#64748b'), "  Actualiser"
            )
            act.triggered.connect(self.load_avenants)
            menu.exec(self.table_avenants.viewport().mapToGlobal(position))
            return

        item = self.table_avenants.item(row, 0)
        if not item:
            return
        a = item.data(Qt.UserRole)
        if not a:
            return

        self.table_avenants.selectRow(row)
        self._show_avenant_row_menu(a, self.table_avenants.viewport().mapToGlobal(position))

    def _show_avenant_row_menu(self, a: dict, anchor):
        menu = QMenu(self)
        menu.setStyleSheet(self._menu_style())

        statut = a.get('statut', 'BROUILLON')

        act_view = menu.addAction(
            qta.icon('fa5s.eye', color='#64748b'), "  Voir les détails"
        )
        act_view.triggered.connect(lambda: self._show_avenant_detail(a))

        if statut == 'BROUILLON':
            act_valider = menu.addAction(
                qta.icon('fa5s.check-circle', color='#22c55e'), "  Valider l'avenant"
            )
            act_valider.triggered.connect(lambda: self._valider_avenant(a))

        if statut in ('BROUILLON', 'VALIDE'):
            act_annuler = menu.addAction(
                qta.icon('fa5s.ban', color='#ef4444'), "  Annuler l'avenant"
            )
            act_annuler.triggered.connect(lambda: self._annuler_avenant(a))

        menu.addSeparator()

        act_pdf = menu.addAction(
            qta.icon('fa5s.file-pdf', color='#dc2626'), "  Télécharger le PDF"
        )
        act_pdf.triggered.connect(lambda: self._download_avenant_pdf(a))

        if isinstance(anchor, QPushButton):
            menu.exec(anchor.mapToGlobal(anchor.rect().bottomLeft()))
        else:
            menu.exec(anchor)

    # ═══════════════════════════════════════════════════════════
    # SLOTS — RECHERCHE / FILTRE / PAGINATION
    # ═══════════════════════════════════════════════════════════

    def _on_search_changed(self, text: str):
        """Recherche par N° police, souscripteur ou véhicule"""
        self._current_page = 1
        self._apply_filters()

    def _on_filter_change(self, text: str):
        """Filtre par statut (ACTIF, PROFORMAT, etc.)"""
        self._current_page = 1
        self._apply_filters()

    def _apply_filters(self):
        """Applique recherche + filtre statut sur self.contracts → self.filtered_contracts"""
        contracts = list(getattr(self, 'contracts', []))

        # Recherche texte
        query = self.search_input.text().strip().lower() if hasattr(self, 'search_input') else ""
        if query:
            contracts = [
                c for c in contracts
                if query in str(c.get('numero_police', '')).lower()
                or query in str(c.get('owner_name', '')).lower()
                or query in str(c.get('vehicle_plate', '')).lower()
            ]

        # Filtre statut
        status = self.status_filter.currentText() if hasattr(self, 'status_filter') else "Tous"
        if status and status != "Tous":
            contracts = [
                c for c in contracts
                if str(c.get('statut', '')).upper() == status.upper()
            ]

        self.filtered_contracts = contracts
        self._total = len(contracts)
        self._render_table_page()
        self._update_expiring_table()

    def _render_table_page(self):
        """Affiche la page courante dans self.table"""
        start = (self._current_page - 1) * self._per_page
        end = start + self._per_page
        page = self.filtered_contracts[start:end]

        self.table.setRowCount(len(page))
        for i, c in enumerate(page):
            self._fill_contract_row(i, c)

        # Mise à jour de la pagination
        if hasattr(self, 'lbl_pagination'):
            if self._total > 0:
                self.lbl_pagination.setText(
                    f"{start + 1}-{min(end, self._total)} de {self._total:,}".replace(",", " ")
                )
            else:
                self.lbl_pagination.setText("0-0 de 0")
        if hasattr(self, 'btn_prev'):
            self.btn_prev.setEnabled(self._current_page > 1)
        if hasattr(self, 'btn_next'):
            self.btn_next.setEnabled(end < self._total)

    # ═══════════════════════════════════════════════════════════
    # SLOTS — PAGINATION
    # ═══════════════════════════════════════════════════════════

    def _go_prev_page(self):
        if self._current_page > 1:
            self._current_page -= 1
            self._render_table_page()

    def _go_next_page(self):
        if self._current_page * self._per_page < self._total:
            self._current_page += 1
            self._render_table_page()

    def _update_expiring_table(self):
        """Remplit l'onglet Échéances avec les contrats < 30 jours"""
        if not hasattr(self, 'expiring_table'):
            return

        today = datetime.now().date()
        rows = []
        for c in self.filtered_contracts:
            date_fin = c.get('date_fin')
            if not date_fin or date_fin == '-':
                continue
            try:
                end = datetime.strptime(date_fin, "%d/%m/%Y").date()
                delta = (end - today).days
                if 0 <= delta <= 30:
                    rows.append((c, delta))
            except (ValueError, TypeError):
                continue

        rows.sort(key=lambda x: x[1])

        self.expiring_table.setRowCount(len(rows))
        for i, (c, delta) in enumerate(rows):
            self.expiring_table.setItem(
                i, 0, QTableWidgetItem(c.get('numero_police', '-'))
            )
            self.expiring_table.setItem(
                i, 1, QTableWidgetItem(c.get('owner_name', '-'))
            )
            self.expiring_table.setItem(
                i, 2, QTableWidgetItem(c.get('date_fin', '-'))
            )
            days_item = QTableWidgetItem(f"{delta} jours")
            if delta <= 7:
                days_item.setForeground(QColor("#dc2626"))
            elif delta <= 15:
                days_item.setForeground(QColor("#ea580c"))
            self.expiring_table.setItem(i, 3, days_item)

            btn = QPushButton()
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedSize(32, 28)
            btn.setIcon(qta.icon('fa5s.redo', color='#16a34a'))
            btn.setIconSize(QSize(14, 14))
            btn.setToolTip("Renouveler")
            btn.setStyleSheet("""
                QPushButton {
                    background: transparent; border: 1px solid #e2e8f0;
                    border-radius: 6px;
                }
                QPushButton:hover { background: #f1f5f9; border-color: #cbd5e1; }
            """)
            btn.clicked.connect(
                lambda checked=False, contract=c: self.on_renew_contract(contract)
            )
            wrap = QWidget()
            wl = QHBoxLayout(wrap)
            wl.setContentsMargins(4, 6, 4, 6)
            wl.setAlignment(Qt.AlignCenter)
            wl.addWidget(btn)
            self.expiring_table.setCellWidget(i, 4, wrap)

    # ═══════════════════════════════════════════════════════════
    # SLOTS — SÉLECTION & DOUBLE-CLIC
    # ═══════════════════════════════════════════════════════════

    def _on_selection_changed(self):
        """Active/désactive les boutons d'action selon la ligne sélectionnée"""
        row = self.table.currentRow()
        if row < 0:
            self._set_action_buttons_enabled(False, False, False, False, False)
            return

        item = self.table.item(row, 0)
        if not item:
            return
        c = item.data(Qt.UserRole)
        if not c:
            return

        statut = str(c.get('statut', '')).upper()
        est_actif = statut == 'ACTIF'
        est_expirant = self._is_expiring(c)

        self._set_action_buttons_enabled(
            view=True,
            edit=(est_actif or statut == 'PROFORMAT'),
            renew=(est_expirant or statut == 'EXPIRE'),
            cancel=est_actif,
            pdf=True,
        )

    def _set_action_buttons_enabled(self, view, edit, renew, cancel, pdf):
        """Helper : active/désactive les 5 boutons du bas"""
        if hasattr(self, 'btn_view'):
            self.btn_view.setEnabled(view)
        if hasattr(self, 'btn_edit'):
            self.btn_edit.setEnabled(edit)
        if hasattr(self, 'btn_renew'):
            self.btn_renew.setEnabled(renew)
        if hasattr(self, 'btn_cancel'):
            self.btn_cancel.setEnabled(cancel)
        if hasattr(self, 'btn_pdf'):
            self.btn_pdf.setEnabled(pdf)

    def _on_double_clicked(self, index):
        """Double-clic → ouvre le détail"""
        row = index.row()
        if row < 0:
            return
        item = self.table.item(row, 0)
        if not item:
            return
        c = item.data(Qt.UserRole)
        if c:
            self.on_view_contract(c)

    def _is_expiring(self, c: dict) -> bool:
        """Vrai si le contrat expire dans les 30 prochains jours"""
        date_fin = c.get('date_fin')
        if not date_fin or date_fin == '-':
            return False
        try:
            end = datetime.strptime(date_fin, "%d/%m/%Y").date()
            delta = (end - datetime.now().date()).days
            return 0 <= delta <= 30
        except (ValueError, TypeError):
            return False

    # ═══════════════════════════════════════════════════════════
    # SLOTS — MENU CONTEXTUEL TABLEAU
    # ═══════════════════════════════════════════════════════════

    def _show_context_menu(self, position):
        """Clic-droit sur le tableau → menu contextuel complet"""
        row = self.table.rowAt(position.y())
        if row < 0:
            menu = QMenu(self)
            menu.setStyleSheet(self._menu_style())
            act = menu.addAction(
                qta.icon('fa5s.sync-alt', color='#64748b'), "  Actualiser"
            )
            act.triggered.connect(self.load_data)
            menu.exec(self.table.viewport().mapToGlobal(position))
            return

        item = self.table.item(row, 0)
        if not item:
            return
        c = item.data(Qt.UserRole)
        if not c:
            return

        self.table.selectRow(row)
        self._show_row_actions_menu(c, self.table.viewport().mapToGlobal(position))

    # ═══════════════════════════════════════════════════════════════════
    # SLOTS — RECHERCHE / FILTRE / PAGINATION
    # ═══════════════════════════════════════════════════════════════════

    def _on_search_changed(self, text: str):
        """Recherche par N° police, souscripteur ou véhicule"""
        self._current_page = 1
        self._apply_filters()

    def _on_filter_change(self, text: str):
        """Filtre par statut"""
        self._current_page = 1
        self._apply_filters()

    def _apply_filters(self):
        """Applique recherche + filtre statut sur self.contracts"""
        contracts = list(getattr(self, 'contracts', []))

        # Recherche texte
        query = self.search_input.text().strip().lower() if hasattr(self, 'search_input') else ""
        if query:
            contracts = [
                c for c in contracts
                if query in str(c.get('numero_police', '')).lower()
                or query in str(c.get('owner_name', '')).lower()
                or query in str(c.get('vehicle_plate', '')).lower()
            ]

        # Filtre statut
        status = self.status_filter.currentText() if hasattr(self, 'status_filter') else "Tous"
        if status and status != "Tous":
            contracts = [
                c for c in contracts
                if str(c.get('statut', '')).upper() == status.upper()
            ]

        self.filtered_contracts = contracts
        self._total = len(contracts)
        self._render_table_page()
        self._update_expiring_table()

    def _render_table_page(self):
        """Affiche la page courante dans self.table"""
        start = (self._current_page - 1) * self._per_page
        end = start + self._per_page
        page = self.filtered_contracts[start:end]

        self.table.setRowCount(len(page))
        for i, c in enumerate(page):
            self._fill_contract_row(i, c)

        if hasattr(self, 'lbl_pagination'):
            if self._total > 0:
                self.lbl_pagination.setText(
                    f"{start + 1}-{min(end, self._total)} de {self._total:,}".replace(",", " ")
                )
            else:
                self.lbl_pagination.setText("0-0 de 0")
        if hasattr(self, 'btn_prev'):
            self.btn_prev.setEnabled(self._current_page > 1)
        if hasattr(self, 'btn_next'):
            self.btn_next.setEnabled(end < self._total)

    def _go_prev_page(self):
        if self._current_page > 1:
            self._current_page -= 1
            self._render_table_page()

    def _go_next_page(self):
        if self._current_page * self._per_page < self._total:
            self._current_page += 1
            self._render_table_page()

    def _build_pagination(self):
        """Barre de pagination sous le tableau"""
        pagination = QFrame()
        pagination.setStyleSheet("""
            QFrame {
                background: transparent; border: none; border-top: 1px solid #f1f5f9;
            }
        """)
        layout = QHBoxLayout(pagination)
        layout.setContentsMargins(20, 12, 20, 12)
        layout.setSpacing(10)
        layout.addStretch()

        self.lbl_pagination = QLabel("0-0 de 0")
        self.lbl_pagination.setStyleSheet("color: #64748b; font-size: 12px; background: transparent;")
        layout.addWidget(self.lbl_pagination)

        self.btn_prev = QPushButton("  Précédent")
        self.btn_prev.setCursor(Qt.PointingHandCursor)
        self.btn_prev.setIcon(qta.icon('fa5s.chevron-left', color='#3b82f6'))
        self.btn_prev.setIconSize(QSize(10, 10))
        self.btn_prev.setStyleSheet("""
            QPushButton {
                background: transparent; border: none; color: #3b82f6;
                font-size: 12px; font-weight: 600; padding: 4px 8px; text-align: left;
            }
            QPushButton:hover { color: #1d4ed8; text-decoration: underline; }
            QPushButton:disabled { color: #cbd5e1; text-decoration: none; }
        """)
        self.btn_prev.clicked.connect(self._go_prev_page)
        layout.addWidget(self.btn_prev)

        self.btn_next = QPushButton("Suivant  ")
        self.btn_next.setCursor(Qt.PointingHandCursor)
        self.btn_next.setIcon(qta.icon('fa5s.chevron-right', color='#3b82f6'))
        self.btn_next.setIconSize(QSize(10, 10))
        self.btn_next.setLayoutDirection(Qt.RightToLeft)
        self.btn_next.setStyleSheet("""
            QPushButton {
                background: transparent; border: none; color: #3b82f6;
                font-size: 12px; font-weight: 600; padding: 4px 8px; text-align: left;
            }
            QPushButton:hover { color: #1d4ed8; text-decoration: underline; }
            QPushButton:disabled { color: #cbd5e1; text-decoration: none; }
        """)
        self.btn_next.clicked.connect(self._go_next_page)
        layout.addWidget(self.btn_next)

        return pagination

    # ═══════════════════════════════════════════════════════════════════
    # SLOTS — SÉLECTION / DOUBLE-CLIC
    # ═══════════════════════════════════════════════════════════════════

    def _on_selection_changed(self):
        """Active/désactive les boutons d'action selon la ligne sélectionnée"""
        row = self.table.currentRow()
        if row < 0:
            self._set_action_buttons_enabled(False, False, False, False, False)
            return

        item = self.table.item(row, 0)
        if not item:
            return
        c = item.data(Qt.UserRole)
        if not c:
            return

        statut = str(c.get('statut', '')).upper()
        est_actif = statut == 'ACTIF'
        est_expirant = self._is_expiring(c)

        self._set_action_buttons_enabled(
            view=True,
            edit=(est_actif or statut == 'PROFORMAT'),
            renew=(est_expirant or statut == 'EXPIRE'),
            cancel=est_actif,
            pdf=True,
        )

    def _set_action_buttons_enabled(self, view, edit, renew, cancel, pdf):
        """Helper : active/désactive les boutons d'action du bas"""
        if hasattr(self, 'btn_view'):
            self.btn_view.setEnabled(view)
        if hasattr(self, 'btn_edit'):
            self.btn_edit.setEnabled(edit)
        if hasattr(self, 'btn_renew'):
            self.btn_renew.setEnabled(renew)
        if hasattr(self, 'btn_cancel'):
            self.btn_cancel.setEnabled(cancel)
        if hasattr(self, 'btn_pdf'):
            self.btn_pdf.setEnabled(pdf)

    def _on_double_clicked(self, index):
        """Double-clic → ouvre le détail"""
        row = index.row()
        if row < 0:
            return
        item = self.table.item(row, 0)
        if not item:
            return
        c = item.data(Qt.UserRole)
        if c:
            self.on_view_contract(c)

    def _is_expiring(self, c: dict) -> bool:
        """Vrai si le contrat expire dans les 30 prochains jours"""
        date_fin = c.get('date_fin')
        if not date_fin or date_fin == '-':
            return False
        try:
            end = datetime.strptime(date_fin, "%d/%m/%Y").date()
            delta = (end - datetime.now().date()).days
            return 0 <= delta <= 30
        except (ValueError, TypeError):
            return False

    # ═══════════════════════════════════════════════════════════════════
    # MENU CONTEXTUEL
    # ═══════════════════════════════════════════════════════════════════

    def _menu_style(self) -> str:
        return """
            QMenu {
                background: white; border: 1px solid #e2e8f0; border-radius: 10px;
                padding: 6px; min-width: 230px;
            }
            QMenu::item {
                padding: 8px 16px; border-radius: 6px;
                font-size: 12px; color: #1e293b;
            }
            QMenu::item:selected { background: #eff6ff; color: #2563eb; }
            QMenu::item:disabled { color: #94a3b8; }
            QMenu::separator { height: 1px; background: #f1f5f9; margin: 4px 8px; }
        """

    def _show_context_menu(self, position):
        """Clic-droit sur le tableau → menu contextuel"""
        row = self.table.rowAt(position.y())
        if row < 0:
            menu = QMenu(self)
            menu.setStyleSheet(self._menu_style())
            act = menu.addAction(
                qta.icon('fa5s.sync-alt', color='#64748b'), "  Actualiser"
            )
            act.triggered.connect(self.load_data)
            menu.exec(self.table.viewport().mapToGlobal(position))
            return

        item = self.table.item(row, 0)
        if not item:
            return
        c = item.data(Qt.UserRole)
        if not c:
            return

        self.table.selectRow(row)
        self._show_row_actions_menu(c, self.table.viewport().mapToGlobal(position))

    def _show_row_actions_menu(self, c: dict, anchor):
        """
        Menu ⋯ / clic-droit.
        anchor: QPushButton (menu ancré sous le bouton) ou QPoint (clic-droit)
        """
        menu = QMenu(self)
        menu.setStyleSheet(self._menu_style())

        act_view = menu.addAction(
            qta.icon('fa5s.eye', color='#64748b'), "  Voir les détails"
        )
        act_view.triggered.connect(lambda: self.on_view_contract(c))

        act_edit = menu.addAction(
            qta.icon('fa5s.edit', color='#f59e0b'), "  Modifier"
        )
        act_edit.triggered.connect(lambda: self.on_edit_contract(c))

        if self._is_expiring(c) or str(c.get('statut', '')).upper() == 'EXPIRE':
            act_renew = menu.addAction(
                qta.icon('fa5s.redo', color='#22c55e'), "  Renouveler"
            )
            act_renew.triggered.connect(lambda: self.on_renew_contract(c))

        menu.addSeparator()

        act_pdf = menu.addAction(
            qta.icon('fa5s.file-pdf', color='#dc2626'), "  Télécharger la police"
        )
        act_pdf.triggered.connect(lambda: self._download_contract_pdf(c))

        act_pay = menu.addAction(
            qta.icon('fa5s.money-bill-wave', color='#2563eb'), "  Enregistrer un paiement"
        )
        act_pay.triggered.connect(lambda: self._record_payment(c))

        menu.addSeparator()

        act_cancel = menu.addAction(
            qta.icon('fa5s.ban', color='#ef4444'), "  Résilier le contrat"
        )
        act_cancel.triggered.connect(lambda: self.on_delete_contract(c))

        act_copy = menu.addAction(
            qta.icon('fa5s.copy', color='#64748b'), "  Copier le N° de police"
        )
        act_copy.triggered.connect(
            lambda: self._copy_to_clipboard(c.get('numero_police', ''))
        )

        if isinstance(anchor, QPushButton):
            menu.exec(anchor.mapToGlobal(anchor.rect().bottomLeft()))
        else:
            menu.exec(anchor)

    # ═══════════════════════════════════════════════════════════════════
    # ACTIONS — BOUTONS DU BAS
    # ═══════════════════════════════════════════════════════════════════

    def _get_selected_contract(self) -> Optional[dict]:
        """Retourne le contrat sélectionné dans le tableau, ou None"""
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if not item:
            return None
        return item.data(Qt.UserRole)

    def _view_selected(self):
        c = self._get_selected_contract()
        if c:
            self.on_view_contract(c)

    def _edit_selected(self):
        c = self._get_selected_contract()
        if c:
            self.on_edit_contract(c)

    def _renew_selected(self):
        c = self._get_selected_contract()
        if c:
            self.on_renew_contract(c)

    def _cancel_selected(self):
        c = self._get_selected_contract()
        if c:
            self.on_delete_contract(c)

    def _download_selected_pdf(self):
        c = self._get_selected_contract()
        if c:
            self._download_contract_pdf(c)

    # ═══════════════════════════════════════════════════════════════════
    # ACTIONS MÉTIER
    # ═══════════════════════════════════════════════════════════════════

    def _download_contract_pdf(self, c: dict):
        """Génère le PDF de la police d'assurance"""
        police = c.get('numero_police', 'N/A')
        contract_id = c.get('id')

        # Essayer d'appeler le contrôleur s'il a une méthode dédiée
        if hasattr(self.contract_ctrl, 'generer_document_police'):
            try:
                from PySide6.QtGui import QDesktopServices
                from PySide6.QtCore import QUrl

                path = self.contract_ctrl.generer_document_police(contract_id)
                if path:
                    QDesktopServices.openUrl(QUrl.fromLocalFile(path))
                    return
            except Exception as e:
                QMessageBox.critical(
                    self, "Erreur", f"Erreur génération PDF : {e}"
                )
                return

        QMessageBox.information(
            self, "PDF",
            f"Génération PDF pour la police {police}\n"
            f"(méthode 'generer_document_police' à implémenter dans le contrôleur)"
        )

    def _record_payment(self, c: dict):
        """Ouvre le dialogue d'enregistrement de paiement"""
        police = c.get('numero_police', 'N/A')
        contract_id = c.get('id')

        try:
            from addons.Automobiles.views.payment_dialog import PaymentDialog
            dialog = PaymentDialog(contract_id, self.contract_ctrl, self)
            if dialog.exec() == QDialog.Accepted:
                self.load_data()
                QMessageBox.information(self, "Succès", "Paiement enregistré")
        except ImportError:
            QMessageBox.information(
                self, "Paiement",
                f"Enregistrement du paiement pour la police {police}\n"
                f"(dialogue PaymentDialog à créer)"
            )
        except Exception as e:
            QMessageBox.critical(self, "Erreur", str(e))

    def _copy_to_clipboard(self, text: str):
        """Copie dans le presse-papier"""
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(str(text))
        QMessageBox.information(self, "Copié", f"'{text}' copié dans le presse-papier")

    # ═══════════════════════════════════════════════════════════════════
    # ÉCHÉANCES
    # ═══════════════════════════════════════════════════════════════════

    def _update_expiring_table(self):
        """Remplit l'onglet Échéances avec les contrats < 30 jours"""
        if not hasattr(self, 'expiring_table'):
            return

        today = datetime.now().date()
        rows = []
        for c in self.filtered_contracts:
            date_fin = c.get('date_fin')
            if not date_fin or date_fin == '-':
                continue
            try:
                end = datetime.strptime(date_fin, "%d/%m/%Y").date()
                delta = (end - today).days
                if 0 <= delta <= 30:
                    rows.append((c, delta))
            except (ValueError, TypeError):
                continue

        rows.sort(key=lambda x: x[1])

        self.expiring_table.setRowCount(len(rows))
        for i, (c, delta) in enumerate(rows):
            self.expiring_table.setItem(
                i, 0, QTableWidgetItem(c.get('numero_police', '-'))
            )
            self.expiring_table.setItem(
                i, 1, QTableWidgetItem(c.get('owner_name', '-'))
            )
            self.expiring_table.setItem(
                i, 2, QTableWidgetItem(c.get('date_fin', '-'))
            )

            days_item = QTableWidgetItem(f"{delta} jours")
            if delta <= 7:
                days_item.setForeground(QColor("#dc2626"))
            elif delta <= 15:
                days_item.setForeground(QColor("#ea580c"))
            self.expiring_table.setItem(i, 3, days_item)

            btn = QPushButton()
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedSize(32, 28)
            btn.setIcon(qta.icon('fa5s.redo', color='#16a34a'))
            btn.setIconSize(QSize(14, 14))
            btn.setToolTip("Renouveler")
            btn.setStyleSheet("""
                QPushButton {
                    background: transparent; border: 1px solid #e2e8f0;
                    border-radius: 6px;
                }
                QPushButton:hover { background: #f1f5f9; border-color: #cbd5e1; }
                QPushButton:pressed { background: #e2e8f0; }
            """)
            btn.clicked.connect(
                lambda checked=False, contract=c: self.on_renew_contract(contract)
            )
            wrap = QWidget()
            wl = QHBoxLayout(wrap)
            wl.setContentsMargins(4, 6, 4, 6)
            wl.setAlignment(Qt.AlignCenter)
            wl.addWidget(btn)
            self.expiring_table.setCellWidget(i, 4, wrap)