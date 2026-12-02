# addons/Automobiles/views/avenant_detail_dialog.py
"""
Dialogue de détail d'un avenant.

Fonctionnalités :
  - Consultation complète (identité, snapshots avant/après, champs modifiés)
  - Gestion des pièces justificatives (upload, marquage fournie/non fournie)
  - Suivi des paiements liés
  - Workflow : Valider / Signer / Annuler / Générer PDF
  - Affichage de l'état des pièces obligatoires manquantes

Design aligné sur AvenantDialog (header gradient violet, footer actions).
"""

import json
import os
import shutil
from datetime import datetime

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
    QLabel, QLineEdit, QComboBox, QDateEdit, QTextEdit,
    QPushButton, QFrame, QGroupBox, QGraphicsDropShadowEffect,
    QScrollArea, QWidget, QSizePolicy, QMessageBox, QFileDialog,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QTabWidget, QCheckBox,
)
from PySide6.QtCore import Qt, QDate, QSize
from PySide6.QtGui import QColor, QFont

from flask import json
import qtawesome as qta

from addons.Automobiles.models.avenant_models import (
    AvenantType, AvenantStatut,
)


# Libellés des types
AVENANT_TYPE_LABELS = {
    AvenantType.VEHICULE:      "Modification du véhicule",
    AvenantType.ASSURE:        "Modification de l'assuré",
    AvenantType.GARANTIES:     "Modification des garanties",
    AvenantType.USAGE:         "Modification de l'usage",
    AvenantType.PRIME:         "Modification de la prime",
    AvenantType.DUREE:         "Durée (prorogation / suspension)",
    AvenantType.RESILIATION:   "Résiliation / annulation",
    AvenantType.RECTIFICATION: "Rectification",
}

# Libellés des statuts
STATUT_LABELS = {
    "BROUILLON": ("Brouillon", "#e2e8f0", "#475569"),
    "VALIDE":    ("Validé",    "#dbeafe", "#1e40af"),
    "SIGNE":     ("Signé",     "#d1fae5", "#065f46"),
    "ANNULE":    ("Annulé",    "#f1f5f9", "#64748b"),
}

# Dossier de stockage des pièces jointes
PIECES_DIR = os.path.join(
    os.path.expanduser("~"), ".ams_project", "avenant_pieces"
)


class AvenantDetailDialog(QDialog):
    """Dialogue de détail d'un avenant."""

    def __init__(self, avenant_controller, avenant_id, user=None, parent=None):
        super().__init__(parent)
        self.avenant_ctrl = avenant_controller
        self.avenant_id = avenant_id
        self.user = user

        self._detail = None
        self._current_piece_id = None

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumSize(1000, 800)

        self._drag_pos = None

        # Créer le dossier de pièces si nécessaire
        os.makedirs(PIECES_DIR, exist_ok=True)

        self._setup_ui()
        self.load_data()

    # ═══════════════════════════════════════════════════════════════
    # UI
    # ═══════════════════════════════════════════════════════════════

    def _setup_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)

        self.card = QFrame()
        self.card.setObjectName("MainCard")
        self.card.setStyleSheet("""
            QFrame#MainCard {
                background: white;
                border-radius: 20px;
                border: none;
            }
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

    # ───────────────────────────────────────────────────────────────
    # HEADER
    # ───────────────────────────────────────────────────────────────

    def _build_header(self):
        header = QFrame()
        header.setFixedHeight(80)
        header.setStyleSheet("""
            QFrame {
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
        icon_lbl.setPixmap(
            qta.icon('fa5s.file-signature', color='white').pixmap(QSize(26, 26))
        )
        icon_lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_lbl)

        # Titre + numéro
        title_block = QVBoxLayout()
        title_block.setSpacing(2)

        self.title_label = QLabel("AVENANT")
        self.title_label.setStyleSheet("""
            color: white;
            font-size: 17px;
            font-weight: 800;
            letter-spacing: 1px;
        """)
        title_block.addWidget(self.title_label)

        self.subtitle_label = QLabel("")
        self.subtitle_label.setStyleSheet(
            "color: rgba(255,255,255,0.8); font-size: 12px;"
        )
        title_block.addWidget(self.subtitle_label)

        layout.addLayout(title_block)
        layout.addStretch()

        # Badge statut
        self.status_badge = QLabel("—")
        self.status_badge.setAlignment(Qt.AlignCenter)
        self.status_badge.setFixedHeight(28)
        self.status_badge.setStyleSheet("""
            QLabel {
                background: rgba(255,255,255,0.25);
                color: white;
                border-radius: 14px;
                padding: 4px 14px;
                font-size: 11px;
                font-weight: 700;
            }
        """)
        layout.addWidget(self.status_badge)

        # Bouton fermer
        btn_close = QPushButton("✕")
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.setFixedSize(32, 32)
        btn_close.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.2);
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover { background: #ef4444; }
        """)
        btn_close.clicked.connect(self.reject)
        layout.addWidget(btn_close)

        return header

    # ───────────────────────────────────────────────────────────────
    # CONTENU (tabs)
    # ───────────────────────────────────────────────────────────────

    def _build_content(self):
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: none; background: transparent; }
            QTabBar { background: transparent; }
            QTabBar::tab {
                padding: 12px 22px; background-color: transparent; border: none;
                border-bottom: 2px solid transparent; color: #64748b;
                font-size: 12px; font-weight: 600; margin-right: 4px;
            }
            QTabBar::tab:hover { color: #1e293b; }
            QTabBar::tab:selected { color: #8b5cf6; border-bottom: 2px solid #8b5cf6; }
        """)

        self.tabs.addTab(self._build_info_tab(), "  Informations  ")
        self.tabs.addTab(self._build_pieces_tab(), "  Pièces  ")
        self.tabs.addTab(self._build_paiements_tab(), "  Paiements  ")
        self.tabs.addTab(self._build_snapshot_tab(), "  Avant / Après  ")

        layout.addWidget(self.tabs)
        return container

    # ───────────────────────────────────────────────────────────────
    # ONGLET 1 : Informations
    # ───────────────────────────────────────────────────────────────

    def _build_info_tab(self):
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(w)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Grille d'infos
        info_group = QGroupBox("  Informations générales")
        info_group.setStyleSheet(self._group_style())
        grid = QGridLayout(info_group)
        grid.setContentsMargins(24, 20, 24, 20)
        grid.setSpacing(14)

        self.info_labels = {}
        fields = [
            ("N° avenant",       "numero_avenant"),
            ("N° police",        "numero_police"),
            ("Souscripteur",     "owner_name"),
            ("Véhicule",         "vehicle_immat"),
            ("Flotte",           "fleet_code"),
            ("Type d'avenant",   "type_avenant"),
            ("Sous-type",        "sous_type"),
            ("Date d'effet",     "date_effet"),
            ("Date de signature","date_signature"),
            ("Date de création", "created_at"),
            ("Statut",           "statut"),
        ]

        for i, (label, key) in enumerate(fields):
            row, col = i // 2, (i % 2) * 2
            lbl = QLabel(label)
            lbl.setStyleSheet(
                "color: #64748b; font-size: 11px; font-weight: 600;"
            )
            val = QLabel("—")
            val.setStyleSheet(
                "color: #0f172a; font-size: 13px; font-weight: 700;"
            )
            grid.addWidget(lbl, row, col)
            grid.addWidget(val, row, col + 1)
            self.info_labels[key] = val

        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)

        layout.addWidget(info_group)

        # Motif
        motif_group = QGroupBox("  Motif")
        motif_group.setStyleSheet(self._group_style())
        motif_layout = QVBoxLayout(motif_group)
        motif_layout.setContentsMargins(24, 20, 24, 20)

        self.motif_text = QTextEdit()
        self.motif_text.setReadOnly(True)
        self.motif_text.setMinimumHeight(100)
        self.motif_text.setStyleSheet("""
            QTextEdit {
                background: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 10px;
                font-size: 12px;
                color: #1e293b;
            }
        """)
        motif_layout.addWidget(self.motif_text)
        layout.addWidget(motif_group)

        # Impact financier
        fin_group = QGroupBox("  Impact financier")
        fin_group.setStyleSheet(self._group_style())
        fin_grid = QGridLayout(fin_group)
        fin_grid.setContentsMargins(24, 20, 24, 20)
        fin_grid.setSpacing(14)

        fin_labels = [
            ("Prime avant", "prime_avant"),
            ("Prime après", "prime_apres"),
            ("Delta",       "delta_prime"),
        ]
        self.fin_labels = {}
        for i, (label, key) in enumerate(fin_labels):
            lbl = QLabel(label)
            lbl.setStyleSheet(
                "color: #64748b; font-size: 11px; font-weight: 600;"
            )
            val = QLabel("—")
            val.setStyleSheet(
                "color: #0f172a; font-size: 15px; font-weight: 800;"
            )
            fin_grid.addWidget(lbl, 0, i)
            fin_grid.addWidget(val, 1, i)
            self.fin_labels[key] = val

        layout.addWidget(fin_group)
        layout.addStretch()

        return w

    # ───────────────────────────────────────────────────────────────
    # ONGLET 2 : Pièces
    # ───────────────────────────────────────────────────────────────

    def _build_pieces_tab(self):
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(w)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        # Bandeau état des pièces
        self.pieces_status = QLabel("—")
        self.pieces_status.setStyleSheet("""
            QLabel {
                background: #eff6ff;
                border: 1px solid #bfdbfe;
                border-radius: 10px;
                padding: 12px 16px;
                font-size: 12px;
                color: #1e40af;
                font-weight: 600;
            }
        """)
        layout.addWidget(self.pieces_status)

        # Tableau des pièces
        self.table_pieces = QTableWidget()
        self.table_pieces.setColumnCount(5)
        self.table_pieces.setHorizontalHeaderLabels([
            "Pièce", "Obligatoire", "Fournie", "Date réception", "Fichier"
        ])
        self.table_pieces.setStyleSheet("""
            QTableWidget {
                background: white;
                border: 1px solid #e2e8f0;
                border-radius: 10px;
                gridline-color: #f1f5f9;
            }
            QTableWidget::item {
                padding: 10px 8px;
                font-size: 12px;
                color: #1e293b;
            }
            QTableWidget::item:selected { background: #eff6ff; }
            QHeaderView::section {
                background: #f8fafc;
                padding: 10px 8px;
                font-weight: 600;
                font-size: 11px;
                color: #475569;
                border: none;
                border-bottom: 1px solid #e2e8f0;
            }
        """)
        self.table_pieces.verticalHeader().setVisible(False)
        self.table_pieces.verticalHeader().setDefaultSectionSize(44)
        self.table_pieces.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_pieces.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table_pieces.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_pieces.setShowGrid(False)

        h = self.table_pieces.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.Stretch)
        h.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeToContents)

        self.table_pieces.itemSelectionChanged.connect(
            self._on_piece_selection_changed
        )
        layout.addWidget(self.table_pieces, 1)

        # Boutons d'action pièces
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch()

        self.btn_upload_piece = QPushButton("  Uploader le fichier")
        self.btn_upload_piece.setCursor(Qt.PointingHandCursor)
        self.btn_upload_piece.setIcon(qta.icon('fa5s.upload', color='white'))
        self.btn_upload_piece.setIconSize(QSize(12, 12))
        self.btn_upload_piece.setStyleSheet(self._btn_primary_style("#2563eb"))
        self.btn_upload_piece.setEnabled(False)
        self.btn_upload_piece.clicked.connect(self._on_upload_piece)
        btn_row.addWidget(self.btn_upload_piece)

        self.btn_mark_fournie = QPushButton("  Marquer fournie")
        self.btn_mark_fournie.setCursor(Qt.PointingHandCursor)
        self.btn_mark_fournie.setIcon(qta.icon('fa5s.check', color='white'))
        self.btn_mark_fournie.setIconSize(QSize(12, 12))
        self.btn_mark_fournie.setStyleSheet(self._btn_primary_style("#16a34a"))
        self.btn_mark_fournie.setEnabled(False)
        self.btn_mark_fournie.clicked.connect(self._on_mark_fournie)
        btn_row.addWidget(self.btn_mark_fournie)

        self.btn_mark_non_fournie = QPushButton("  Marquer non fournie")
        self.btn_mark_non_fournie.setCursor(Qt.PointingHandCursor)
        self.btn_mark_non_fournie.setIcon(qta.icon('fa5s.times', color='white'))
        self.btn_mark_non_fournie.setIconSize(QSize(12, 12))
        self.btn_mark_non_fournie.setStyleSheet(self._btn_primary_style("#dc2626"))
        self.btn_mark_non_fournie.setEnabled(False)
        self.btn_mark_non_fournie.clicked.connect(self._on_mark_non_fournie)
        btn_row.addWidget(self.btn_mark_non_fournie)

        layout.addLayout(btn_row)

        return w

    # ───────────────────────────────────────────────────────────────
    # ONGLET 3 : Paiements
    # ───────────────────────────────────────────────────────────────

    # def _build_paiements_tab(self):
    #     w = QWidget()
    #     w.setStyleSheet("background: transparent;")
    #     layout = QVBoxLayout(w)
    #     layout.setContentsMargins(24, 24, 24, 24)
    #     layout.setSpacing(12)

    #     self.paiements_status = QLabel("—")
    #     self.paiements_status.setStyleSheet("""
    #         QLabel {
    #             background: #f0fdf4;
    #             border: 1px solid #bbf7d0;
    #             border-radius: 10px;
    #             padding: 12px 16px;
    #             font-size: 12px;
    #             color: #166534;
    #             font-weight: 600;
    #         }
    #     """)
    #     layout.addWidget(self.paiements_status)

    #     self.table_paiements = QTableWidget()
    #     self.table_paiements.setColumnCount(5)
    #     self.table_paiements.setHorizontalHeaderLabels([
    #         "N° reçu", "Montant", "Mode", "Statut", "Date", "Reçu PDF"
    #     ])
    #     self.table_paiements.setStyleSheet(self.table_pieces.styleSheet())
    #     self.table_paiements.verticalHeader().setVisible(False)
    #     self.table_paiements.verticalHeader().setDefaultSectionSize(44)
    #     self.table_paiements.setEditTriggers(QAbstractItemView.NoEditTriggers)
    #     self.table_paiements.setShowGrid(False)

    #     ph = self.table_paiements.horizontalHeader()
    #     ph.setSectionResizeMode(0, QHeaderView.Stretch)
    #     for c in range(1, 5):
    #         ph.setSectionResizeMode(c, QHeaderView.ResizeToContents)

    #     layout.addWidget(self.table_paiements, 1)

    #     # Bouton paiement (si delta > 0 et avenant non encore validé)
    #     btn_row = QHBoxLayout()
    #     btn_row.addStretch()

    #     self.btn_add_paiement = QPushButton("  Enregistrer un paiement")
    #     self.btn_add_paiement.setCursor(Qt.PointingHandCursor)
    #     self.btn_add_paiement.setIcon(
    #         qta.icon('fa5s.money-bill-wave', color='white')
    #     )
    #     self.btn_add_paiement.setIconSize(QSize(12, 12))
    #     self.btn_add_paiement.setStyleSheet(self._btn_primary_style("#2563eb"))
    #     self.btn_add_paiement.clicked.connect(self._on_add_paiement)
    #     btn_row.addWidget(self.btn_add_paiement)

    #     layout.addLayout(btn_row)

    #     return w

    def _build_paiements_tab(self):
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(w)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        self.paiements_status = QLabel("—")
        self.paiements_status.setStyleSheet("""
            QLabel {
                background: #f0fdf4;
                border: 1px solid #bbf7d0;
                border-radius: 10px;
                padding: 12px 16px;
                font-size: 12px;
                color: #166534;
                font-weight: 600;
            }
        """)
        layout.addWidget(self.paiements_status)

        self.table_paiements = QTableWidget()
        self.table_paiements.setColumnCount(6)
        self.table_paiements.setHorizontalHeaderLabels([
            "N° reçu", "Montant", "Mode", "Statut", "Date", "Reçu PDF"
        ])
        self.table_paiements.setStyleSheet("""
            QTableWidget {
                background: white;
                border: 1px solid #e2e8f0;
                border-radius: 10px;
                gridline-color: #f1f5f9;
            }
            QTableWidget::item {
                padding: 10px 8px;
                font-size: 12px;
                color: #1e293b;
            }
            QTableWidget::item:selected { background: #eff6ff; }
            QHeaderView::section {
                background: #f8fafc;
                padding: 10px 8px;
                font-weight: 600;
                font-size: 11px;
                color: #475569;
                border: none;
                border-bottom: 1px solid #e2e8f0;
            }
        """)
        self.table_paiements.verticalHeader().setVisible(False)
        self.table_paiements.verticalHeader().setDefaultSectionSize(44)
        self.table_paiements.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_paiements.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table_paiements.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_paiements.setShowGrid(False)

        ph = self.table_paiements.horizontalHeader()
        ph.setSectionResizeMode(0, QHeaderView.Stretch)
        for c in range(1, 5):
            ph.setSectionResizeMode(c, QHeaderView.ResizeToContents)
        ph.setSectionResizeMode(5, QHeaderView.Fixed)
        self.table_paiements.setColumnWidth(5, 130)

        layout.addWidget(self.table_paiements, 1)

        # Bouton paiement (si delta > 0 et avenant non encore validé)
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.btn_add_paiement = QPushButton("  Enregistrer un paiement")
        self.btn_add_paiement.setCursor(Qt.PointingHandCursor)
        self.btn_add_paiement.setIcon(
            qta.icon('fa5s.money-bill-wave', color='white')
        )
        self.btn_add_paiement.setIconSize(QSize(12, 12))
        self.btn_add_paiement.setStyleSheet(self._btn_primary_style("#2563eb"))
        self.btn_add_paiement.clicked.connect(self._on_add_paiement)
        btn_row.addWidget(self.btn_add_paiement)

        layout.addLayout(btn_row)

        return w


    # ───────────────────────────────────────────────────────────────
    # ONGLET 4 : Snapshot avant / après
    # ───────────────────────────────────────────────────────────────

    def _build_snapshot_tab(self):
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(w)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Avant
        avant_group = QGroupBox("  Avant")
        avant_group.setStyleSheet(self._group_style())
        avant_layout = QVBoxLayout(avant_group)
        avant_layout.setContentsMargins(16, 20, 16, 16)

        self.txt_avant = QTextEdit()
        self.txt_avant.setReadOnly(True)
        self.txt_avant.setStyleSheet(self._code_style("#f8fafc", "#0f172a"))
        avant_layout.addWidget(self.txt_avant)
        layout.addWidget(avant_group)

        # Après
        apres_group = QGroupBox("  Après")
        apres_group.setStyleSheet(self._group_style())
        apres_layout = QVBoxLayout(apres_group)
        apres_layout.setContentsMargins(16, 20, 16, 16)

        self.txt_apres = QTextEdit()
        self.txt_apres.setReadOnly(True)
        self.txt_apres.setStyleSheet(self._code_style("#f0fdf4", "#0f172a"))
        apres_layout.addWidget(self.txt_apres)
        layout.addWidget(apres_group)

        return w

    # ───────────────────────────────────────────────────────────────
    # FOOTER
    # ───────────────────────────────────────────────────────────────

    def _build_footer(self):
        footer = QFrame()
        footer.setFixedHeight(80)
        footer.setStyleSheet("""
            QFrame {
                background: #f8fafc;
                border-top: 1px solid #e2e8f0;
                border-bottom-left-radius: 20px;
                border-bottom-right-radius: 20px;
            }
        """)

        layout = QHBoxLayout(footer)
        layout.setContentsMargins(24, 0, 24, 0)
        layout.setSpacing(10)

        # PDF
        self.btn_pdf = QPushButton("  PDF")
        self.btn_pdf.setCursor(Qt.PointingHandCursor)
        self.btn_pdf.setFixedHeight(40)
        self.btn_pdf.setIcon(qta.icon('fa5s.file-pdf', color='#dc2626'))
        self.btn_pdf.setIconSize(QSize(12, 12))
        self.btn_pdf.setStyleSheet(self._btn_secondary_style())
        self.btn_pdf.clicked.connect(self._on_generate_pdf)
        layout.addWidget(self.btn_pdf)

        layout.addStretch()

        # Annuler (fermer)
        self.btn_close = QPushButton("  Fermer")
        self.btn_close.setCursor(Qt.PointingHandCursor)
        self.btn_close.setFixedHeight(40)
        self.btn_close.setIcon(qta.icon('fa5s.times', color='#64748b'))
        self.btn_close.setIconSize(QSize(12, 12))
        self.btn_close.setStyleSheet(self._btn_secondary_style())
        self.btn_close.clicked.connect(self.reject)
        layout.addWidget(self.btn_close)

        # Annuler avenant
        self.btn_cancel_avenant = QPushButton("  Annuler l'avenant")
        self.btn_cancel_avenant.setCursor(Qt.PointingHandCursor)
        self.btn_cancel_avenant.setFixedHeight(40)
        self.btn_cancel_avenant.setIcon(qta.icon('fa5s.ban', color='white'))
        self.btn_cancel_avenant.setIconSize(QSize(12, 12))
        self.btn_cancel_avenant.setStyleSheet(self._btn_primary_style("#dc2626"))
        self.btn_cancel_avenant.clicked.connect(self._on_cancel_avenant)
        layout.addWidget(self.btn_cancel_avenant)

        # Valider
        self.btn_valider = QPushButton("  Valider")
        self.btn_valider.setCursor(Qt.PointingHandCursor)
        self.btn_valider.setFixedHeight(40)
        self.btn_valider.setIcon(qta.icon('fa5s.check-circle', color='white'))
        self.btn_valider.setIconSize(QSize(12, 12))
        self.btn_valider.setStyleSheet(self._btn_primary_style("#16a34a"))
        self.btn_valider.clicked.connect(self._on_valider)
        layout.addWidget(self.btn_valider)

        # Signer
        self.btn_signer = QPushButton("  Signer")
        self.btn_signer.setCursor(Qt.PointingHandCursor)
        self.btn_signer.setFixedHeight(40)
        self.btn_signer.setIcon(qta.icon('fa5s.signature', color='white'))
        self.btn_signer.setIconSize(QSize(12, 12))
        self.btn_signer.setStyleSheet(self._btn_primary_style("#2563eb"))
        self.btn_signer.clicked.connect(self._on_signer)
        layout.addWidget(self.btn_signer)

        return footer

    # ═══════════════════════════════════════════════════════════════
    # STYLES
    # ═══════════════════════════════════════════════════════════════

    def _group_style(self):
        return """
            QGroupBox {
                font-size: 12px;
                font-weight: 800;
                color: #8b5cf6;
                border: 2px solid #e2e8f0;
                border-radius: 14px;
                margin-top: 12px;
                padding-top: 12px;
                background: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 16px;
                padding: 0 10px;
            }
        """

    def _code_style(self, bg, color):
        return f"""
            QTextEdit {{
                background: {bg};
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 10px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                color: {color};
            }}
        """

    def _btn_primary_style(self, color):
        return f"""
            QPushButton {{
                background: {color};
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: 700;
                text-align: left;
            }}
            QPushButton:hover {{
                background: {color}dd;
            }}
            QPushButton:disabled {{
                background: #cbd5e1;
                color: #94a3b8;
            }}
        """

    def _btn_secondary_style(self):
        return """
            QPushButton {
                background: white;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: 600;
                color: #475569;
                text-align: left;
            }
            QPushButton:hover {
                background: #f1f5f9;
                border-color: #cbd5e1;
                color: #0f172a;
            }
        """

    # ═══════════════════════════════════════════════════════════════
    # CHARGEMENT DES DONNÉES
    # ═══════════════════════════════════════════════════════════════

    def load_data(self):
        """Charge le détail complet de l'avenant"""
        try:
            self._detail = self.avenant_ctrl.get_avenant_detail(self.avenant_id)
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de charger l'avenant :\n{e}")
            self.reject()
            return

        if not self._detail:
            QMessageBox.warning(self, "Introuvable", "Avenant introuvable.")
            self.reject()
            return

        d = self._detail

        # Header
        self.title_label.setText(f"AVENANT {d.get('numero_avenant', '')}")
        self.subtitle_label.setText(
            f"Police {d.get('numero_police', '—')}  ·  "
            f"{d.get('owner_name', '—')}"
        )

        statut = d.get('statut', 'BROUILLON')
        label, bg, fg = STATUT_LABELS.get(statut, (statut, "#e2e8f0", "#475569"))
        self.status_badge.setText(f"  {label}  ")

        # Onglet Informations
        self._fill_info_tab(d)

        # Onglet Pièces
        self._fill_pieces_tab(d)

        # Onglet Paiements
        self._fill_paiements_tab(d)

        # Onglet Snapshot
        self._fill_snapshot_tab(d)

        # Boutons footer
        self._update_action_buttons(statut)

    def _fill_info_tab(self, d):
        # Champs simples
        mapping = {
            "numero_avenant": d.get('numero_avenant', '—'),
            "numero_police":  d.get('numero_police', '—'),
            "owner_name":     d.get('owner_name', '—'),
            "vehicle_immat":  d.get('vehicle_immat', '—'),
            "fleet_code":     d.get('fleet_code', '—'),
            "type_avenant":   AVENANT_TYPE_LABELS.get(
                d.get('type_avenant'), d.get('type_avenant', '—')
            ),
            "sous_type":      d.get('sous_type') or '—',
            "date_effet":     d.get('date_effet', '—'),
            "date_signature": d.get('date_signature') or '—',
            "created_at":     d.get('created_at', '—'),
            "statut":         d.get('statut', '—'),
        }
        for key, val in mapping.items():
            if key in self.info_labels:
                self.info_labels[key].setText(str(val))

        # Motif
        self.motif_text.setPlainText(d.get('motif', '') or 'Aucun motif renseigné.')

        # Finances
        prime_av = float(d.get('prime_avant', 0) or 0)
        prime_ap = float(d.get('prime_apres', 0) or 0)
        delta = float(d.get('delta_prime', 0) or 0)

        self.fin_labels['prime_avant'].setText(
            f"{prime_av:,.0f} FCFA".replace(",", " ")
        )
        self.fin_labels['prime_apres'].setText(
            f"{prime_ap:,.0f} FCFA".replace(",", " ")
        )

        sign = "+" if delta > 0 else ""
        color = "#dc2626" if delta > 0 else "#16a34a" if delta < 0 else "#64748b"
        self.fin_labels['delta_prime'].setText(
            f"{sign}{delta:,.0f} FCFA".replace(",", " ")
        )
        self.fin_labels['delta_prime'].setStyleSheet(
            f"color: {color}; font-size: 15px; font-weight: 800;"
        )

    def _fill_pieces_tab(self, d):
        pieces = d.get('pieces', [])
        self.table_pieces.setRowCount(len(pieces))

        for i, p in enumerate(pieces):
            # Pièce
            lib = p.get('libelle') or p.get('code_piece', '—')
            item = QTableWidgetItem(f"  {lib}")
            item.setData(Qt.UserRole, p)
            self.table_pieces.setItem(i, 0, item)

            # Obligatoire
            obligatoire = self._is_piece_obligatoire(p.get('code_piece'))
            ob_item = QTableWidgetItem("Oui" if obligatoire else "Non")
            ob_item.setTextAlignment(Qt.AlignCenter)
            ob_item.setForeground(QColor("#dc2626" if obligatoire else "#94a3b8"))
            self.table_pieces.setItem(i, 1, ob_item)

            # Fournie
            fournie = p.get('fournie', False)
            fo_item = QTableWidgetItem("✓" if fournie else "✗")
            fo_item.setTextAlignment(Qt.AlignCenter)
            fo_item.setForeground(QColor("#16a34a" if fournie else "#dc2626"))
            fo_item.setFont(QFont("Segoe UI", 12, QFont.Bold))
            self.table_pieces.setItem(i, 2, fo_item)

            # Date réception
            date_rec = p.get('date_reception') or '—'
            self.table_pieces.setItem(i, 3, QTableWidgetItem(date_rec))

            # Fichier
            fichier = p.get('fichier_path')
            if fichier and os.path.exists(fichier):
                f_item = QTableWidgetItem("  Ouvrir")
                f_item.setForeground(QColor("#2563eb"))
                f_item.setData(Qt.UserRole, fichier)
            else:
                f_item = QTableWidgetItem("—")
                f_item.setForeground(QColor("#94a3b8"))
            self.table_pieces.setItem(i, 4, f_item)

        # Bandeau état
        obligatoires = sum(
            1 for p in pieces
            if self._is_piece_obligatoire(p.get('code_piece'))
        )
        fournies_oblig = sum(
            1 for p in pieces
            if self._is_piece_obligatoire(p.get('code_piece'))
            and p.get('fournie', False)
        )

        if obligatoires == 0:
            self.pieces_status.setText(
                "ℹ️  Aucune pièce obligatoire pour ce type d'avenant."
            )
        elif fournies_oblig == obligatoires:
            self.pieces_status.setText(
                f"✅  Toutes les pièces obligatoires sont fournies "
                f"({fournies_oblig}/{obligatoires})."
            )
            self.pieces_status.setStyleSheet("""
                QLabel {
                    background: #f0fdf4; border: 1px solid #bbf7d0;
                    border-radius: 10px; padding: 12px 16px;
                    font-size: 12px; color: #166534; font-weight: 600;
                }
            """)
        else:
            manquantes = obligatoires - fournies_oblig
            self.pieces_status.setText(
                f"⚠️  {manquantes} pièce(s) obligatoire(s) manquante(s) "
                f"({fournies_oblig}/{obligatoires})."
            )
            self.pieces_status.setStyleSheet("""
                QLabel {
                    background: #fef3c7; border: 1px solid #fde68a;
                    border-radius: 10px; padding: 12px 16px;
                    font-size: 12px; color: #92400e; font-weight: 600;
                }
            """)

    # def _fill_paiements_tab(self, d):
    #     paiements = d.get('paiements', [])
    #     self.table_paiements.setRowCount(len(paiements))

    #     total_paye = 0
    #     for i, p in enumerate(paiements):
    #         self.table_paiements.setItem(
    #             i, 0, QTableWidgetItem(p.get('numero_recu', '—'))
    #         )

    #         montant = float(p.get('montant', 0) or 0)
    #         total_paye += montant
    #         m_item = QTableWidgetItem(f"{montant:,.0f} FCFA".replace(",", " "))
    #         m_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
    #         self.table_paiements.setItem(i, 1, m_item)

    #         self.table_paiements.setItem(
    #             i, 2, QTableWidgetItem(p.get('mode_paiement', '—'))
    #         )

    #         statut = p.get('statut', '—')
    #         st_item = QTableWidgetItem(statut)
    #         st_item.setTextAlignment(Qt.AlignCenter)
    #         if statut == 'COMPLETED':
    #             st_item.setForeground(QColor("#16a34a"))
    #         elif statut in ('CANCELLED', 'REFUNDED'):
    #             st_item.setForeground(QColor("#dc2626"))
    #         self.table_paiements.setItem(i, 3, st_item)

    #         self.table_paiements.setItem(
    #             i, 4, QTableWidgetItem(p.get('date_paiement', '—'))
    #         )

    #     # Bandeau
    #     delta = float(d.get('delta_prime', 0) or 0)
    #     if delta <= 0:
    #         self.paiements_status.setText(
    #             "ℹ️  Aucun paiement requis (delta ≤ 0)."
    #         )
    #         self.btn_add_paiement.setEnabled(False)
    #     elif total_paye >= delta:
    #         self.paiements_status.setText(
    #             f"✅  Paiement complet : {total_paye:,.0f} / {delta:,.0f} FCFA."
    #             .replace(",", " ")
    #         )
    #         self.btn_add_paiement.setEnabled(False)
    #     else:
    #         self.paiements_status.setText(
    #             f"⚠️  Paiement partiel : {total_paye:,.0f} / {delta:,.0f} FCFA. "
    #             f"Reste {delta - total_paye:,.0f} FCFA.".replace(",", " ")
    #         )
    #         self.btn_add_paiement.setEnabled(True)

    def _fill_paiements_tab(self, d):
        paiements = d.get('paiements', [])
        self.table_paiements.setRowCount(len(paiements))

        total_paye = 0
        for i, p in enumerate(paiements):
            # 0. N° reçu
            self.table_paiements.setItem(
                i, 0, QTableWidgetItem(p.get('numero_recu', '—'))
            )

            # 1. Montant
            montant = float(p.get('montant', 0) or 0)
            total_paye += montant
            m_item = QTableWidgetItem(f"{montant:,.0f} FCFA".replace(",", " "))
            m_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.table_paiements.setItem(i, 1, m_item)

            # 2. Mode
            mode = p.get('mode_paiement', '—')
            if hasattr(mode, 'value'):
                mode = mode.value
            self.table_paiements.setItem(i, 2, QTableWidgetItem(str(mode)))

            # 3. Statut
            statut = p.get('statut', '—')
            if hasattr(statut, 'value'):
                statut = statut.value
            statut_str = str(statut)
            st_item = QTableWidgetItem(statut_str)
            st_item.setTextAlignment(Qt.AlignCenter)
            if statut_str == 'COMPLETED':
                st_item.setForeground(QColor("#16a34a"))
            elif statut_str in ('CANCELLED', 'REFUNDED'):
                st_item.setForeground(QColor("#dc2626"))
            self.table_paiements.setItem(i, 3, st_item)

            # 4. Date
            self.table_paiements.setItem(
                i, 4, QTableWidgetItem(p.get('date_paiement', '—'))
            )

            # 5. Reçu PDF : bouton Ouvrir ou Générer
            self._build_recu_cell(i, p)

        # Bandeau
        delta = float(d.get('delta_prime', 0) or 0)
        if delta <= 0:
            self.paiements_status.setText(
                "ℹ️  Aucun paiement requis (delta ≤ 0)."
            )
            self.btn_add_paiement.setEnabled(False)
        elif total_paye >= delta:
            self.paiements_status.setText(
                f"✅  Paiement complet : {total_paye:,.0f} / {delta:,.0f} FCFA."
                .replace(",", " ")
            )
            self.btn_add_paiement.setEnabled(False)
        else:
            self.paiements_status.setText(
                f"⚠️  Paiement partiel : {total_paye:,.0f} / {delta:,.0f} FCFA. "
                f"Reste {delta - total_paye:,.0f} FCFA.".replace(",", " ")
            )
            self.btn_add_paiement.setEnabled(True)

    def _fill_snapshot_tab(self, d):
        import json

        avant = d.get('donnees_avant') or {}
        apres = d.get('donnees_apres') or {}

    def pretty(obj):
        try:
            
            return json.dumps(obj, indent=2, ensure_ascii=False, default=str)
        except Exception:
            return str(obj)

        self.txt_avant.setPlainText(pretty(avant) if avant else "—")
        self.txt_apres.setPlainText(pretty(apres) if apres else "—")

    def _build_recu_cell(self, row: int, paiement: dict):
        """
        Construit la cellule « Reçu PDF » :
        - Bouton « Ouvrir » si le reçu existe déjà sur disque.
        - Bouton « Générer » sinon.
        - Bouton « Régénérer » si le reçu existe mais qu'on veut le refaire.
        """
        paiement_id = paiement.get('id')
        recu_path = paiement.get('recu_pdf_path')
        recu_existe = bool(recu_path and os.path.exists(recu_path))

        wrap = QWidget()
        wl = QHBoxLayout(wrap)
        wl.setContentsMargins(4, 6, 4, 6)
        wl.setAlignment(Qt.AlignCenter)

        if recu_existe:
            # Bouton Ouvrir
            btn_open = QPushButton("  Ouvrir")
            btn_open.setCursor(Qt.PointingHandCursor)
            btn_open.setFixedHeight(28)
            btn_open.setIcon(qta.icon('fa5s.file-pdf', color='#1e40af'))
            btn_open.setIconSize(QSize(11, 11))
            btn_open.setStyleSheet("""
                QPushButton {
                    background: #eff6ff; border: 1px solid #bfdbfe;
                    border-radius: 6px; padding: 4px 10px;
                    font-size: 11px; color: #1e40af; font-weight: 600;
                    text-align: left;
                }
                QPushButton:hover { background: #dbeafe; }
            """)
            btn_open.setToolTip(f"Ouvrir le reçu :\n{recu_path}")
            btn_open.clicked.connect(
                lambda checked=False, p=recu_path: self._open_pdf(p)
            )
            wl.addWidget(btn_open)

            # Bouton Régénérer (petit)
            btn_regen = QPushButton()
            btn_regen.setCursor(Qt.PointingHandCursor)
            btn_regen.setFixedSize(26, 28)
            btn_regen.setIcon(qta.icon('fa5s.sync-alt', color='#64748b'))
            btn_regen.setIconSize(QSize(10, 10))
            btn_regen.setStyleSheet("""
                QPushButton {
                    background: white; border: 1px solid #e2e8f0;
                    border-radius: 6px;
                }
                QPushButton:hover { background: #f8fafc; }
            """)
            btn_regen.setToolTip("Régénérer le reçu")
            btn_regen.clicked.connect(
                lambda checked=False, pid=paiement_id: self._generate_recu(pid)
            )
            wl.addWidget(btn_regen)

        else:
            # Bouton Générer
            btn_gen = QPushButton("  Générer")
            btn_gen.setCursor(Qt.PointingHandCursor)
            btn_gen.setFixedHeight(28)
            btn_gen.setIcon(qta.icon('fa5s.file-invoice', color='#64748b'))
            btn_gen.setIconSize(QSize(11, 11))
            btn_gen.setStyleSheet("""
                QPushButton {
                    background: #f8fafc; border: 1px solid #e2e8f0;
                    border-radius: 6px; padding: 4px 10px;
                    font-size: 11px; color: #64748b; font-weight: 600;
                    text-align: left;
                }
                QPushButton:hover { background: #f1f5f9; color: #0f172a; }
            """)
            btn_gen.setToolTip("Générer le reçu PDF")
            btn_gen.clicked.connect(
                lambda checked=False, pid=paiement_id: self._generate_recu(pid)
            )
            wl.addWidget(btn_gen)

        self.table_paiements.setCellWidget(row, 5, wrap)

    def _open_pdf(self, path):
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _generate_recu(self, paiement_id):
        ok, result = self.avenant_ctrl.generer_recu_paiement(paiement_id)
        if ok:
            self._open_pdf(result)
            QMessageBox.information(self, "Reçu généré",
                                    f"Reçu généré :\n{result}")
            self.load_data()
        else:
            QMessageBox.critical(self, "Erreur", result)

    def _update_action_buttons(self, statut):
        """Active/désactive les boutons du footer selon le statut"""
        # PDF toujours dispo
        self.btn_pdf.setEnabled(True)

        # Valider : BROUILLON uniquement
        self.btn_valider.setVisible(statut == 'BROUILLON')

        # Signer : VALIDE uniquement
        self.btn_signer.setVisible(statut == 'VALIDE')

        # Annuler : BROUILLON ou VALIDE
        self.btn_cancel_avenant.setVisible(statut in ('BROUILLON', 'VALIDE'))

    def _is_piece_obligatoire(self, code_piece):
        """Vérifie si une pièce est obligatoire via le référentiel"""
        if not self._detail:
            return False
        type_av = self._detail.get('type_avenant')
        if not type_av:
            return False
        try:
            refs = self.avenant_ctrl.get_pieces_ref_for_type(type_av)
            for r in refs:
                if r.get('code_piece') == code_piece:
                    return r.get('obligatoire', False)
        except Exception:
            pass
        return False

    # ═══════════════════════════════════════════════════════════════
    # ACTIONS — PIÈCES
    # ═══════════════════════════════════════════════════════════════

    def _on_piece_selection_changed(self):
        row = self.table_pieces.currentRow()
        if row < 0:
            self._current_piece_id = None
            self.btn_upload_piece.setEnabled(False)
            self.btn_mark_fournie.setEnabled(False)
            self.btn_mark_non_fournie.setEnabled(False)
            return

        item = self.table_pieces.item(row, 0)
        if not item:
            return
        piece = item.data(Qt.UserRole)
        if not piece:
            return

        self._current_piece_id = piece.get('id')
        self.btn_upload_piece.setEnabled(True)
        self.btn_mark_fournie.setEnabled(not piece.get('fournie', False))
        self.btn_mark_non_fournie.setEnabled(piece.get('fournie', False))

    def _on_upload_piece(self):
        """Sélectionne un fichier et le copie dans le dossier des pièces"""
        if not self._current_piece_id:
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self, "Sélectionner le fichier de la pièce",
            "", "Documents (*.pdf *.jpg *.jpeg *.png *.doc *.docx);;Tous (*.*)"
        )
        if not file_path:
            return

        try:
            # Copier le fichier dans le dossier de stockage
            piece = self._find_current_piece()
            code = piece.get('code_piece', 'piece')
            ext = os.path.splitext(file_path)[1]
            filename = f"av_{self.avenant_id}_{code}_{datetime.now().strftime('%Y%m%d%H%M%S')}{ext}"
            dest = os.path.join(PIECES_DIR, filename)
            shutil.copy2(file_path, dest)

            # Marquer fournie via le contrôleur
            ok, msg = self.avenant_ctrl.mark_piece_fournie(
                self._current_piece_id, dest
            )
            if ok:
                QMessageBox.information(self, "Succès", "Pièce uploadée et marquée fournie.")
                self.load_data()
            else:
                QMessageBox.critical(self, "Erreur", msg)

        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Échec de l'upload :\n{e}")

    def _on_mark_fournie(self):
        if not self._current_piece_id:
            return
        ok, msg = self.avenant_ctrl.mark_piece_fournie(self._current_piece_id)
        if ok:
            self.load_data()
        else:
            QMessageBox.critical(self, "Erreur", msg)

    def _on_mark_non_fournie(self):
        if not self._current_piece_id:
            return
        ok, msg = self.avenant_ctrl.mark_piece_non_fournie(self._current_piece_id)
        if ok:
            self.load_data()
        else:
            QMessageBox.critical(self, "Erreur", msg)

    def _find_current_piece(self):
        if not self._detail:
            return {}
        for p in self._detail.get('pieces', []):
            if p.get('id') == self._current_piece_id:
                return p
        return {}

    # ═══════════════════════════════════════════════════════════════
    # ACTIONS — PAIEMENT
    # ═══════════════════════════════════════════════════════════════

    def _on_add_paiement(self):
        """Ouvre un mini-dialogue pour enregistrer un paiement"""
        if not self._detail:
            return

        delta = float(self._detail.get('delta_prime', 0) or 0)
        if delta <= 0:
            QMessageBox.information(self, "Info", "Aucun paiement requis.")
            return

        # Dialogue simple
        dialog = QDialog(self)
        dialog.setWindowTitle("Enregistrer un paiement")
        dialog.setMinimumWidth(400)
        dialog.setStyleSheet("QDialog { background: white; }")

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        layout.addWidget(QLabel(f"<b>Montant attendu :</b> {delta:,.0f} FCFA"
                                .replace(",", " ")))

        # Montant
        layout.addWidget(QLabel("Montant :"))
        from PySide6.QtWidgets import QDoubleSpinBox
        montant_input = QDoubleSpinBox()
        montant_input.setRange(0, delta)
        montant_input.setValue(delta)
        montant_input.setDecimals(0)
        montant_input.setStyleSheet("""
            QDoubleSpinBox {
                border: 1px solid #e2e8f0; border-radius: 8px;
                padding: 8px 12px; font-size: 13px;
            }
        """)
        layout.addWidget(montant_input)

        # Mode
        layout.addWidget(QLabel("Mode de paiement :"))
        mode_combo = QComboBox()
        mode_combo.addItems([
            "especes", "carte_bancaire", "virement", "cheque",
            "orange_money", "mtn_money", "wave", "depot_bancaire"
        ])
        mode_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #e2e8f0; border-radius: 8px;
                padding: 8px 12px; font-size: 13px;
            }
        """)
        layout.addWidget(mode_combo)

        # Notes
        layout.addWidget(QLabel("Notes (optionnel) :"))
        notes_input = QLineEdit()
        notes_input.setPlaceholderText("Référence, remarque…")
        notes_input.setStyleSheet("""
            QLineEdit {
                border: 1px solid #e2e8f0; border-radius: 8px;
                padding: 8px 12px; font-size: 13px;
            }
        """)
        layout.addWidget(notes_input)

        # Boutons
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        btn_cancel = QPushButton("Annuler")
        btn_cancel.clicked.connect(dialog.reject)
        btn_row.addWidget(btn_cancel)

        btn_ok = QPushButton("Enregistrer")
        btn_ok.setStyleSheet("""
            QPushButton {
                background: #2563eb; color: white; border: none;
                border-radius: 8px; padding: 8px 20px;
                font-size: 13px; font-weight: 700;
            }
            QPushButton:hover { background: #1d4ed8; }
        """)
        btn_ok.clicked.connect(dialog.accept)
        btn_row.addWidget(btn_ok)

        layout.addLayout(btn_row)

        if dialog.exec() == QDialog.Accepted:
            ok, msg = self.avenant_ctrl.create_paiement_for_avenant(
                avenant_id=self.avenant_id,
                montant=montant_input.value(),
                mode_paiement=mode_combo.currentText(),
                notes=notes_input.text().strip(),
            )
            if ok:
                QMessageBox.information(self, "Succès", f"Paiement {msg} enregistré.")
                self.load_data()
            else:
                QMessageBox.critical(self, "Erreur", msg)

    # ═══════════════════════════════════════════════════════════════
    # ACTIONS — WORKFLOW
    # ═══════════════════════════════════════════════════════════════

    def _on_valider(self):
        reply = QMessageBox.question(
            self, "Validation",
            "Valider cet avenant ?\n\n"
            "Les modifications seront appliquées au véhicule/contrat.\n"
            "Cette action est irréversible (utilisez un avenant correctif "
            "en cas d'erreur).",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        ok, msg = self.avenant_ctrl.valider_avenant(self.avenant_id)
        if ok:
            QMessageBox.information(self, "Succès", msg)
            self.load_data()
        else:
            QMessageBox.critical(self, "Erreur", msg)

    def _on_signer(self):
        reply = QMessageBox.question(
            self, "Signature",
            "Signer cet avenant ?\n\n"
            "Le document sera marqué comme signé et ne pourra plus être modifié.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        ok, msg = self.avenant_ctrl.signer_avenant(self.avenant_id)
        if ok:
            QMessageBox.information(self, "Succès", msg)
            self.load_data()
        else:
            QMessageBox.critical(self, "Erreur", msg)

    def _on_cancel_avenant(self):
        from PySide6.QtWidgets import QInputDialog
        motif, ok = QInputDialog.getText(
            self, "Annulation",
            "Motif de l'annulation :",
            QLineEdit.Normal,
            "",
        )
        if not ok:
            return

        reply = QMessageBox.question(
            self, "Confirmation",
            f"Annuler l'avenant ?\n\nMotif : {motif or '(non précisé)'}\n\n"
            "Si l'avenant était validé, les modifications seront annulées.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        ok, msg = self.avenant_ctrl.annuler_avenant(self.avenant_id, motif)
        if ok:
            QMessageBox.information(self, "Succès", msg)
            self.load_data()
        else:
            QMessageBox.critical(self, "Erreur", msg)

    def _on_generate_pdf(self):
        """Génère et ouvre le PDF de l'avenant."""
        ok, result = self.avenant_ctrl.generer_document_avenant(self.avenant_id)
        if ok:
            # Ouvrir le PDF
            from PySide6.QtGui import QDesktopServices
            from PySide6.QtCore import QUrl
            QDesktopServices.openUrl(QUrl.fromLocalFile(result))
            QMessageBox.information(
                self, "PDF généré",
                f"Le document a été généré :\n{result}"
            )
        else:
            QMessageBox.critical(self, "Erreur", f"Échec de la génération :\n{result}")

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