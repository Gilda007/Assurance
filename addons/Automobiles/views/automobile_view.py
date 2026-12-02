# addons/Automobiles/views/automobile_view.py
"""
Vue Gestion du Parc & Flottes - Version améliorée
Design épuré avec couleurs douces et tableaux optimisés
"""

from PySide6.QtWidgets import (
    QDialog, QMessageBox, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QLabel, QTableWidget, QTableWidgetItem, 
    QHeaderView, QFileDialog, QLineEdit, QFrame, QTabWidget,
    QApplication, QComboBox, QDateEdit, QGroupBox,
    QGridLayout, QScrollArea, QMenu, QToolButton, QSplitter,
    QProgressBar, QStatusBar, QCheckBox, QSpinBox
)
from PySide6.QtCore import Qt, QTimer, QMargins, QSize, Signal, QMargins
from PySide6.QtGui import QColor, QFont, QPainter, QAction, QIcon, QShortcut, QKeySequence
from PySide6.QtCharts import QChart, QChartView, QPieSeries, QBarSeries, QBarSet, QBarCategoryAxis, QValueAxis

from addons.Automobiles.views.audit_auto_view import AuditLogDialog
from addons.Automobiles.views.flotte_form_view import FleetForm
from addons.Automobiles.views.automobile_form_view import VehicleForm
from addons.Automobiles.views.vehicle_detail_view import VehicleDetailView
from core.logger import logger
from core.workers.database_worker import async_query
from core.workers.workers_base import async_executor
from core.workers.loading_widget import LoadingOverlay
from core.widgets.global_loader import get_global_loader
from icons import get_icon, get_icon_pixmap, ICONS

import os
from datetime import datetime, timedelta


class VehiculeModuleView(QWidget):
    """Vue améliorée pour la gestion du parc et des flottes"""
    
    vehicle_updated = Signal()
    fleet_updated = Signal()
    
    def __init__(self, controller, current_user):
        super().__init__()
        self.controller = controller
        self.session = getattr(controller, 'session', controller)
        self.current_user = current_user
        self._current_filter = "all"
        self._search_timer = QTimer()
        self._search_timer.setSingleShot(True)
        self._search_timer.timeout.connect(self._apply_search)
        refresh_shortcut = QShortcut(QKeySequence("F5"), self)
        refresh_shortcut.activated.connect(self.refresh_all_data)

        self._vehicles_cache: list = []
        self._fleets_cache: list = []
        self._payment_status_by_vehicle: dict = {}
        
        # Style moderne avec couleurs douces
        self.table_style = """
            QTableWidget {
                background-color: #ffffff;
                border: 1px solid #e8edf2;
                border-radius: 10px;
                gridline-color: transparent;
                alternate-background-color: #fafbfc;
                font-size: 13px;
                padding: 0px;
            }
            QHeaderView::section {
                background-color: #f5f7fa;
                padding: 14px 12px;
                border: none;
                border-bottom: 1px solid #e8edf2;
                font-weight: 600;
                font-size: 11px;
                color: #5a6a7a;
                text-transform: uppercase;
                letter-spacing: 0.3px;
            }
            QTableWidget::item {
                border-bottom: 1px solid #f0f2f5;
                padding: 14px 8px;
                color: #2d3748;
            }
            QTableWidget::item:selected {
                background-color: #ebf4ff;
                color: #2d3748;
            }
            QTableWidget::item:hover {
                background-color: #f7fafc;
            }
            QScrollBar:vertical {
                border: none;
                background: #f0f2f5;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #cbd5e0;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #a0aec0;
            }
        """
        
        self.loading_overlay = LoadingOverlay(self)
        self.setup_ui()
        
        # Chargement initial
        self.load_vehicles_async()
        self.load_fleets_async()
        self.load_dashboard_stats()

    def setup_ui(self):
        """Configure l'interface utilisateur"""
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        self.setStyleSheet("background: #f7f9fc;")
        
        # En-tête épuré
        # self._create_header()
        
        # Barre d'outils
        self._create_toolbar()
        
        # Contenu
        self._create_content()
        
        # Barre de statut
        self._create_status_bar()
    
    def _create_stat_label(self, icon_name, count, label):
        """Crée une étiquette de statistique avec icône"""
        container = QFrame()
        container.setStyleSheet("""
            QFrame {
                background: transparent;
                border: none;
                padding: 4px 8px;
            }
        """)
        
        layout = QHBoxLayout(container)
        layout.setSpacing(8)
        layout.setContentsMargins(0, 0, 0, 0)
        
        icon_label = QLabel()
        icon_label.setPixmap(get_icon_pixmap(icon_name, color='#718096', size=16))
        icon_label.setStyleSheet("background: transparent; border: none;")
        
        text_layout = QVBoxLayout()
        text_layout.setSpacing(0)
        
        count_label = QLabel(count)
        count_label.setStyleSheet("""
            color: #2d3748;
            font-size: 16px;
            font-weight: 700;
            background: transparent;
            border: none;
        """)
        count_label.setObjectName(f"header_{label.lower()}")
        
        name_label = QLabel(label)
        name_label.setStyleSheet("""
            color: #718096;
            font-size: 10px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            background: transparent;
            border: none;
        """)
        
        text_layout.addWidget(count_label)
        text_layout.addWidget(name_label)
        
        layout.addWidget(icon_label)
        layout.addLayout(text_layout)
        
        return container

    def _create_toolbar(self):
        """Crée la barre d'outils"""
        toolbar = QFrame()
        toolbar.setStyleSheet("""
            QFrame {
                background: #ffffff;
                border-bottom: 1px solid #e8edf2;
                padding: 8px 24px;
            }
        """)
        
        layout = QHBoxLayout(toolbar)
        layout.setSpacing(10)
        
        # Boutons d'action
        self.btn_add_vehicle = QPushButton(" Ajouter Véhicule")
        self.btn_add_vehicle.setIcon(get_icon('add', color='white', size=16))
        self.btn_add_vehicle.setIconSize(QSize(16, 16))
        self.btn_add_vehicle.setStyleSheet("""
            QPushButton {
                background: #48bb78;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 18px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background: #38a169;
            }
        """)
        self.btn_add_vehicle.clicked.connect(self.on_add_vehicle_click)
        
        self.btn_add_fleet = QPushButton(" Nouvelle Flotte")
        self.btn_add_fleet.setIcon(get_icon('folder_plus', color='white', size=16))
        self.btn_add_fleet.setIconSize(QSize(16, 16))
        self.btn_add_fleet.setStyleSheet("""
            QPushButton {
                background: #4299e1;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 18px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background: #3182ce;
            }
        """)
        self.btn_add_fleet.clicked.connect(self.on_add_fleet_click)
        
        self.btn_audit = QPushButton(" Audit")
        self.btn_audit.setIcon(get_icon('clipboard_list', color='white', size=16))
        self.btn_audit.setIconSize(QSize(16, 16))
        self.btn_audit.setStyleSheet("""
            QPushButton {
                background: #9f7aea;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 18px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background: #805ad5;
            }
        """)
        self.btn_audit.clicked.connect(self.on_audit_clicked)
        
        layout.addWidget(self.btn_add_vehicle)
        layout.addWidget(self.btn_add_fleet)
        layout.addWidget(self.btn_audit)

        # Séparateur
        sep = QFrame()
        sep.setFrameShape(QFrame.VLine)
        sep.setStyleSheet("background: #e8edf2; max-width: 1px;")
        sep.setFixedWidth(1)
        layout.addWidget(sep)
        
        # ✅ BOUTON D'ACTUALISATION
        self.btn_refresh = QPushButton(" Actualiser")
        self.btn_refresh.setIcon(get_icon('refresh', color='#2d3748', size=16))
        self.btn_refresh.setIconSize(QSize(16, 16))
        self.btn_refresh.setStyleSheet("""
            QPushButton {
                background: #edf2f7;
                color: #2d3748;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 8px 18px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background: #e2e8f0;
            }
            QPushButton:pressed {
                background: #cbd5e0;
            }
        """)
        self.btn_refresh.clicked.connect(self.refresh_all_data)
        layout.addWidget(self.btn_refresh)
        
        # Séparateur
        sep = QFrame()
        sep.setFrameShape(QFrame.VLine)
        sep.setStyleSheet("background: #e8edf2; max-width: 1px;")
        sep.setFixedWidth(1)
        layout.addWidget(sep)
        
        # Filtre
        layout.addWidget(QLabel("Filtre:"))
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["Tous", "Actifs", "Inactifs", "En maintenance"])
        self.filter_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                padding: 6px 12px;
                background: #f7fafc;
                min-width: 120px;
                color: #2d3748;
            }
            QComboBox:hover {
                border-color: #cbd5e0;
            }
        """)
        self.filter_combo.currentTextChanged.connect(self._on_filter_changed)
        layout.addWidget(self.filter_combo)
        
        layout.addStretch()
        
        # Recherche
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Rechercher...")
        self.search_input.setMinimumWidth(250)
        self.search_input.setStyleSheet("""
            QLineEdit {
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                padding: 8px 14px;
                background: #f7fafc;
                color: #2d3748;
            }
            QLineEdit:focus {
                border-color: #4299e1;
                background: #ffffff;
            }
        """)
        self.search_input.textChanged.connect(self._on_search_changed)
        layout.addWidget(self.search_input)
        
        # Export
        self.btn_export = QPushButton(" Export")
        self.btn_export.setIcon(get_icon('export', color='#4a5568', size=16))
        self.btn_export.setIconSize(QSize(16, 16))
        self.btn_export.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: 500;
                color: #4a5568;
            }
            QPushButton:hover {
                background: #f7fafc;
            }
        """)
        self.btn_export.clicked.connect(self._show_export_menu)
        layout.addWidget(self.btn_export)
        
        self.main_layout.addWidget(toolbar)

    def refresh_all_data(self):
        """
        Rafraîchit toutes les données de la vue (véhicules, flottes, statistiques)
        """
        from core.widgets.global_loader import get_global_loader
        
        # Désactiver le bouton pendant l'actualisation
        self.btn_refresh.setEnabled(False)
        self.btn_refresh.setText("Actualisation...")
        
        # ✅ Utiliser les méthodes de chargement existantes (qui utilisent déjà async_query)
        # Ces méthodes sont déjà asynchrones et gèrent l'affichage
        self.load_vehicles_async()
        self.load_fleets_async()
        self.load_dashboard_stats()
        
        # Réactiver le bouton après un court délai (les chargements sont asynchrones)
        def reenable_button():
            # Ne pas recréer le bouton (remplacer l'instance casse les connexions et l'affichage)
            try:
                self.btn_refresh.setEnabled(True)
                self.btn_refresh.setText(" Actualiser")
            except Exception as e:
                logger.exception("Erreur lors de la réactivation du bouton refresh: %s", e)

            # Mettre à jour les labels de statut
            try:
                self.status_label.setText("✅ Données actualisées")
                self.last_update_label.setText(f"Dernière mise à jour: {datetime.now().strftime('%H:%M:%S')}")
            except Exception:
                # Labels peuvent ne pas exister dans certains contextes; ignorer silencieusement
                pass
        
        # Utiliser un timer pour réactiver le bouton (les requêtes asynchrones sont rapides)
        QTimer.singleShot(1500, reenable_button)

    def _create_content(self):
        """Crée le contenu principal"""
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { 
                border: 1px solid #e8edf2; 
                background: #f7f9fc; 
                border-radius: 0px 0px 10px 10px;
            }
            QTabBar::tab {
                background: #edf2f7;
                color: #4a5568;
                padding: 10px 22px;
                border: 1px solid #e8edf2;
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                margin-right: 2px;
                font-weight: 600;
                font-size: 13px;
            }
            QTabBar::tab:selected {
                background: #ffffff;
                color: #2d3748;
                border-bottom-color: #ffffff;
            }
            QTabBar::tab:hover:!selected {
                background: #e2e8f0;
            }
        """)
        
        # Onglet Parc Automobile
        self.tab_vehicules = QWidget()
        self._setup_tab_vehicules()
        
        # Onglet Flottes
        self.tab_flottes = QWidget()
        self._setup_tab_flottes()
        
        # Onglet Statistiques
        self.tab_stats = QWidget()
        self._setup_tab_stats()
        
        self.tabs.addTab(self.tab_vehicules, " Parc Automobile")
        self.tabs.setTabIcon(0, get_icon('car', color='#4a5568', size=16))
        self.tabs.addTab(self.tab_flottes, " Gestion des Flottes")
        self.tabs.setTabIcon(1, get_icon('folder', color='#4a5568', size=16))
        self.tabs.addTab(self.tab_stats, " Statistiques")
        self.tabs.setTabIcon(2, get_icon('chart_bar', color='#4a5568', size=16))            
        
        self.main_layout.addWidget(self.tabs)
    
    def _setup_tab_vehicules(self):
        """Configure l'onglet des véhicules"""
        layout = QVBoxLayout(self.tab_vehicules)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        
        self.table_vehicules = QTableWidget(0, 7)
        self.table_vehicules.setHorizontalHeaderLabels([
            "Plaque", "Marque", "Propriétaire", "Prime Émise", 
            "Valeur Neuve", "Valeur Vénale", "Actions"
        ])
        self.table_vehicules.setStyleSheet(self.table_style)
        self.table_vehicules.horizontalHeader().setStretchLastSection(False)
        self.table_vehicules.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_vehicules.verticalHeader().setDefaultSectionSize(60)
        self.table_vehicules.setMinimumHeight(400)
        
        layout.addWidget(self.table_vehicules)
        self._install_context_menu(
            self.table_vehicules,
            menu_builder=self._create_vehicle_context_menu,
            id_getter=lambda row: (
                self._vehicles_cache[row] if 0 <= row < len(self._vehicles_cache) else None
            ),
        )

        self.table_vehicules.cellDoubleClicked.connect(
            lambda row, _col: self.show_detail_vehicle(self._vehicles_cache[row])
            if 0 <= row < len(self._vehicles_cache) else None
        )
    
    def _setup_tab_flottes(self):
        """Configure l'onglet des flottes"""
        layout = QVBoxLayout(self.tab_flottes)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        
        self.table_flottes = QTableWidget(0, 7)
        self.table_flottes.setHorizontalHeaderLabels([
            "Code", "Nom Flotte", "Propriétaire", "Type Gestion", 
            "Remise (%)", "Date Création", "Actions"
        ])
        self.table_flottes.setStyleSheet(self.table_style)
        self.table_flottes.horizontalHeader().setStretchLastSection(False)
        self.table_flottes.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_flottes.verticalHeader().setDefaultSectionSize(60)
        self.table_flottes.setMinimumHeight(400)
        
        layout.addWidget(self.table_flottes)

        self._install_context_menu(
            self.table_flottes,
            menu_builder=self._create_fleet_context_menu,
            id_getter=lambda row: (
                self._fleets_cache[row] if 0 <= row < len(self._fleets_cache) else None
            ),
        )

        self.table_flottes.cellDoubleClicked.connect(
            lambda row, _col: self.handle_fleet_action(self._fleets_cache[row], "view")
            if 0 <= row < len(self._fleets_cache) else None
        )
    
    def _setup_tab_stats(self):
        """Configure l'onglet des statistiques"""
        layout = QVBoxLayout(self.tab_stats)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setStyleSheet("background: transparent; border: none;")
        
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setSpacing(16)
        
        # Grille de stats
        stats_grid = QGridLayout()
        stats_grid.setSpacing(12)
        
        stats_data = [
            ("total_vehicles", "car", "Total Véhicules", "0", "#4299e1"),
            ("active_vehicles", "check_circle", "Véhicules Actifs", "0", "#48bb78"),
            ("total_contracts", "file_document", "Contrats", "0", "#9f7aea"),
            ("total_clients", "users", "Clients", "0", "#ed8936"),
        ]
        
        self.stat_cards = {}
        for i, (key, icon, title, value, color) in enumerate(stats_data):
            card = self._create_stat_card(icon, title, value, color)
            stats_grid.addWidget(card, i // 2, i % 2)
            self.stat_cards[key] = card
        
        content_layout.addLayout(stats_grid)
        
        # Graphiques
        charts_layout = QHBoxLayout()
        charts_layout.setSpacing(16)
        
        self.status_chart = self._create_status_chart()
        charts_layout.addWidget(self.status_chart, 1)
        
        self.brand_chart = self._create_brand_chart()
        charts_layout.addWidget(self.brand_chart, 1)
        
        content_layout.addLayout(charts_layout)
        
        scroll.setWidget(content)
        layout.addWidget(scroll)
    
    def _create_stat_card(self, icon_name, title, value, color):
        """Crée une carte de statistique avec icône"""
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background: {color}08;
                border: 1px solid {color}20;
                border-radius: 10px;
                padding: 14px;
            }}
        """)
        
        layout = QHBoxLayout(card)
        layout.setSpacing(14)
        
        icon_label = QLabel()
        icon_label.setPixmap(get_icon_pixmap(icon_name, color=color, size=28))
        icon_label.setStyleSheet("background: transparent; border: none;")
        
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)
        
        value_label = QLabel(value)
        value_label.setStyleSheet(f"""
            font-size: 22px;
            font-weight: 700;
            color: {color};
            background: transparent;
            border: none;
        """)
        value_label.setObjectName(f"stat_{title.lower().replace(' ', '_')}")
        
        title_label = QLabel(title)
        title_label.setStyleSheet("""
            font-size: 12px;
            color: #718096;
            background: transparent;
            border: none;
        """)
        
        text_layout.addWidget(value_label)
        text_layout.addWidget(title_label)
        
        layout.addWidget(icon_label)
        layout.addLayout(text_layout)
        layout.addStretch()
        
        return card

    def _create_status_chart(self):
        """Crée un graphique des statuts"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: #ffffff;
                border-radius: 10px;
                border: 1px solid #e8edf2;
                padding: 16px;
            }
        """)
        
        layout = QVBoxLayout(card)
        
        title = QLabel(" Statut des véhicules")
        title.setPixmap(get_icon_pixmap('chart_bar', color='#2d3748', size=18))
        title.setStyleSheet("""
            font-weight: 600;
            font-size: 14px;
            color: #2d3748;
            background: transparent;
            border: none;
        """)
        layout.addWidget(title)
        
        # Graphique à barres horizontal
        series = QBarSeries()
        
        bar_set = QBarSet("Statut")
        bar_set.append([80, 15, 5])
        bar_set.setColor(QColor("#4299e1"))
        
        series.append(bar_set)
        series.setBarWidth(0.6)
        
        chart = QChart()
        chart.addSeries(series)
        chart.setBackgroundVisible(False)
        
        axis_x = QBarCategoryAxis()
        axis_x.append(["Actifs", "Maintenance", "Inactifs"])
        chart.addAxis(axis_x, Qt.AlignBottom)
        series.attachAxis(axis_x)
        
        axis_y = QValueAxis()
        axis_y.setRange(0, 100)
        chart.addAxis(axis_y, Qt.AlignLeft)
        series.attachAxis(axis_y)
        
        chart.legend().setVisible(False)
        chart.setMargins(QMargins(5, 5, 5, 5))
        
        view = QChartView(chart)
        view.setRenderHint(QPainter.Antialiasing)
        view.setStyleSheet("background: transparent; border: none;")
        view.setMinimumHeight(180)
        
        layout.addWidget(view)
        
        return card
    
    def _create_brand_chart(self):
        """Crée un graphique des marques"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: #ffffff;
                border-radius: 10px;
                border: 1px solid #e8edf2;
                padding: 16px;
            }
        """)
        
        layout = QVBoxLayout(card)
        
        title = QLabel(" Marques principales")
        title.setPixmap(get_icon_pixmap('car', color='#2d3748', size=18))
        title.setStyleSheet("""
            font-weight: 600;
            font-size: 14px;
            color: #2d3748;
            background: transparent;
            border: none;
        """)
        layout.addWidget(title)
        
        # Camembert des marques
        series = QPieSeries()
        series.append("Toyota", 25)
        series.append("Renault", 20)
        series.append("Peugeot", 18)
        series.append("Mercedes", 15)
        series.append("Autres", 22)
        
        colors = ["#4299e1", "#48bb78", "#ed8936", "#9f7aea", "#a0aec0"]
        for i, slice in enumerate(series.slices()):
            slice.setColor(QColor(colors[i % len(colors)]))
            slice.setLabelVisible(True)
            slice.setLabel(f"{slice.value()}%")
        
        chart = QChart()
        chart.addSeries(series)
        chart.setBackgroundVisible(False)
        chart.legend().setAlignment(Qt.AlignBottom)
        chart.setMargins(QMargins(5, 5, 5, 5))
        
        view = QChartView(chart)
        view.setRenderHint(QPainter.Antialiasing)
        view.setStyleSheet("background: transparent; border: none;")
        view.setMinimumHeight(180)
        
        layout.addWidget(view)
        
        return card
    
    def _create_status_bar(self):
        """Crée une barre de statut"""
        status_bar = QFrame()
        status_bar.setStyleSheet("""
            QFrame {
                background: #ffffff;
                border-top: 1px solid #e8edf2;
                padding: 6px 24px;
            }
        """)
        
        layout = QHBoxLayout(status_bar)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.status_label = QLabel(" Statut des véhicules")
        self.status_label.setStyleSheet("""
            color: #718096;
            font-size: 13px;
            background: transparent;
            border: none;
        """)
        
        self.last_update_label = QLabel(f"Dernière mise à jour: {datetime.now().strftime('%H:%M:%S')}")
        self.last_update_label.setStyleSheet("""
            color: #a0aec0;
            font-size: 11px;
            background: transparent;
            border: none;
        """)
        
        layout.addWidget(self.status_label)
        layout.addStretch()
        layout.addWidget(self.last_update_label)
        
        self.main_layout.addWidget(status_bar)
    
    def _create_fleet_actions_menu(self, fleet):
        """Crée un menu d'actions pour les flottes"""
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background: white;
                border: 1px solid #e8edf2;
                border-radius: 8px;
                padding: 4px;
            }
            QMenu::item {
                padding: 8px 20px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background: #ebf4ff;
            }
        """)
        
        view_action = QAction(" Voir détails", self)
        view_action.setIcon(get_icon('view', color='#2d3748', size=14))
        view_action.triggered.connect(lambda: self.handle_fleet_action(fleet, "view"))
        menu.addAction(view_action)
        
        edit_action = QAction(" Modifier", self)
        edit_action.setIcon(get_icon('edit', color='#2d3748', size=14))
        edit_action.triggered.connect(lambda: self.handle_fleet_action(fleet, "edit"))
        menu.addAction(edit_action)
        
        print_action = QAction(" Imprimer état", self)
        print_action.setIcon(get_icon('printer', color='#2d3748', size=14))
        print_action.triggered.connect(lambda: self.on_print_fleet_click(fleet))
        menu.addAction(print_action)
        
        return menu
    
    def _show_export_menu(self):
        """Affiche le menu d'export"""
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background: white;
                border: 1px solid #e8edf2;
                border-radius: 8px;
                padding: 4px;
            }
            QMenu::item {
                padding: 8px 20px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background: #ebf4ff;
            }
        """)
        
        export_csv = QAction(" Exporter en CSV", self)
        export_csv.setIcon(get_icon('file_csv', color='#2d3748', size=14))
        export_csv.triggered.connect(lambda: self._export_data("csv"))
        menu.addAction(export_csv)
        
        export_excel = QAction(" Exporter en Excel", self)
        export_excel.setIcon(get_icon('file_excel', color='#2d3748', size=14))
        export_excel.triggered.connect(lambda: self._export_data("excel"))
        menu.addAction(export_excel)
        
        export_pdf = QAction(" Exporter en PDF", self)
        export_pdf.setIcon(get_icon('file_pdf', color='#2d3748', size=14))
        export_pdf.triggered.connect(lambda: self._export_data("pdf"))
        menu.addAction(export_pdf)
        
        menu.exec_(self.btn_export.mapToGlobal(self.btn_export.rect().bottomLeft()))
    
    def _export_data(self, format_type):
        """Exporte les données"""
        try:
            path, _ = QFileDialog.getSaveFileName(
                self,
                f"Exporter les données ({format_type.upper()})",
                f"parc_auto_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{format_type}",
                f"{format_type.upper()} (*.{format_type})"
            )
            
            if path:
                QMessageBox.information(self, "Succès", f"Données exportées vers {path}")
                
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Erreur d'export: {e}")
    
    def _on_filter_changed(self, filter_text):
        """Gère le changement de filtre"""
        self._current_filter = filter_text.lower()
        self._apply_search()
    
    def _on_search_changed(self):
        """Gère le changement de recherche"""
        self._search_timer.stop()
        self._search_timer.start(300)
    
    def _apply_search(self):
        """Applique la recherche et les filtres"""
        search_text = self.search_input.text().lower()
        filter_text = self._current_filter
        
        for row in range(self.table_vehicules.rowCount()):
            show = True
            
            if filter_text != "tous":
                status_item = self.table_vehicules.item(row, 4)
                if status_item:
                    status = status_item.text().lower()
                    if filter_text == "actifs" and status != "actif":
                        show = False
                    elif filter_text == "inactifs" and status != "inactif":
                        show = False
                    elif filter_text == "en maintenance" and status != "en maintenance":
                        show = False
            
            if show and search_text:
                match = False
                for col in range(self.table_vehicules.columnCount() - 1):
                    item = self.table_vehicules.item(row, col)
                    if item and search_text in item.text().lower():
                        match = True
                        break
                show = match
            
            self.table_vehicules.setRowHidden(row, not show)
    
    # ========================================================================
    # MÉTHODES DE CHARGEMENT
    # ========================================================================
    
    def load_vehicles_async(self):
        """Charge les véhicules"""
        async_query.execute(
            self.controller.vehicles.get_all_vehicles,
            on_finished=self._on_vehicles_loaded,
            on_error=self._on_load_error,
            show_loader=True,
            loader_message="Chargement des véhicules..."
        )
    
    # def _on_vehicles_loaded(self, vehicles):
    #     """Callback après chargement des véhicules"""
    #     self._vehicles_cache = list(vehicles)
    #     self._display_vehicles(vehicles)
    #     self._update_stats(vehicles)
    #     self.last_update_label.setText(f"Dernière mise à jour: {datetime.now().strftime('%H:%M:%S')}")

    def _on_vehicles_loaded(self, vehicles):
        """Callback après chargement des véhicules."""
        self._vehicles_cache = list(vehicles)

        # ✅ Charger les statuts de paiement pour ces véhicules
        vehicle_ids = [v.id for v in vehicles if getattr(v, 'id', None)]
        if vehicle_ids:
            self._load_payment_status_sync(vehicle_ids)
        else:
            self._payment_status_by_vehicle = {}

        self._display_vehicles(vehicles)
        self._update_stats(vehicles)
        self.last_update_label.setText(
            f"Dernière mise à jour: {datetime.now().strftime('%H:%M:%S')}"
        )


    def _load_payment_status_sync(self, vehicle_ids: list):
        """
        Récupère en synchrone l'état de paiement par véhicule.
        La requête est légère (jointure simple sur Contrat), on reste en synchrone
        pour ne pas complexifier le flux asynchrone déjà utilisé pour le tableau.
        """
        try:
            from core.database import SessionLocal
            from addons.Automobiles.controllers.paiement_controller import PaymentController

            session = SessionLocal()
            try:
                ctrl = PaymentController(session)
                self._payment_status_by_vehicle = ctrl.get_payment_status_by_vehicle_ids(vehicle_ids)
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Erreur chargement statuts paiement: {e}")
            self._payment_status_by_vehicle = {}

    def _display_vehicles(self, vehicles):
        """Affiche les véhicules"""
        self.table_vehicules.setRowCount(0)
        
        for row_idx, vehicle in enumerate(vehicles):
            self.table_vehicules.insertRow(row_idx)
            
            self.table_vehicules.setItem(row_idx, 0, QTableWidgetItem(str(vehicle.immatriculation)))
            self.table_vehicules.setItem(row_idx, 1, QTableWidgetItem(str(vehicle.marque)))
            
            owner_name = vehicle.owner.nom if vehicle.owner else "N/A"
            self.table_vehicules.setItem(row_idx, 2, QTableWidgetItem(owner_name))
            
            price = getattr(vehicle, 'prime_emise', 0) or 0
            self.table_vehicules.setItem(row_idx, 3, QTableWidgetItem(f"{price:,.0f} FCFA".replace(",", " ")))
            
            valeur_neuf = getattr(vehicle, 'valeur_neuf', 0) or 0
            self.table_vehicules.setItem(row_idx, 4, QTableWidgetItem(f"{valeur_neuf:,.0f}".replace(",", " ")))
            
            valeur_venale = getattr(vehicle, 'valeur_venale', 0) or 0
            self.table_vehicules.setItem(row_idx, 5, QTableWidgetItem(f"{valeur_venale:,.0f}".replace(",", " ")))
            
            self._set_vehicle_actions(row_idx, vehicle)
        
        self.table_vehicules.resizeColumnsToContents()
        self._apply_search()
   
    def _set_vehicle_actions(self, row, vehicle):
        """Crée les boutons d'action avec icônes"""
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignCenter)
        
        # ✅ Bouton Voir
        view_btn = QPushButton()
        view_btn.setIcon(get_icon('eye', color='#2d3748', size=16))
        view_btn.setIconSize(QSize(16, 16))
        view_btn.setFixedSize(32, 32)
        view_btn.setToolTip("Voir les détails")
        view_btn.setStyleSheet("""
            QPushButton {
                background: #ebf4ff;
                border-radius: 6px;
                border: none;
            }
            QPushButton:hover {
                background: #4299e1;
            }
            QPushButton:hover QIcon {
                color: white;
            }
        """)
        view_btn.clicked.connect(lambda: self.show_detail_vehicle(vehicle))
        
        
        # ✅ Bouton Modifier
        edit_btn = QPushButton()
        edit_btn.setIcon(get_icon('pen', color='#2d3748', size=14))
        edit_btn.setIconSize(QSize(14, 14))
        edit_btn.setFixedSize(32, 32)
        edit_btn.setToolTip("Modifier")
        edit_btn.setStyleSheet("""
            QPushButton {
                background: #fefcbf;
                border-radius: 6px;
                border: none;
            }
            QPushButton:hover {
                background: #ecc94b;
            }
            QPushButton:hover QIcon {
                color: white;
            }
        """)
        edit_btn.clicked.connect(lambda: self.on_edit_vehicle(vehicle))

        status = self._payment_status_by_vehicle.get(vehicle.id, {})
        is_solde = status.get('is_solde', False)

        if not is_solde:
            paiement_btn = QPushButton()
            paiement_btn.setIcon(get_icon('credit_card', color='#2d3748', size=14))
            paiement_btn.setIconSize(QSize(14, 14))
            paiement_btn.setFixedSize(32, 32)
            paiement_btn.setToolTip("Effectuer un paiement")
            paiement_btn.setStyleSheet("""
                QPushButton {
                    background: #fefcbf;
                    border-radius: 6px;
                    border: none;
                }
                QPushButton:hover {
                    background: #ecc94b;
                }
            """)
            paiement_btn.clicked.connect(lambda: self.on_payment_vehicle(vehicle))
            layout.addWidget(paiement_btn)
            
        # ✅ Bouton Supprimer
        delete_btn = QPushButton()
        delete_btn.setIcon(get_icon('delete', color='#2d3748', size=14))
        delete_btn.setIconSize(QSize(14, 14))
        delete_btn.setFixedSize(32, 32)
        delete_btn.setToolTip("Archiver")
        delete_btn.setStyleSheet("""
            QPushButton {
                background: #fed7d7;
                border-radius: 6px;
                border: none;
            }
            QPushButton:hover {
                background: #fc8181;
            }
            QPushButton:hover QIcon {
                color: white;
            }
        """)
        delete_btn.clicked.connect(lambda: self.on_delete_vehicle(vehicle))
        
        layout.addWidget(view_btn)
        layout.addWidget(edit_btn)
        layout.addWidget(delete_btn)
        
        self.table_vehicules.setCellWidget(row, 6, container)

    def load_fleets_async(self):
        """Charge les flottes"""
        async_query.execute(
            self.controller.fleets.get_all_fleets,
            on_finished=self._on_fleets_loaded,
            on_error=self._on_load_error,
            show_loader=True,
            loader_message="Chargement des flottes..."
        )
    
    def _on_fleets_loaded(self, fleets):
        """Callback après chargement des flottes"""
        self._fleets_cache = list(fleets)
        self._display_fleets(fleets)
    
    def _display_fleets(self, fleets):
        """Affiche les flottes"""
        self.table_flottes.setRowCount(0)
        
        for row, fleet in enumerate(fleets):
            self.table_flottes.insertRow(row)
            
            self.table_flottes.setItem(row, 0, QTableWidgetItem(str(fleet.code_flotte or "")))
            self.table_flottes.setItem(row, 1, QTableWidgetItem(str(fleet.nom_flotte or "")))
            
            owner_name = fleet.owner.nom if fleet.owner else "N/A"
            self.table_flottes.setItem(row, 2, QTableWidgetItem(owner_name))
            
            self.table_flottes.setItem(row, 3, QTableWidgetItem(str(fleet.type_gestion or "")))
            
            remise = f"{fleet.remise_flotte}%" if fleet.remise_flotte else "0%"
            self.table_flottes.setItem(row, 4, QTableWidgetItem(remise))
            
            date_str = fleet.created_at.strftime("%d/%m/%Y") if fleet.created_at else "---"
            self.table_flottes.setItem(row, 5, QTableWidgetItem(date_str))
            
            self._set_fleet_actions(row, fleet)
        
        self.table_flottes.resizeColumnsToContents()
  
    def _set_fleet_actions(self, row, fleet):
        """Crée les boutons d'action pour une flotte avec icônes"""
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignCenter)
        
        # ✅ Bouton Voir
        view_btn = QPushButton()
        view_btn.setIcon(get_icon('eye', color='#2d3748', size=16))
        view_btn.setIconSize(QSize(16, 16))
        view_btn.setFixedSize(32, 32)
        view_btn.setToolTip("Voir les détails")
        view_btn.setStyleSheet("""
            QPushButton {
                background: #ebf4ff;
                border-radius: 6px;
                border: none;
            }
            QPushButton:hover {
                background: #4299e1;
            }
        """)
        view_btn.clicked.connect(lambda: self.handle_fleet_action(fleet, "view"))
        
        # ✅ Bouton Modifier
        edit_btn = QPushButton()
        edit_btn.setIcon(get_icon('pen', color='#2d3748', size=14))
        edit_btn.setIconSize(QSize(14, 14))
        edit_btn.setFixedSize(32, 32)
        edit_btn.setToolTip("Modifier")
        edit_btn.setStyleSheet("""
            QPushButton {
                background: #fefcbf;
                border-radius: 6px;
                border: none;
            }
            QPushButton:hover {
                background: #ecc94b;
            }
        """)
        edit_btn.clicked.connect(lambda: self.handle_fleet_action(fleet, "edit"))
        
        # ✅ Bouton Imprimer
        print_btn = QPushButton()
        print_btn.setIcon(get_icon('printer', color='#2d3748', size=14))
        print_btn.setIconSize(QSize(14, 14))
        print_btn.setFixedSize(32, 32)
        print_btn.setToolTip("Imprimer l'état")
        print_btn.setStyleSheet("""
            QPushButton {
                background: #c6f6d5;
                border-radius: 6px;
                border: none;
            }
            QPushButton:hover {
                background: #48bb78;
            }
        """)
        print_btn.clicked.connect(lambda: self.on_print_fleet_click(fleet))
        
        # ✅ Bouton Plus
        more_btn = QPushButton("⋯")
        more_btn.setFixedSize(32, 32)
        more_btn.setToolTip("Plus d'actions")
        more_btn.setStyleSheet("""
            QPushButton {
                background: #edf2f7;
                border-radius: 6px;
                font-size: 16px;
                font-weight: bold;
                border: none;
                color: #2d3748;
            }
            QPushButton:hover {
                background: #a0aec0;
                color: white;
            }
        """)
        more_btn.clicked.connect(lambda: self._show_fleet_menu(fleet, more_btn))
        
        layout.addWidget(view_btn)
        layout.addWidget(edit_btn)
        layout.addWidget(print_btn)
        layout.addWidget(more_btn)
        
        self.table_flottes.setCellWidget(row, 6, container)

    def _show_fleet_menu(self, fleet, button):
        """Affiche le menu contextuel"""
        menu = self._create_fleet_actions_menu(fleet)
        menu.exec_(button.mapToGlobal(button.rect().bottomLeft()))
    
    def _update_stats(self, vehicles):
        """Met à jour les statistiques"""
        total = len(vehicles)
        active = sum(1 for v in vehicles if getattr(v, 'statut', '') == 'ACTIF')
        
        for label in self.findChildren(QLabel):
            if label.objectName() == "header_véhicules":
                label.setText(str(total))
            elif label.objectName() == "header_actifs":
                label.setText(str(active))
    
    def _on_load_error(self, error):
        """Gère les erreurs de chargement"""
        QMessageBox.warning(self, "Erreur", f"Erreur de chargement: {error}")
    
    def load_dashboard_stats(self):
        """Charge les statistiques"""
        try:
            if hasattr(self.controller, 'vehicles'):
                stats = self.controller.vehicles.get_vehicle_stats()
                self._update_dashboard_stats(stats)
        except Exception as e:
            logger.error(f"Erreur chargement stats: {e}")
    
    def _update_dashboard_stats(self, stats):
        """Met à jour les statistiques"""
        try:
            if "total_vehicles" in self.stat_cards:
                self._update_stat_card("total_vehicles", stats.get('total', 0))
            if "active_vehicles" in self.stat_cards:
                self._update_stat_card("active_vehicles", stats.get('active', 0))
        except Exception as e:
            logger.error(f"Erreur mise à jour stats: {e}")
    
    def _update_stat_card(self, key, value):
        """Met à jour une carte statistique"""
        if key in self.stat_cards:
            card = self.stat_cards[key]
            for label in card.findChildren(QLabel):
                if label.objectName().startswith("stat_"):
                    label.setText(str(value))
                    break
    
    # ========================================================================
    # ACTIONS
    # ========================================================================
    
    def on_add_vehicle_click(self):
        """Ajout d'un véhicule"""
        contacts = self.controller.fleets.get_all_contacts_for_combo()
        dialog = VehicleForm(
            controller=self.controller,
            contacts_list=contacts,
            current_user=getattr(self, 'current_user', None),
            mode="add"
        )
        if dialog.exec():
            self.load_vehicles_async()
    
    def on_add_fleet_click(self):
        """Ajout d'une flotte"""
        contacts = self.controller.fleets.get_all_contacts_for_combo()
        compagnies = self.controller.fleets.get_all_compagnies_for_combo()
        
        dialog = FleetForm(
            controller=self.controller,
            current_fleet=None,
            mode="add",
            contacts_list=contacts,
            compagnies_list=compagnies
        )
        if dialog.exec():
            self.load_fleets_async()
    
    def handle_fleet_action(self, fleet, mode):
        """Gère les actions sur les flottes"""
        if not fleet:
            return
        
        contacts = self.controller.fleets.get_all_contacts_for_combo()
        compagnies = self.controller.fleets.get_all_compagnies_for_combo()
        
        dialog = FleetForm(
            controller=self.controller,
            current_fleet=fleet,
            mode=mode,
            contacts_list=contacts,
            compagnies_list=compagnies
        )
        
        if dialog.exec():
            self.load_fleets_async()
    
    def on_print_fleet_click(self, fleet):
        """Imprime l'état d'une flotte"""
        if not fleet:
            return
        
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Enregistrer l'État de Couverture de Flotte",
            f"ETAT_COUVERTURE_{fleet.nom_flotte}_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
            "Documents PDF (*.pdf)"
        )
        
        if path:
            QMessageBox.information(self, "Succès", f"PDF généré: {path}")
    
    def on_audit_clicked(self):
        """Ouvre le journal d'audit"""
        dialog = AuditLogDialog(controller=self.controller.vehicles, parent=self)
        dialog.exec()
    
    def on_edit_vehicle(self, vehicle):
        """Modifie un véhicule"""
        from core.widgets.global_loader import get_global_loader
        loader = get_global_loader()
        loader.show_loading("Chargement du véhicule...")
        
        def load_vehicle():
            from core.database import SessionLocal
            session = SessionLocal()
            try:
                from addons.Automobiles.controllers.automobile_controller import VehicleController
                vehicle_ctrl = VehicleController(session)
                return vehicle_ctrl.get_vehicle_with_relations_cached(vehicle.id)
            finally:
                session.close()
        
        def on_loaded(vehicle_with_relations):
            loader.hide_loading()
            if not vehicle_with_relations:
                QMessageBox.warning(self, "Erreur", "Impossible de charger le véhicule.")
                return
            
            dialog = VehicleForm(
                controller=self.controller,
                vehicle_to_edit=vehicle_with_relations,
                current_user=getattr(self, 'current_user', None),
                mode="edit"
            )
            if dialog.exec():
                self.load_vehicles_async()
        
        async_query.execute(
            load_vehicle,
            on_finished=on_loaded,
            on_error=self._on_load_error,
            show_loader=False
        )
    
    def on_delete_vehicle(self, vehicle):
        """Supprime un véhicule"""
        confirm = QMessageBox.question(
            self, "Confirmation",
            f"Souhaitez-vous vraiment archiver le véhicule {vehicle.immatriculation} ?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if confirm == QMessageBox.Yes:
            get_global_loader().show_loading("Archivage en cours...")
            
            def delete():
                user_id = getattr(self.current_user, 'id', 1)
                return self.controller.vehicles.deactivate_vehicle(vehicle.id, user_id)
            
            async_query.execute(
                delete,
                on_finished=lambda result: self._on_delete_finished(result, vehicle),
                on_error=self._on_load_error
            )
    
    def _on_delete_finished(self, result, vehicle):
        """Callback après suppression"""
        get_global_loader().hide_loading()
        success, message = result
        if success:
            QMessageBox.information(self, "Succès", f"Véhicule {vehicle.immatriculation} archivé")
            self.load_vehicles_async()
        else:
            QMessageBox.critical(self, "Erreur", message)
    
    def show_detail_vehicle(self, vehicle):
        """Affiche les détails d'un véhicule"""
        get_global_loader().show_loading("Chargement des détails...")
        
        def load_details():
            from core.database import SessionLocal
            session = SessionLocal()
            try:
                from addons.Automobiles.controllers.automobile_controller import VehicleController
                vehicle_ctrl = VehicleController(session)
                # print(f'voici les informations sur le véhicule: {vehicle_ctrl.get_vehicle_details_data(vehicle.id)}')
                return vehicle_ctrl.get_vehicle_details_data(vehicle.id)
            finally:
                session.close()
        
        def on_loaded(data):
            get_global_loader().hide_loading()
            if not data:
                QMessageBox.warning(self, "Erreur", "Impossible de charger les détails.")
                return
            
            dialog = QDialog(self)
            dialog.setWindowTitle(f"Fiche Véhicule : {data['immatriculation']}")
            dialog.setMinimumSize(950, 750)
            
            layout = QVBoxLayout(dialog)
            layout.setContentsMargins(0, 0, 0, 0)
            
            detail_view = VehicleDetailView(vehicle_data=data, controller=self.controller)
            layout.addWidget(detail_view)
            
            if hasattr(detail_view, 'btn_back'):
                detail_view.btn_back.clicked.connect(dialog.close)
            
            dialog.exec()
        
        async_query.execute(
            load_details,
            on_finished=on_loaded,
            on_error=self._on_load_error,
            show_loader=False
        )
    
    # def on_payment_vehicle(self, vehicle):
    #     """
    #     Flux de paiement pour un véhicule :
    #         1. Récupère le contrat + le montant dû (prime_totale_ttc)
    #         2. Attribue / confirme le numéro de police via PoliceNumberSelector
    #         3. Ouvre le dialogue de paiement (montant, mode, référence)
    #         4. Enregistre via PaymentController.create_payment
    #     """
    #     from addons.Automobiles.controllers.paiement_controller import PaymentController
    #     from addons.Automobiles.views.police_number_selector import PoliceNumberSelector
    #     from addons.Automobiles.views.payment_dialog import PaymentDialog
    #     from core.database import SessionLocal
    #     from core.widgets.global_loader import get_global_loader
    #     from core.workers.database_worker import async_query

    #     if not vehicle or not getattr(vehicle, 'id', None):
    #         QMessageBox.warning(self, "Erreur", "Véhicule invalide.")
    #         return

    #     get_global_loader().show_loading("Récupération du contrat...")

    #     # ------------------------------------------------------------------
    #     # 1) Charger le contrat + montant dû
    #     # ------------------------------------------------------------------
    #     def fetch():
    #         session = SessionLocal()
    #         try:
    #             ctrl = PaymentController(session)
    #             return ctrl.get_total_paiement_for_vehicle(vehicle.id)
    #         finally:
    #             session.close()

    #     def on_loaded(payment_info):
    #         get_global_loader().hide_loading()

    #         if not payment_info or not payment_info.get('has_contract'):
    #             QMessageBox.information(
    #                 self, "Aucun contrat",
    #                 f"Aucun contrat n'est associé au véhicule {vehicle.immatriculation}.\n\n"
    #                 f"Créez d'abord un contrat pour ce véhicule."
    #             )
    #             return

    #         if payment_info.get('is_solde'):
    #             QMessageBox.information(
    #                 self, "Contrat soldé",
    #                 f"Le contrat {payment_info['numero_police']} est déjà entièrement payé.\n"
    #                 f"Prime totale : {payment_info['prime_totale_ttc']:,.0f} FCFA\n"
    #                 f"Payé : {payment_info['montant_paye']:,.0f} FCFA".replace(",", " ")
    #             )
    #             self.load_vehicles_async()
    #             return

    #         contrat = payment_info['contrat']
    #         compagnie_id = getattr(contrat, 'compagnie_id', None) or \
    #                     getattr(vehicle, 'compagny_id', None)

    #         if not compagnie_id:
    #             QMessageBox.warning(
    #                 self, "Compagnie manquante",
    #                 "Impossible de déterminer la compagnie du contrat.\n"
    #                 "Attribuez d'abord une compagnie au véhicule/contrat."
    #             )
    #             return

    #         # --------------------------------------------------------------
    #         # 2) Étape 1 : Attribuer/confirmer le numéro de police
    #         # --------------------------------------------------------------
    #         # Si le contrat a déjà un numéro de police, on saute cette étape
    #         # (l'utilisateur pourra le modifier dans le dialogue si besoin)
    #         existing_police = (contrat.numero_police or '').strip()

    #         if existing_police:
    #             _open_payment_dialog(vehicle, payment_info, existing_police)
    #             return

    #         selector = PoliceNumberSelector(
    #             controller=self.controller,   # ✅ contrôleur principal
    #             compagnie_id=compagnie_id,
    #             parent=self
    #         )

    #         def on_police_selected(numero_attribue, numero_police_complet):
    #             """Callback après choix du numéro de police."""
    #             # Persister le numéro sur le contrat
    #             session = SessionLocal()
    #             try:
    #                 from addons.Automobiles.models.contract_models import Contrat
    #                 c = session.query(Contrat).filter(Contrat.id == contrat.id).first()
    #                 if c:
    #                     c.numero_police = numero_police_complet
    #                     session.commit()
    #                 payment_info['numero_police'] = numero_police_complet
    #                 payment_info['contrat'] = c or contrat
    #             except Exception as e:
    #                 session.rollback()
    #                 QMessageBox.critical(
    #                     self, "Erreur",
    #                     f"Impossible d'enregistrer le numéro de police : {e}"
    #                 )
    #                 return
    #             finally:
    #                 session.close()

    #             _open_payment_dialog(vehicle, payment_info, numero_police_complet)

    #         selector.number_selected.connect(on_police_selected)
    #         selector.exec()

    #     # ------------------------------------------------------------------
    #     # 3) Étape 2 : Dialogue de paiement
    #     # ------------------------------------------------------------------
    #     def _open_payment_dialog(vehicle_obj, payment_info, numero_police):
    #         session = SessionLocal()
    #         try:
    #             ctrl = PaymentController(session)
    #             # On force le numéro de police courant dans les infos
    #             payment_info = dict(payment_info)
    #             payment_info['numero_police'] = numero_police
    #             # Recharger le contrat dans cette nouvelle session
    #             from addons.Automobiles.models.contract_models import Contrat
    #             contrat_id = payment_info.get('contrat_id') or \
    #                         getattr(payment_info.get('contrat'), 'id', None)
    #             if contrat_id:
    #                 payment_info['contrat'] = session.query(Contrat).filter(
    #                     Contrat.id == contrat_id
    #                 ).first()

    #             dlg = PaymentDialog(
    #                 controller=ctrl,
    #                 vehicle=vehicle_obj,
    #                 payment_info=payment_info,
    #                 current_user=self.current_user,
    #                 parent=self,
    #                 vehicle_controller=self.controller,   # ✅ contrôleur principal
    #                 compagnie_id=compagnie_id,
    #             )
    #             dlg.payment_saved.connect(lambda _info: self.load_vehicles_async())
    #             dlg.exec()
    #         finally:
    #             session.close()

    #     def on_error(err):
    #         get_global_loader().hide_loading()
    #         QMessageBox.critical(self, "Erreur", f"Erreur de chargement: {err}")

    #     async_query.execute(fetch, on_finished=on_loaded, on_error=on_error,
    #                         show_loader=False)

    def on_payment_vehicle(self, vehicle):
        """
        Ouvre le dialogue de paiement.
        Le numéro de police est calculé automatiquement dans PaymentDialog
        (même logique que PoliceNumberSelector, en lecture seule).
        """
        from addons.Automobiles.controllers.paiement_controller import PaymentController
        from addons.Automobiles.views.payment_dialog import PaymentDialog
        from core.database import SessionLocal
        from core.widgets.global_loader import get_global_loader
        from core.workers.database_worker import async_query

        if not vehicle or not getattr(vehicle, 'id', None):
            QMessageBox.warning(self, "Erreur", "Véhicule invalide.")
            return

        get_global_loader().show_loading("Récupération du contrat...")

        def fetch():
            session = SessionLocal()
            try:
                ctrl = PaymentController(session)
                return ctrl.get_total_paiement_for_vehicle(vehicle.id)
            finally:
                session.close()

        def on_loaded(payment_info):
            get_global_loader().hide_loading()

            if not payment_info or not payment_info.get('has_contract'):
                QMessageBox.information(
                    self, "Aucun contrat",
                    f"Aucun contrat associé au véhicule {vehicle.immatriculation}.\n\n"
                    f"Créez d'abord un contrat pour ce véhicule."
                )
                return

            if payment_info.get('is_solde'):
                QMessageBox.information(
                    self, "Contrat soldé",
                    f"Le contrat {payment_info['numero_police']} est déjà entièrement payé.\n"
                    f"Prime totale : {payment_info['prime_totale_ttc']:,.0f} FCFA\n"
                    f"Payé : {payment_info['montant_paye']:,.0f} FCFA".replace(",", " ")
                )
                self.load_vehicles_async()
                return

            contrat = payment_info['contrat']
            compagnie_id = (
                getattr(contrat, 'compagnie_id', None)
                or getattr(vehicle, 'compagny_id', None)
            )

            if not compagnie_id and not payment_info.get('numero_police'):
                QMessageBox.warning(
                    self, "Compagnie manquante",
                    "Impossible de déterminer la compagnie pour attribuer un numéro de police.\n"
                    "Attribuez une compagnie au véhicule/contrat."
                )
                return

            session = SessionLocal()
            try:
                ctrl = PaymentController(session)
                dialog = PaymentDialog(
                    controller=ctrl,
                    vehicle=vehicle,
                    payment_info=payment_info,
                    current_user=self.current_user,
                    parent=self,
                    vehicle_controller=self.controller,   # ✅ contrôleur principal
                    compagnie_id=compagnie_id,            # ✅ pour la plage de polices
                )
                dialog.payment_saved.connect(lambda _info: self.load_vehicles_async())
                dialog.exec()
            finally:
                session.close()

        def on_error(err):
            get_global_loader().hide_loading()
            QMessageBox.critical(self, "Erreur", f"Erreur de chargement: {err}")

        async_query.execute(fetch, on_finished=on_loaded, on_error=on_error,
                            show_loader=False)

    def refresh_data(self):
        """Rafraîchit toutes les données"""
        self.load_vehicles_async()
        self.load_fleets_async()
        self.load_dashboard_stats()

    def _install_context_menu(self, table: QTableWidget, menu_builder, id_getter):
        """
        Installe un menu contextuel (clic droit) sur un QTableWidget.

        :param table: Le tableau cible
        :param menu_builder: callable(row_item) -> QMenu   (construit le menu pour l'objet de la ligne)
        :param id_getter: callable(row) -> objet métier    (récupère l'objet associé à la ligne depuis self.*)
        """
        table.setContextMenuPolicy(Qt.CustomContextMenu)

        def show_menu(pos):
            index = table.indexAt(pos)
            if not index.isValid():
                # Clic droit dans le vide → menu "ajouter"
                empty_menu = QMenu(table)
                empty_menu.setStyleSheet(self._menu_style())
                if table is self.table_vehicules:
                    act = empty_menu.addAction(get_icon('add', color='#2d3748', size=14), "Ajouter un véhicule")
                    act.triggered.connect(self.on_add_vehicle_click)
                else:
                    act = empty_menu.addAction(get_icon('folder_plus', color='#2d3748', size=14), "Créer une flotte")
                    act.triggered.connect(self.on_add_fleet_click)
                empty_menu.exec_(table.viewport().mapToGlobal(pos))
                return

            row = index.row()
            obj = id_getter(row)
            if obj is None:
                return

            # Sélectionner visuellement la ligne cliquée
            table.selectRow(row)

            menu = menu_builder(obj)
            menu.exec_(table.viewport().mapToGlobal(pos))

        table.customContextMenuRequested.connect(show_menu)

    def _menu_style(self) -> str:
        return """
            QMenu {
                background: white;
                border: 1px solid #e8edf2;
                border-radius: 8px;
                padding: 4px;
            }
            QMenu::item {
                padding: 8px 20px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background: #ebf4ff;
            }
            QMenu::separator {
                height: 1px;
                background: #e8edf2;
                margin: 4px 8px;
            }
        """
    
    def _create_vehicle_context_menu(self, vehicle) -> QMenu:
        """Menu contextuel pour un véhicule."""
        menu = QMenu(self)
        menu.setStyleSheet(self._menu_style())

        # --- Consultation ---
        view_action = menu.addAction(get_icon('eye', color='#2d3748', size=14), "Voir les détails")
        view_action.triggered.connect(lambda: self.show_detail_vehicle(vehicle))

        edit_action = menu.addAction(get_icon('pen', color='#2d3748', size=14), "Modifier")
        edit_action.triggered.connect(lambda: self.on_edit_vehicle(vehicle))

        menu.addSeparator()

        # --- Copier ---
        copy_plate = menu.addAction(get_icon('copy', color='#2d3748', size=14), "Copier la plaque")
        copy_plate.triggered.connect(
            lambda: QApplication.clipboard().setText(str(vehicle.immatriculation))
        )

        menu.addSeparator()

        # --- Zone dangereuse ---
        delete_action = menu.addAction(
            get_icon('delete', color='#e53e3e', size=14), "Archiver le véhicule"
        )
        delete_action.triggered.connect(lambda: self.on_delete_vehicle(vehicle))

        return menu

    def _create_fleet_context_menu(self, fleet) -> QMenu:
        """Menu contextuel pour une flotte (remplace _create_fleet_actions_menu)."""
        menu = QMenu(self)
        menu.setStyleSheet(self._menu_style())

        view_action = menu.addAction(get_icon('eye', color='#2d3748', size=14), "Voir les détails")
        view_action.triggered.connect(lambda: self.handle_fleet_action(fleet, "view"))

        edit_action = menu.addAction(get_icon('pen', color='#2d3748', size=14), "Modifier")
        edit_action.triggered.connect(lambda: self.handle_fleet_action(fleet, "edit"))

        print_action = menu.addAction(
            get_icon('printer', color='#2d3748', size=14), "Imprimer l'état de couverture"
        )
        print_action.triggered.connect(lambda: self.on_print_fleet_click(fleet))

        menu.addSeparator()

        copy_code = menu.addAction(get_icon('copy', color='#2d3748', size=14), "Copier le code flotte")
        copy_code.triggered.connect(
            lambda: QApplication.clipboard().setText(str(fleet.code_flotte or ""))
        )

        return menu

    def closeEvent(self, event):
        """Nettoie les ressources"""
        self._search_timer.stop()
        super().closeEvent(event)