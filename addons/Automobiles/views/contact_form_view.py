# contact_form_view.py
import cv2
import os
import uuid 
from datetime import datetime
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, 
    QComboBox, QPushButton, QLabel, QFrame, QGridLayout, 
    QScrollArea, QDateEdit, QMessageBox, QWidget,
    QSplitter, QSizePolicy, QStackedWidget, QGroupBox,
    QFormLayout, QListWidget
)
from PySide6.QtCore import Qt, QTimer, QSize, QDate, Signal, QPropertyAnimation, QEasingCurve, QRegularExpression
from PySide6.QtGui import QImage, QPixmap, QColor, QFont, QIcon, QPalette, QRegularExpressionValidator
from addons.Automobiles.utils.countries import COUNTRIES
from addons.Automobiles.utils.cities import CITIES_BY_COUNTRY



class ContactForm(QDialog):
    """Formulaire professionnel de gestion des contacts"""
    
    contact_saved = Signal(object)
    
    # Styles prédéfinis
    STYLE = """
        QDialog {
            background: transparent;
        }
        QLabel {
            color: #1e293b;
            font-weight: 500;
            font-size: 12px;
        }
        QLabel#required {
            color: #ef4444;
        }
        QLabel#section_title {
            color: #2563eb;
            font-weight: 700;
            font-size: 13px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            border-bottom: 2px solid #e2e8f0;
            padding-bottom: 6px;
            margin-top: 4px;
        }
        QLineEdit, QComboBox, QDateEdit {
            background: #ffffff;
            border: 1.5px solid #e2e8f0;
            border-radius: 8px;
            padding: 9px 14px;
            color: #0f172a;
            font-size: 13px;
            min-height: 22px;
        }
        QLineEdit:focus, QComboBox:focus, QDateEdit:focus {
            border-color: #2563eb;
            background: #f8faff;
        }
        QLineEdit:disabled, QComboBox:disabled {
            background: #f1f5f9;
            color: #94a3b8;
        }
        QLineEdit#readonly {
            background: #f1f5f9;
            color: #475569;
        }
        QGroupBox {
            border: 1.5px solid #e2e8f0;
            border-radius: 12px;
            margin-top: 12px;
            padding-top: 16px;
            background: #ffffff;
        }
        QGroupBox::title {
            left: 16px;
            padding: 0 10px;
            color: #1e293b;
            font-weight: 700;
            font-size: 13px;
        }
        QScrollArea {
            border: none;
            background: transparent;
        }
        QScrollArea > QWidget > QWidget {
            background: transparent;
        }
        QScrollBar:vertical {
            background: #f1f5f9;
            width: 6px;
            border-radius: 3px;
        }
        QScrollBar::handle:vertical {
            background: #cbd5e1;
            border-radius: 3px;
            min-height: 30px;
        }
        QScrollBar::handle:vertical:hover {
            background: #94a3b8;
        }
        QScrollBar:horizontal {
            background: #f1f5f9;
            height: 6px;
            border-radius: 3px;
        }
        QScrollBar::handle:horizontal {
            background: #cbd5e1;
            border-radius: 3px;
            min-width: 30px;
        }
        QScrollBar::handle:horizontal:hover {
            background: #94a3b8;
        }
         /* ✅ STYLE POUR LES LISTES DÉROULANTES DES COMBOBOX */
        QComboBox QAbstractItemView {
            background: #ffffff;
            border: 1.5px solid #e2e8f0;
            border-radius: 8px;
            padding: 4px;
            selection-background-color: #2563eb;
            selection-color: #ffffff;
            color: #0f172a;
            font-size: 13px;
            outline: none;
        }
        QComboBox QAbstractItemView::item {
            padding: 8px 12px;
            border-radius: 4px;
            min-height: 20px;
        }
        QComboBox QAbstractItemView::item:hover {
            background: #f1f5f9;
            color: #0f172a;
        }
        QComboBox QAbstractItemView::item:selected {
            background: #2563eb;
            color: #ffffff;
        }
        
        /* ✅ STYLE POUR L'ICÔNE DE LA FLÈCHE */
        QComboBox::drop-down {
            border: none;
            width: 30px;
        }
        QComboBox::down-arrow {
            image: none;
            border: none;
            width: 10px;
            height: 10px;
            background: transparent;
        }
        QComboBox::down-arrow:on {
            /* Optionnel: style quand la liste est ouverte */
        }
        
        QGroupBox {
            border: 1.5px solid #e2e8f0;
            border-radius: 12px;
            margin-top: 12px;
            padding-top: 16px;
            background: #ffffff;
        }
        QGroupBox::title {
            left: 16px;
            padding: 0 10px;
            color: #1e293b;
            font-weight: 700;
            font-size: 13px;
        }
        QScrollArea {
            border: none;
            background: transparent;
        }
        QScrollArea > QWidget > QWidget {
            background: transparent;
        }
        QScrollBar:vertical {
            background: #f1f5f9;
            width: 6px;
            border-radius: 3px;
        }
        QScrollBar::handle:vertical {
            background: #cbd5e1;
            border-radius: 3px;
            min-height: 30px;
        }
        QScrollBar::handle:vertical:hover {
            background: #94a3b8;
        }
        QScrollBar:horizontal {
            background: #f1f5f9;
            height: 6px;
            border-radius: 3px;
        }
        QScrollBar::handle:horizontal {
            background: #cbd5e1;
            border-radius: 3px;
            min-width: 30px;
        }
        QScrollBar::handle:horizontal:hover {
            background: #94a3b8;
        }
    """

    combo_popup_style = """
        QComboBox {
            background: #ffffff;
            border: 1.5px solid #e2e8f0;
            border-radius: 8px;
            padding: 9px 14px;
            color: #0f172a;
            font-size: 13px;
            min-height: 22px;
        }
        QComboBox:focus {
            border-color: #2563eb;
            background: #f8faff;
        }
        QComboBox::drop-down {
            border: none;
            width: 30px;
            background: transparent;
        }
        QComboBox::down-arrow {
            image: none;
            border: none;
            width: 10px;
            height: 10px;
            background: transparent;
        }
        QComboBox QAbstractItemView {
            background: #ffffff;
            border: 1.5px solid #e2e8f0;
            border-radius: 8px;
            padding: 4px;
            selection-background-color: #2563eb;
            selection-color: #ffffff;
            color: #0f172a;
            font-size: 13px;
            outline: none;
        }
        QComboBox QAbstractItemView::item {
            padding: 8px 12px;
            border-radius: 4px;
            min-height: 20px;
        }
        QComboBox QAbstractItemView::item:hover {
            background: #f1f5f9;
            color: #0f172a;
        }
        QComboBox QAbstractItemView::item:selected {
            background: #2563eb;
            color: #ffffff;
        }
    """

    def __init__(self, controller, contact_data=None, parent=None, mode="add"):
        super().__init__(parent)
        
        # Configuration de la fenêtre
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # Données
        self.controller = controller
        self.contact_data = contact_data
        self.mode = mode
        self.is_editing = contact_data is not None
        
        # État de la caméra
        self.cap = None
        self.timer = QTimer()
        self.timer.timeout.connect(self._update_frame)
        self.captured_image = None
        self.is_camera_on = False
        
        # Configuration de l'UI
        self._setup_ui()
        self._setup_connections()
        
        # Chargement des données
        if self.contact_data:
            self._load_data()

        self._on_type_changed(self.type_client.currentIndex())
        
        # État initial
        self._update_visibility()
        # self._load_subscribers()
        # self._load_subscribers_for_driver()

    # ============================================================
    # CONFIGURATION DE L'UI
    # ============================================================
    
    def _setup_ui(self):
        """Configure l'interface principale"""
        self.setMinimumSize(1300, 880)
        self.resize(1350, 900)
        self.setStyleSheet(self.STYLE)
        
        # Layout principal
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Conteneur principal avec ombre
        self.container = QFrame()
        self.container.setObjectName("MainContainer")
        self.container.setStyleSheet("""
            QFrame#MainContainer {
                background: #ffffff;
                border-radius: 24px;
                border: 1px solid rgba(30, 41, 59, 0.08);
                margin: 12px;
            }
        """)
        
        container_layout = QVBoxLayout(self.container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)

        # --- HEADER ---
        self._setup_header(container_layout)
        
        # --- SEPARATEUR ---
        separator = QFrame()
        separator.setFixedHeight(1)
        separator.setStyleSheet("background: #e2e8f0; margin: 0 30px;")
        container_layout.addWidget(separator)
        
        # --- CORPS ---
        body_widget = QWidget()
        body_widget.setStyleSheet("background: transparent;")
        body_layout = QHBoxLayout(body_widget)
        body_layout.setContentsMargins(30, 20, 30, 20)
        body_layout.setSpacing(25)
        
        # Formulaire
        form_widget = self._setup_form()
        body_layout.addWidget(form_widget, 7)
        
        # Panneau caméra
        camera_panel = self._setup_camera_panel()
        body_layout.addWidget(camera_panel, 3)
        
        container_layout.addWidget(body_widget)
        
        # --- FOOTER ---
        self._setup_footer(container_layout)
        
        main_layout.addWidget(self.container)

    def _setup_header(self, parent_layout):
        """Configure l'en-tête"""
        header = QFrame()
        header.setFixedHeight(72)
        header.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #f8fafc, stop:1 #ffffff);
                border-top-left-radius: 24px;
                border-top-right-radius: 24px;
            }
        """)
        
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(30, 0, 20, 0)
        header_layout.setSpacing(15)
        
        # Titre
        mode_text = "MODIFICATION" if self.mode == "edit" else "NOUVEAU"
        title = QLabel(f"📋 FICHE CONTACT — {mode_text}")
        title.setStyleSheet("""
            font-size: 20px;
            font-weight: 700;
            color: #0f172a;
            letter-spacing: -0.3px;
        """)
        
        subtitle = QLabel("Renseignez les informations du client")
        subtitle.setStyleSheet("""
            font-size: 13px;
            color: #64748b;
            font-weight: 400;
        """)
        
        title_container = QVBoxLayout()
        title_container.setSpacing(0)
        title_container.addWidget(title)
        title_container.addWidget(subtitle)
        
        header_layout.addLayout(title_container)
        header_layout.addStretch()
        
        # Boutons de contrôle
        btn_style = """
            QPushButton {
                background: transparent;
                border: none;
                border-radius: 8px;
                font-size: 16px;
                padding: 6px 10px;
                color: #64748b;
            }
            QPushButton:hover {
                background: #f1f5f9;
            }
            QPushButton#closeBtn:hover {
                background: #fee2e2;
                color: #ef4444;
            }
        """
        
        self.btn_minimize = QPushButton("─")
        self.btn_minimize.setFixedSize(34, 34)
        self.btn_minimize.setStyleSheet(btn_style)
        self.btn_minimize.clicked.connect(self.showMinimized)
        
        self.btn_maximize = QPushButton("□")
        self.btn_maximize.setFixedSize(34, 34)
        self.btn_maximize.setStyleSheet(btn_style)
        self.btn_maximize.clicked.connect(self.toggle_maximize)
        
        self.btn_close = QPushButton("✕")
        self.btn_close.setObjectName("closeBtn")
        self.btn_close.setFixedSize(34, 34)
        self.btn_close.setStyleSheet(btn_style)
        self.btn_close.clicked.connect(self.reject)

        header_layout.addWidget(self.btn_minimize)
        header_layout.addWidget(self.btn_maximize)
        header_layout.addWidget(self.btn_close)
        
        parent_layout.addWidget(header)

    def _setup_form(self):
        """Configure le formulaire"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        
        content = QWidget()
        content.setStyleSheet("background: transparent;")
        self.form_layout = QGridLayout(content)
        self.form_layout.setSpacing(16)
        self.form_layout.setContentsMargins(0, 0, 10, 0)
        self.form_layout.setColumnStretch(0, 1)
        self.form_layout.setColumnStretch(1, 1)
        self.form_layout.setColumnStretch(2, 1)
        
        row = 0
        
        # === SECTION 1: TYPE DE CLIENT ===
        self._add_section_title("I. Type de Client", row)
        row += 1
        
        # Conteneur pour le type de client
        type_container = QWidget()
        type_container.setStyleSheet("background: transparent;")
        type_layout = QHBoxLayout(type_container)
        type_layout.setSpacing(15)
        type_layout.setContentsMargins(0, 0, 0, 0)
        
        type_label = QLabel("Type de Client *")
        type_label.setStyleSheet("""
            color: #1e293b;
            font-weight: 600;
            font-size: 13px;
            min-width: 120px;
        """)
        type_layout.addWidget(type_label)
        
        self.type_client = QComboBox()
        self.type_client.addItems(["Souscripteur", "Assuré", "Chauffeur"])
        self.type_client.setStyleSheet(self.combo_popup_style)
        type_layout.addWidget(self.type_client)
        type_layout.addStretch()
        
        self.form_layout.addWidget(type_container, row, 0, 1, 3)
        row += 1
        
        # === SECTION 2: ADMINISTRATION ===
        self._add_section_title("II. Administration", row)
        row += 1
        
        self.statut = QComboBox()
        self.statut.addItems(["Actif", "Inactif", "En attente"])
        self.statut.setStyleSheet(self.combo_popup_style)
        self._add_field("Statut", self.statut, row, 0)
        
        self.nature = QComboBox()
        self.nature.addItems(["Particulier", "Société"])
        self.nature.currentIndexChanged.connect(self._on_nature_changed)
        self.nature.setStyleSheet(self.combo_popup_style)
        self._add_field("Nature", self.nature, row, 1)
        
        self.charge_client = QLineEdit()
        self.charge_client.setPlaceholderText("Chargé de clientèle")
        self._add_field("Chargé de clientèle", self.charge_client, row, 2)
        row += 1


        # === CASES CONTEXTUELLES ===
        self.cases_container = QWidget()
        self.cases_container.setStyleSheet("background: transparent;")
        cases_layout = QVBoxLayout(self.cases_container)
        cases_layout.setSpacing(6)
        cases_layout.setContentsMargins(0, 4, 0, 0)

        # Style commun
        checkbox_style = """
            QCheckBox {
                color: #1e293b;
                font-weight: 600;
                font-size: 13px;
                spacing: 8px;
                padding: 4px 0;
            }
            QCheckBox::indicator {
                width: 18px; height: 18px;
                border-radius: 4px;
                border: 2px solid #cbd5e1;
                background: white;
            }
            QCheckBox::indicator:checked {
                background: #2563eb;
                border-color: #2563eb;
            }
        """

        self.is_also_driver = QCheckBox("Ce souscripteur / assuré est aussi chauffeur")
        self.is_also_driver.setStyleSheet(checkbox_style)
        self.is_also_driver.toggled.connect(self._on_flags_toggled)

        self.is_also_assure = QCheckBox("Ce souscripteur est aussi assuré")
        self.is_also_assure.setStyleSheet(checkbox_style)
        self.is_also_assure.toggled.connect(self._on_flags_toggled)

        cases_layout.addWidget(self.is_also_driver)
        cases_layout.addWidget(self.is_also_assure)

        self.form_layout.addWidget(self.cases_container, row, 0, 1, 3)
        row += 1
        
        # === SECTION 3: IDENTITÉ ===
        self._add_section_title("III. Identité", row)
        row += 1
        
        self.civilite = QComboBox()
        self.civilite.addItems(["M.", "Mme", "Mlle", "Dr", "Pr"])
        self.civilite.setStyleSheet(self.combo_popup_style)
        self._add_field("Civilité", self.civilite, row, 0)
        
        self.nom = QLineEdit()
        self.nom.setPlaceholderText("Nom / Raison sociale")
        self._add_field("Nom *", self.nom, row, 1, 2)
        row += 1
        
        self.prenom = QLineEdit()
        self.prenom.setPlaceholderText("Prénom(s)")
        self._add_field("Prénoms", self.prenom, row, 0, 2)
        
        self.date_naiss = QDateEdit()
        self.date_naiss.setCalendarPopup(True)
        self.date_naiss.setDate(QDate.currentDate().addYears(-30))
        self.date_naiss.setDisplayFormat("dd/MM/yyyy")
        self._add_field("Date de naissance", self.date_naiss, row, 2)
        row += 1
        
        self.nationalite = QComboBox()
        self.nationalite.setEditable(True)
        self.nationalite.setPlaceholderText("Sélectionner ou saisir une nationalité")
        self.nationalite.setStyleSheet(self.combo_popup_style)
        self.nationalite.addItem("")  # Option vide
        self.nationalite.addItem("CAMEROUN")  # Cameroun en premier
        self.nationalite.insertSeparator(2)
        for country in COUNTRIES:
            if country != "CAMEROUN":
                self.nationalite.addItem(country)
        self.nationalite.currentTextChanged.connect(self._update_cities)
        self._add_field("Nationalité", self.nationalite, row, 0)
        
        # self.num_contribuable = QLineEdit()
        # self.num_contribuable.setPlaceholderText("N° IFU / Contribuable")
        # self._add_field("N° Contribuable", self.num_contribuable, row, 1, 2)
        # row += 1

        self.num_contribuable = QLineEdit()
        self.num_contribuable.setPlaceholderText("Ex: P012345678901A")
        self.num_contribuable.setMaxLength(14)
        # Regex : préfixe M/P + 12 chiffres + 1 lettre finale
        niu_regex = QRegularExpression(r"^[MP]\d{12}[A-Z]$")
        self._niu_validator = QRegularExpressionValidator(niu_regex, self)
        self.num_contribuable.setValidator(self._niu_validator)
        self.num_contribuable.textChanged.connect(self._on_niu_changed)
        self._add_field("N° Contribuable (NIU) *", self.num_contribuable, row, 1, 2)
        row += 1

        # Initialiser le préfixe selon la nature courante
        self._apply_niu_prefix()
        
        self.specific_stack = QStackedWidget()
        self.specific_stack.setMinimumHeight(140)
        
        # Souscripteur
        subscriber_widget = self._create_subscriber_fields()
        self.specific_stack.addWidget(subscriber_widget)
        
        # Chauffeur
        driver_widget = self._create_driver_fields()
        self.specific_stack.addWidget(driver_widget)
        
        self._add_field("", self.specific_stack, row, 0, 3)
        row += 1
        
        # === SECTION 5: COORDONNÉES ===
        self._add_section_title("V. Coordonnées", row)
        row += 1
        
        self.tel = QLineEdit()
        self.tel.setPlaceholderText("Téléphone")
        self._add_field("Téléphone", self.tel, row, 0)
        
        self.fax = QLineEdit()
        self.fax.setPlaceholderText("Portable / Fax")
        self._add_field("Portable", self.fax, row, 1)
        
        self.email = QLineEdit()
        self.email.setPlaceholderText("email@exemple.com")
        self._add_field("Email", self.email, row, 2)
        row += 1
        
        self.adresse = QLineEdit()
        self.adresse.setPlaceholderText("Adresse complète")
        self._add_field("Adresse", self.adresse, row, 1, 1)
        
        self.ville = QComboBox()
        self.ville.setEditable(True)
        self.ville.setPlaceholderText("Sélectionner ou saisir une ville")
        self.ville.setStyleSheet(self.combo_popup_style)
        self._add_field("Nationalité", self.nationalite, row, 0)
        self._add_field("Ville", self.ville, row, 2)
        row += 1
        
        # === SECTION 6: PERMIS DE CONDUIRE (UNIQUEMENT POUR CHAUFFEUR) ===
        # ✅ Créer un conteneur pour la section permis
        self.permis_container = QWidget()
        self.permis_container.setStyleSheet("background: transparent;")
        permis_layout = QVBoxLayout(self.permis_container)
        permis_layout.setSpacing(16)
        permis_layout.setContentsMargins(0, 0, 0, 0)
        
        # Titre de la section
        permis_title = QLabel("VI. Permis de conduire")
        permis_title.setObjectName("section_title")
        permis_title.setStyleSheet("""
            color: #2563eb;
            font-weight: 700;
            font-size: 13px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            border-bottom: 2px solid #e2e8f0;
            padding-bottom: 6px;
            margin-top: 4px;
        """)
        permis_layout.addWidget(permis_title)
        
        # Champs permis
        permis_fields = QWidget()
        permis_fields_layout = QGridLayout(permis_fields)
        permis_fields_layout.setSpacing(16)
        permis_fields_layout.setContentsMargins(0, 8, 0, 0)
        permis_fields_layout.setColumnStretch(0, 1)
        permis_fields_layout.setColumnStretch(1, 1)
        permis_fields_layout.setColumnStretch(2, 1)
        
        # Catégorie permis
        self.cat_permis = QComboBox()
        self.cat_permis.addItems(["A", "B", "C", "D", "E", "F", "G"])
        
        # Numéro de permis
        self.num_permis = QLineEdit()
        self.num_permis.setPlaceholderText("N° de permis")
        
        # Date d'obtention
        self.date_permis = QDateEdit()
        self.date_permis.setCalendarPopup(True)
        self.date_permis.setDate(QDate.currentDate().addYears(-5))
        self.date_permis.setDisplayFormat("dd/MM/yyyy")
        
        # Ajouter les champs avec un label personnalisé
        self._add_field_to_layout(permis_fields_layout, "Catégorie", self.cat_permis, 0, 0)
        self._add_field_to_layout(permis_fields_layout, "N° de permis", self.num_permis, 0, 1)
        self._add_field_to_layout(permis_fields_layout, "Date d'obtention", self.date_permis, 0, 2)
        
        permis_layout.addWidget(permis_fields)
        self.form_layout.addWidget(self.permis_container, row, 0, 1, 3)
        row += 1
        
        # === SECTION 7: NOTES ===
        self._add_section_title("VII. Notes", row)
        row += 1
        
        self.notes = QLineEdit()
        self.notes.setPlaceholderText("Informations complémentaires...")
        self._add_field("Notes", self.notes, row, 0, 3)
        row += 1
        
        # Espace
        self.form_layout.setRowStretch(row, 1)
        
        scroll.setWidget(content)
        return scroll

    def _update_cities(self, country_name):
        """Met à jour la liste des villes en fonction du pays sélectionné"""
        # Bloquer les signaux pour éviter les boucles
        self.ville.blockSignals(True)
        
        # Vider la combo
        self.ville.clear()
        
        if country_name and country_name in CITIES_BY_COUNTRY:
            # Ajouter les villes du pays sélectionné
            cities = CITIES_BY_COUNTRY[country_name]
            self.ville.addItem("")  # Option vide
            for city in cities:
                self.ville.addItem(city)
            self.ville.setEnabled(True)
            self.ville.setPlaceholderText("Sélectionner ou saisir une ville")
        else:
            # Aucun pays sélectionné ou pays non reconnu
            self.ville.addItem("")
            self.ville.setEnabled(False)
            self.ville.setPlaceholderText("Sélectionnez d'abord un pays")
        
        self.ville.blockSignals(False)

    # ============================================================
    # GESTION DU NIU (Numéro de Contribuable)
    # ============================================================

    NIU_PREFIX_BY_NATURE = {
        "Particulier": "P",
        "Société": "M",
    }

    def _expected_niu_prefix(self) -> str:
        """Retourne le préfixe attendu (M ou P) selon la nature."""
        nature = self.nature.currentText() if hasattr(self, "nature") else "Particulier"
        return self.NIU_PREFIX_BY_NATURE.get(nature, "P")

    def _apply_niu_prefix(self):
        """Force le préfixe dans le champ NIU et repositionne le curseur après."""
        if not hasattr(self, "num_contribuable"):
            return

        expected = self._expected_niu_prefix()
        current = self.num_contribuable.text().upper()

        # Récupérer la partie "corps" (12 chiffres + lettre finale) si déjà saisie
        body = current[1:] if len(current) >= 1 and current[0] in ("M", "P") else current
        body = "".join(c for c in body if c.isdigit() or c.isalpha())[:13]

        new_text = expected + body
        if self.num_contribuable.text() != new_text:
            self.num_contribuable.blockSignals(True)
            self.num_contribuable.setText(new_text)
            self.num_contribuable.blockSignals(False)

        # Curseur en fin de saisie
        self.num_contribuable.setCursorPosition(len(new_text))
        self._on_niu_changed(new_text)

    def _on_niu_changed(self, text: str):
        """Normalise la saisie et met à jour le feedback visuel."""
        if not hasattr(self, "num_contribuable"):
            return

        expected = self._expected_niu_prefix()
        upper = text.upper()

        # Le préfixe doit toujours être celui attendu
        if upper and upper[0] not in ("M", "P"):
            upper = expected + upper
        elif upper and upper[0] != expected:
            upper = expected + upper[1:]

        # Forcer majuscule sur la lettre finale (position 13)
        if len(upper) >= 14:
            upper = upper[:13] + upper[13].upper()

        if upper != text:
            cursor = self.num_contribuable.cursorPosition()
            self.num_contribuable.blockSignals(True)
            self.num_contribuable.setText(upper)
            self.num_contribuable.blockSignals(False)
            self.num_contribuable.setCursorPosition(min(cursor, len(upper)))

        # Feedback visuel
        is_valid = self._is_valid_niu(upper)
        if not upper or len(upper) <= 1:
            # Champ vide ou juste le préfixe → style neutre
            self.num_contribuable.setStyleSheet("")
        elif is_valid:
            self.num_contribuable.setStyleSheet("""
                QLineEdit {
                    border: 2px solid #10b981;
                    background: #f0fdf4;
                    border-radius: 8px;
                    padding: 9px 14px;
                    color: #0f172a;
                    font-size: 13px;
                }
            """)
        else:
            self.num_contribuable.setStyleSheet("""
                QLineEdit {
                    border: 2px solid #ef4444;
                    background: #fef2f2;
                    border-radius: 8px;
                    padding: 9px 14px;
                    color: #0f172a;
                    font-size: 13px;
                }
            """)

    def _is_valid_niu(self, value: str) -> bool:
        """Vérifie que le NIU respecte ^[MP]\\d{12}[A-Z]$ avec le bon préfixe."""
        import re
        if not value:
            return False
        value = value.strip().upper()
        if not re.fullmatch(r"[MP]\d{12}[A-Z]", value):
            return False
        return value[0] == self._expected_niu_prefix()

    def _on_nature_changed(self, index):
        """Met à jour visibilité + préfixe NIU quand la nature change."""
        self._update_visibility()
        self._apply_niu_prefix()

    def _create_subscriber_fields(self):
        """Champs spécifiques souscripteur"""
        widget = QWidget()
        layout = QGridLayout(widget)
        layout.setSpacing(12)
        layout.setContentsMargins(0, 5, 0, 5)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 1)
        layout.setColumnStretch(2, 1)
        
        self.subscriber_code = QLineEdit()
        self.subscriber_code.setPlaceholderText("Généré automatiquement")
        self.subscriber_code.setObjectName("readonly")
        self.subscriber_code.setReadOnly(True)
        layout.addWidget(QLabel("Code client"), 0, 0)
        layout.addWidget(self.subscriber_code, 1, 0)
        
        self.profession = QComboBox()
        self.profession.addItems([
            "Agent commercial", "Agent de recouvrement", "Agriculteur",
            "Artisan", "Conjoint", "Employeur", "Religieux",
            "Retraité", "Salarié", "Sans emploi",
            "VRP", "Autre profession"
        ])
        self.profession.setEditable(True)
        layout.addWidget(QLabel("Profession"), 0, 1)
        self.profession.setStyleSheet(self.combo_popup_style)
        layout.addWidget(self.profession, 1, 1)
        
        self.cat_socio_prof = QComboBox()
        self.cat_socio_prof.addItems([
            "Cadre supérieur", "Profession libérale", "Employé",
            "Ouvrier", "Commerçant", "Industriel", "Sans profession"
        ])
        self.cat_socio_prof.setEditable(True)
        self.cat_socio_prof.setStyleSheet(self.combo_popup_style)
        layout.addWidget(QLabel("Catégorie socio-professionnelle"), 0, 2)
        layout.addWidget(self.cat_socio_prof, 1, 2)
        
        layout.setRowStretch(2, 1)
        
        return widget

    def _create_driver_fields(self):
        """Champs spécifiques chauffeur"""
        widget = QWidget()
        layout = QGridLayout(widget)
        layout.setSpacing(12)
        layout.setContentsMargins(0, 5, 0, 5)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 1)
        layout.setColumnStretch(2, 1)
        
        self.driver_code = QLineEdit()
        self.driver_code.setPlaceholderText("Généré automatiquement")
        self.driver_code.setObjectName("readonly")
        self.driver_code.setReadOnly(True)
        layout.addWidget(QLabel("Code chauffeur"), 0, 0)
        layout.addWidget(self.driver_code, 1, 0)
        
        self.driver_specialite = QComboBox()
        self.driver_specialite.addItems([
            "Transport de personnes", "Transport de marchandises",
            "Matières dangereuses", "Transport scolaire",
            "Transport sanitaire", "Poids lourds",
            "Véhicules de tourisme", "Autre"
        ])
        self.driver_specialite.setEditable(True)
        self.driver_specialite.setStyleSheet(self.combo_popup_style)
        layout.addWidget(QLabel("Spécialité"), 0, 1)
        layout.addWidget(self.driver_specialite, 1, 1)
        
        self.driver_experience = QComboBox()
        self.driver_experience.addItems([str(i) for i in range(0, 51)])
        self.driver_experience.setCurrentIndex(2)
        self.driver_experience.setStyleSheet(self.combo_popup_style)
        layout.addWidget(QLabel("Années d'expérience"), 0, 2)
        layout.addWidget(self.driver_experience, 1, 2)
        
        # Souscripteur lié
        lbl = QLabel("Souscripteur associé *")
        lbl.setStyleSheet("color: #dc2626; font-weight: 600;")
        layout.addWidget(lbl, 2, 0, 1, 3)
        
        self.driver_subscriber_link = QComboBox()
        self.driver_subscriber_link.setPlaceholderText("Sélectionner un souscripteur...")
        self.driver_subscriber_link.setStyleSheet(self.combo_popup_style)
        layout.addWidget(self.driver_subscriber_link, 3, 0, 1, 3)
        
        layout.setRowStretch(4, 1)
        
        return widget

    def _setup_camera_panel(self):
        """Configure le panneau caméra"""
        panel = QFrame()
        panel.setStyleSheet("""
            QFrame {
                background: #f8fafc;
                border-radius: 16px;
                border: 1.5px solid #e2e8f0;
            }
        """)
        panel.setMinimumHeight(420)
        
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        # Titre
        title = QLabel("📸 CAPTURE BIOMÉTRIQUE")
        title.setStyleSheet("""
            font-size: 14px;
            font-weight: 700;
            color: #0f172a;
            text-align: center;
            padding-bottom: 8px;
            border-bottom: 2px solid #e2e8f0;
        """)
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Vue caméra
        self.camera_view = QLabel("APPAREIL PHOTO")
        self.camera_view.setMinimumHeight(200)
        self.camera_view.setStyleSheet("""
            background: #0f172a;
            border-radius: 12px;
            color: #64748b;
            font-size: 14px;
            border: 3px dashed #475569;
        """)
        self.camera_view.setAlignment(Qt.AlignCenter)
        self.camera_view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.camera_view)

        # Boutons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)
        
        self.btn_power = QPushButton("📷 Allumer")
        self.btn_power.setCursor(Qt.PointingHandCursor)
        self.btn_power.setStyleSheet("""
            QPushButton {
                background: #1e293b;
                color: white;
                padding: 10px;
                border-radius: 8px;
                font-weight: 600;
                font-size: 12px;
                border: none;
                min-height: 38px;
            }
            QPushButton:hover {
                background: #0f172a;
            }
        """)
        
        self.btn_snap = QPushButton("🎯 Capturer")
        self.btn_snap.setEnabled(False)
        self.btn_snap.setCursor(Qt.PointingHandCursor)
        self.btn_snap.setStyleSheet("""
            QPushButton {
                background: #10b981;
                color: white;
                padding: 10px;
                border-radius: 8px;
                font-weight: 600;
                font-size: 12px;
                border: none;
                min-height: 38px;
            }
            QPushButton:hover {
                background: #059669;
            }
            QPushButton:disabled {
                opacity: 0.5;
            }
        """)
        
        self.btn_clear = QPushButton("🗑️ Effacer")
        self.btn_clear.setEnabled(False)
        self.btn_clear.setCursor(Qt.PointingHandCursor)
        self.btn_clear.setStyleSheet("""
            QPushButton {
                background: #fee2e2;
                color: #dc2626;
                padding: 10px;
                border-radius: 8px;
                font-weight: 600;
                font-size: 12px;
                border: none;
                min-height: 38px;
            }
            QPushButton:hover {
                background: #fecaca;
            }
            QPushButton:disabled {
                opacity: 0.5;
            }
        """)
        self.btn_clear.clicked.connect(self.clear_photo)

        btn_layout.addWidget(self.btn_power)
        btn_layout.addWidget(self.btn_snap)
        btn_layout.addWidget(self.btn_clear)
        layout.addLayout(btn_layout)

        # Statut
        status_frame = QFrame()
        status_frame.setStyleSheet("""
            QFrame {
                background: #f1f5f9;
                border-radius: 6px;
                padding: 6px 12px;
            }
        """)
        status_layout = QHBoxLayout(status_frame)
        status_layout.setContentsMargins(6, 4, 6, 4)
        
        self.status_dot = QLabel()
        self.status_dot.setFixedSize(8, 8)
        self.status_dot.setStyleSheet("background: #94a3b8; border-radius: 4px;")
        
        self.status_label = QLabel("Caméra éteinte")
        self.status_label.setStyleSheet("color: #64748b; font-size: 11px;")
        
        status_layout.addWidget(self.status_dot)
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()
        layout.addWidget(status_frame)

        # Info
        info = QLabel("💡 Allumez la caméra pour capturer une photo")
        info.setStyleSheet("color: #94a3b8; font-size: 10px; font-style: italic; text-align: center;")
        info.setAlignment(Qt.AlignCenter)
        layout.addWidget(info)

        return panel

    def _setup_footer(self, parent_layout):
        """Configure le pied de page"""
        footer = QFrame()
        footer.setFixedHeight(80)
        footer.setStyleSheet("""
            QFrame {
                background: #f8fafc;
                border-bottom-left-radius: 24px;
                border-bottom-right-radius: 24px;
                border-top: 1px solid #e2e8f0;
            }
        """)
        
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(30, 0, 30, 0)
        footer_layout.setSpacing(15)

        # Progress bar
        self.progress_bar = QFrame()
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setStyleSheet("""
            QFrame {
                background: #e2e8f0;
                border-radius: 2px;
            }
        """)
        self.progress_bar.setVisible(False)
        
        # Boutons
        btn_style = """
            QPushButton {
                padding: 12px 32px;
                border-radius: 10px;
                font-weight: 700;
                font-size: 14px;
                border: none;
                min-height: 44px;
                min-width: 140px;
            }
        """
        
        self.btn_cancel = QPushButton("Annuler")
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.setStyleSheet(btn_style + """
            QPushButton {
                background: #f1f5f9;
                color: #475569;
            }
            QPushButton:hover {
                background: #e2e8f0;
            }
        """)
        self.btn_cancel.clicked.connect(self.reject)
        
        self.btn_save = QPushButton("💾 Enregistrer")
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.setStyleSheet(btn_style + """
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #2563eb, stop:1 #1d4ed8);
                color: white;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1d4ed8, stop:1 #1e40af);
            }
        """)
        self.btn_save.clicked.connect(self.validate_and_save)

        footer_layout.addWidget(self.progress_bar)
        footer_layout.addStretch()
        footer_layout.addWidget(self.btn_cancel)
        footer_layout.addWidget(self.btn_save)
        
        parent_layout.addWidget(footer)

    # ============================================================
    # MÉTHODES UTILITAIRES
    # ============================================================
    
    def _add_section_title(self, title, row):
        """Ajoute un titre de section"""
        label = QLabel(title)
        label.setObjectName("section_title")
        self.form_layout.addWidget(label, row, 0, 1, 3)

    def _add_field(self, label_text, widget, row, col, colspan=1):
        """Ajoute un champ avec son label"""
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        
        # ✅ Un seul layout pour le container
        layout = QVBoxLayout(container)
        layout.setSpacing(4)
        layout.setContentsMargins(0, 0, 0, 0)
        
        label = QLabel(label_text)
        
        if "*" in label_text:
            label.setStyleSheet("color: #1e293b; font-weight: 600;")
            required = QLabel("*")
            required.setObjectName("required")
            
            # Layout horizontal pour le label + *
            label_layout = QHBoxLayout()
            label_layout.setSpacing(2)
            label_layout.setContentsMargins(0, 0, 0, 0)
            label_layout.addWidget(label)
            label_layout.addWidget(required)
            label_layout.addStretch()
            
            layout.addLayout(label_layout)
        else:
            layout.addWidget(label)
        
        layout.addWidget(widget)
        
        self.form_layout.addWidget(container, row, col, 1, colspan)

    def _setup_connections(self):
        """Configure les connexions"""
        self.type_client.currentIndexChanged.connect(self._on_type_changed)
        self.btn_power.clicked.connect(self.toggle_camera)
        self.btn_snap.clicked.connect(self.capture_photo)

    # ============================================================
    # LOGIQUE D'AFFICHAGE
    # ============================================================

    # def _update_visibility(self):
    #     """Met à jour la visibilité des champs selon type, nature et checkbox."""
    #     is_driver_type = self.type_client.currentText() == "Chauffeur"
    #     is_societe = self.nature.currentIndex() == 1
    #     also_driver = self._is_subscriber_also_driver()

    #     # --- La case "souscripteur aussi chauffeur" n'apparaît que pour un Souscripteur Particulier ---
    #     self.is_subscriber_also_driver.setVisible(
    #         self.type_client.currentText() == "Souscripteur" and not is_societe
    #     )

    #     # --- Section Permis : visible si Chauffeur OU si souscripteur aussi chauffeur ---
    #     show_permis = is_driver_type or also_driver
    #     self.permis_container.setVisible(show_permis)

    #     # --- Champs spécifiques : Souscripteur vs Chauffeur ---
    #     # Si type = Souscripteur ET case cochée → on affiche les champs chauffeur
    #     # Sinon on reste sur le stack selon le type.
    #     if also_driver:
    #         self.specific_stack.setCurrentIndex(1)  # index 1 = driver_widget
    #     else:
    #         self.specific_stack.setCurrentIndex(
    #             self.type_client.currentIndex()  # 0 = subscriber, 1 = driver
    #         )

    #     # --- Champs identité pour sociétés ---
    #     self.prenom.setVisible(not is_societe)
    #     self.date_naiss.setVisible(not is_societe)
    #     self.nationalite.setVisible(not is_societe)

    #     # --- Champs souscripteur (profession, cat socio pro) ---
    #     if self.type_client.currentText() == "Souscripteur" and not also_driver:
    #         self.profession.setVisible(not is_societe)
    #         self.cat_socio_prof.setVisible(not is_societe)
    #     else:
    #         # En mode chauffeur ou souscripteur-chauffeur, on masque ces champs
    #         self.profession.setVisible(False)
    #         self.cat_socio_prof.setVisible(False)

    #     self.nom.setVisible(True)

    def _update_visibility(self):
        combo = self.type_client.currentText()
        is_societe = self.nature.currentIndex() == 1
        also_driver = self._is_also_driver()
        also_assure = self._is_also_assure()

        # Cases visibles
        show_also_driver = (combo in ("Souscripteur", "Assuré")) and not is_societe
        show_also_assure = (combo == "Souscripteur") and not is_societe
        self.is_also_driver.setVisible(show_also_driver)
        self.is_also_assure.setVisible(show_also_assure)

        if combo == "Assuré":
            self.is_also_assure.setChecked(False)

        # Stack
        if combo == "Souscripteur" and also_assure:
            self.specific_stack.setCurrentIndex(2)
        elif combo == "Assuré":
            self.specific_stack.setCurrentIndex(2)
        elif combo == "Chauffeur" or also_driver:
            self.specific_stack.setCurrentIndex(1)
        else:
            self.specific_stack.setCurrentIndex(0)

        # Permis
        show_permis = combo == "Chauffeur" or also_driver
        self.permis_container.setVisible(show_permis)

        # Identité société
        self.prenom.setVisible(not is_societe)
        self.date_naiss.setVisible(not is_societe)
        self.nationalite.setVisible(not is_societe)

        # Champs souscripteur
        if combo == "Souscripteur" and not also_driver and not also_assure:
            self.profession.setVisible(not is_societe)
            self.cat_socio_prof.setVisible(not is_societe)
        else:
            self.profession.setVisible(False)
            self.cat_socio_prof.setVisible(False)

        self.nom.setVisible(True)

    def _add_field_to_layout(self, layout, label_text, widget, row, col, colspan=1):
        """Ajoute un champ avec label dans un layout existant"""
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        vbox = QVBoxLayout(container)
        vbox.setSpacing(4)
        vbox.setContentsMargins(0, 0, 0, 0)
        
        label = QLabel(label_text)
        label.setStyleSheet("color: #1e293b; font-weight: 500; font-size: 12px;")
        vbox.addWidget(label)
        vbox.addWidget(widget)
        
        layout.addWidget(container, row, col, 1, colspan)
    # ============================================================
    # CHARGEMENT DES DONNÉES
    # ============================================================

    def _load_subscribers(self):
        """Charge les souscripteurs existants pour la liste déroulante"""
        try:
            # ✅ Vérifier que le widget existe
            if not hasattr(self, 'driver_subscriber_link'):
                print("⚠️ driver_subscriber_link n'existe pas encore")
                return
            
            # ✅ Récupérer uniquement les contacts de type "Souscripteur"
            subscribers = []
            
            # Essayer différentes méthodes pour récupérer les souscripteurs
            if hasattr(self.controller, 'contacts'):
                if hasattr(self.controller.contacts, 'get_all_contacts'):
                    subscribers = self.controller.contacts.get_all_contacts("Souscripteur")
            
            # ✅ Remplir la combo box
            self.driver_subscriber_link.clear()
            self.driver_subscriber_link.addItem("Sélectionner un souscripteur...", None)
            
            for sub in subscribers:
                nom = getattr(sub, 'nom', '')
                prenom = getattr(sub, 'prenom', '')
                display = f"{nom} {prenom}".strip()
                if not display:
                    display = getattr(sub, 'code_client', f"ID: {getattr(sub, 'id', '')}")
                self.driver_subscriber_link.addItem(display, getattr(sub, 'id', None))
            
            if len(subscribers) == 0:
                self.driver_subscriber_link.addItem("Aucun souscripteur trouvé", None)
            
            print(f"✅ {len(subscribers)} souscripteurs chargés")
                    
        except Exception as e:
            print(f"❌ Erreur chargement souscripteurs: {e}")
            import traceback
            traceback.print_exc()
            if hasattr(self, 'driver_subscriber_link'):
                self.driver_subscriber_link.clear()
                self.driver_subscriber_link.addItem("Erreur de chargement", None)

    def _on_subscriber_also_driver_toggled(self, checked: bool):
        """Affiche/masque les champs chauffeur quand la case est cochée."""
        self._update_visibility()

    def _on_flags_toggled(self, *_):
        self._update_visibility()

    def _is_also_driver(self) -> bool:
        return hasattr(self, 'is_also_driver') and self.is_also_driver.isChecked()

    def _is_also_assure(self) -> bool:
        return hasattr(self, 'is_also_assure') and self.is_also_assure.isChecked()

    # Compat ancien nom
    def _is_subscriber_also_driver(self) -> bool:
        return (
            self.type_client.currentText() == "Souscripteur"
            and self._is_also_driver()
        )

    def _is_subscriber_also_driver(self) -> bool:
        """Retourne True si l'utilisateur veut qu'un souscripteur soit aussi chauffeur."""
        return (
            self.type_client.currentText() == "Souscripteur"
            and hasattr(self, 'is_subscriber_also_driver')
            and self.is_subscriber_also_driver.isChecked()
        )

    def _load_subscribers_for_driver(self):
        """Alias pour _load_subscribers"""
        self._load_subscribers()
   
    # def _load_data(self):
    #     """Charge les données existantes (Contact et/ou Driver)."""
    #     if not self.contact_data:
    #         # Mode création : générer un code par défaut
    #         if self.type_client.currentText() == "Souscripteur":
    #             self._generate_and_set_client_code()
    #         return

    #     # ─────────────────────────────────────────────
    #     # 1. Déterminer la source de données
    #     # ─────────────────────────────────────────────
    #     is_driver_type = (
    #         hasattr(self.contact_data, 'type_client')
    #         and self.contact_data.type_client == "Chauffeur"
    #     )

    #     # Pour un ContactListItem (wrapper), .data contient l'objet réel
    #     if hasattr(self.contact_data, 'data') and hasattr(self.contact_data, 'source_type'):
    #         data_obj = self.contact_data.data
    #     else:
    #         data_obj = self.contact_data

    #     # ─────────────────────────────────────────────
    #     # 2. Section "Type de client"
    #     # ─────────────────────────────────────────────
    #     if hasattr(self.contact_data, 'type_client'):
    #         idx = self.type_client.findText(self.contact_data.type_client)
    #         if idx >= 0:
    #             self.type_client.setCurrentIndex(idx)

    #     self._on_type_changed(self.type_client.currentIndex())

    #     # ─────────────────────────────────────────────
    #     # 3. Section Administration
    #     # ─────────────────────────────────────────────
    #     if hasattr(data_obj, 'nature'):
    #         idx = self.nature.findText(data_obj.nature)
    #         if idx >= 0:
    #             self.nature.setCurrentIndex(idx)

    #     if hasattr(data_obj, 'statut'):
    #         idx = self.statut.findText(data_obj.statut)
    #         if idx >= 0:
    #             self.statut.setCurrentIndex(idx)

    #     if hasattr(data_obj, 'charge_clientele'):
    #         self.charge_client.setText(data_obj.charge_clientele or '')

    #     # ─────────────────────────────────────────────
    #     # 4. Section Identité
    #     # ─────────────────────────────────────────────
    #     self.nom.setText(getattr(data_obj, 'nom', '') or '')
    #     self.prenom.setText(getattr(data_obj, 'prenom', '') or '')

    #     if hasattr(data_obj, 'civilite'):
    #         idx = self.civilite.findText(data_obj.civilite)
    #         if idx >= 0:
    #             self.civilite.setCurrentIndex(idx)

    #     if hasattr(data_obj, 'date_naissance') and data_obj.date_naissance:
    #         self.date_naiss.setDate(self._to_qdate(data_obj.date_naissance))

    #     if hasattr(data_obj, 'nationalite') and data_obj.nationalite:
    #         index = self.nationalite.findText(data_obj.nationalite)
    #         if index >= 0:
    #             self.nationalite.setCurrentIndex(index)
    #         else:
    #             self.nationalite.addItem(data_obj.nationalite)
    #             self.nationalite.setCurrentText(data_obj.nationalite)

    #     niu_loaded = (getattr(data_obj, 'num_contribuable', '') or '').strip().upper()
    #     if niu_loaded:
    #         self.num_contribuable.blockSignals(True)
    #         self.num_contribuable.setText(niu_loaded)
    #         self.num_contribuable.blockSignals(False)
    #         self._on_niu_changed(niu_loaded)
    #     else:
    #         self._apply_niu_prefix()

    #     # ─────────────────────────────────────────────
    #     # 5. Section Coordonnées
    #     # ─────────────────────────────────────────────
    #     self.tel.setText(getattr(data_obj, 'telephone', '') or '')
    #     self.fax.setText(getattr(data_obj, 'fax', '') or '')
    #     self.email.setText(getattr(data_obj, 'email', '') or '')
    #     self.adresse.setText(getattr(data_obj, 'adresse', '') or '')

    #     if hasattr(data_obj, 'ville') and data_obj.ville:
    #         # Forcer la mise à jour des villes selon la nationalité
    #         self._update_cities(self.nationalite.currentText())
    #         index = self.ville.findText(data_obj.ville)
    #         if index >= 0:
    #             self.ville.setCurrentIndex(index)
    #         else:
    #             self.ville.addItem(data_obj.ville)
    #             self.ville.setCurrentText(data_obj.ville)

    #     # ─────────────────────────────────────────────
    #     # 6. Section Notes
    #     # ─────────────────────────────────────────────
    #     self.notes.setText(getattr(data_obj, 'notes', '') or '')

    #     # ─────────────────────────────────────────────
    #     # 7. Section Permis (chargement commun)
    #     # ─────────────────────────────────────────────
    #     self.num_permis.setText(getattr(data_obj, 'num_permis', '') or '')
    #     if hasattr(data_obj, 'cat_permis') and data_obj.cat_permis:
    #         idx = self.cat_permis.findText(data_obj.cat_permis)
    #         if idx >= 0:
    #             self.cat_permis.setCurrentIndex(idx)
    #     if hasattr(data_obj, 'date_permis') and data_obj.date_permis:
    #         self.date_permis.setDate(self._to_qdate(data_obj.date_permis))

    #     # ─────────────────────────────────────────────
    #     # 8. Champs spécifiques selon le type
    #     # ─────────────────────────────────────────────
    #     if not is_driver_type:
    #         # ═════════ SOUSCRIPTEUR ═════════
    #         # Code client
    #         if hasattr(self, 'subscriber_code'):
    #             existing_code = getattr(data_obj, 'code_client', '')
    #             if existing_code:
    #                 self.subscriber_code.setText(existing_code)
    #                 self.subscriber_code.setStyleSheet("""
    #                     QLineEdit#readonly {
    #                         background: #f1f5f9;
    #                         color: #2563eb;
    #                         font-weight: bold;
    #                         border: 2px solid #2563eb;
    #                         border-radius: 8px;
    #                         padding: 9px 14px;
    #                     }
    #                 """)
    #             else:
    #                 self._generate_and_set_client_code()

    #         # Profession / Catégorie socio-professionnelle
    #         if hasattr(self, 'profession'):
    #             profession = getattr(data_obj, 'profession', '') or ''
    #             idx = self.profession.findText(profession)
    #             if idx >= 0:
    #                 self.profession.setCurrentIndex(idx)
    #             elif profession:
    #                 self.profession.setCurrentText(profession)

    #         if hasattr(self, 'cat_socio_prof'):
    #             cat_socio = getattr(data_obj, 'cat_socio_prof', '') or ''
    #             idx = self.cat_socio_prof.findText(cat_socio)
    #             if idx >= 0:
    #                 self.cat_socio_prof.setCurrentIndex(idx)
    #             elif cat_socio:
    #                 self.cat_socio_prof.setCurrentText(cat_socio)

    #         # ═════════ DÉTECTION "AUSSI CHAUFFEUR" ═════════
    #         # Vérifier si un Driver est déjà associé à ce souscripteur
    #         contact_id = getattr(data_obj, 'id', None)
    #         existing_driver = None
    #         if contact_id:
    #             try:
    #                 existing_driver = self.controller.contacts.get_driver_by_subscriber(contact_id)
    #             except Exception as e:
    #                 print(f"⚠️ Impossible de vérifier le driver associé : {e}")
    #                 existing_driver = None

    #         if existing_driver:
    #             # ✅ Cocher la case — cela déclenchera _update_visibility
    #             self.is_subscriber_also_driver.setChecked(True)

    #             # Pré-remplir les champs chauffeur avec les données du Driver
    #             self.num_permis.setText(
    #                 getattr(existing_driver, 'num_permis', '') or ''
    #             )
    #             if hasattr(existing_driver, 'cat_permis') and existing_driver.cat_permis:
    #                 idx = self.cat_permis.findText(existing_driver.cat_permis)
    #                 if idx >= 0:
    #                     self.cat_permis.setCurrentIndex(idx)
    #             if hasattr(existing_driver, 'date_permis') and existing_driver.date_permis:
    #                 self.date_permis.setDate(self._to_qdate(existing_driver.date_permis))

    #             if hasattr(self, 'driver_specialite') and hasattr(existing_driver, 'specialite'):
    #                 spec = existing_driver.specialite or ''
    #                 idx = self.driver_specialite.findText(spec)
    #                 if idx >= 0:
    #                     self.driver_specialite.setCurrentIndex(idx)
    #                 elif spec:
    #                     self.driver_specialite.setCurrentText(spec)

    #             if hasattr(self, 'driver_experience') and hasattr(existing_driver, 'annees_experience'):
    #                 exp = str(getattr(existing_driver, 'annees_experience', 0) or 0)
    #                 idx = self.driver_experience.findText(exp)
    #                 if idx >= 0:
    #                     self.driver_experience.setCurrentIndex(idx)
    #                 else:
    #                     self.driver_experience.setCurrentText(exp)

    #             if hasattr(self, 'driver_code'):
    #                 code = getattr(existing_driver, 'code_chauffeur', '') or 'Généré automatiquement'
    #                 self.driver_code.setText(code)

    #             # Remplir la combo "souscripteur associé" avec le contact lui-même
    #             # (utile si jamais on bascule en mode chauffeur pur plus tard)
    #             if hasattr(self, 'driver_subscriber_link'):
    #                 for i in range(self.driver_subscriber_link.count()):
    #                     if self.driver_subscriber_link.itemData(i) == contact_id:
    #                         self.driver_subscriber_link.setCurrentIndex(i)
    #                         break

    #     else:
    #         # ═════════ CHAUFFEUR PUR ═════════
    #         # Code chauffeur
    #         if hasattr(self, 'driver_code'):
    #             code = getattr(data_obj, 'code_chauffeur', '')
    #             if code:
    #                 self.driver_code.setText(code)
    #             else:
    #                 self.driver_code.setText("Généré automatiquement")

    #         if hasattr(self, 'driver_specialite'):
    #             spec = getattr(data_obj, 'specialite', '') or ''
    #             idx = self.driver_specialite.findText(spec)
    #             if idx >= 0:
    #                 self.driver_specialite.setCurrentIndex(idx)
    #             elif spec:
    #                 self.driver_specialite.setCurrentText(spec)

    #         if hasattr(self, 'driver_experience'):
    #             exp = str(getattr(data_obj, 'annees_experience', 0) or 0)
    #             idx = self.driver_experience.findText(exp)
    #             if idx >= 0:
    #                 self.driver_experience.setCurrentIndex(idx)
    #             else:
    #                 self.driver_experience.setCurrentText(exp)

    #         # Souscripteur associé (chauffeur pur → obligatoire)
    #         if hasattr(self, 'driver_subscriber_link'):
    #             # S'assurer que la liste est chargée avant de sélectionner
    #             if self.driver_subscriber_link.count() <= 1:
    #                 self._load_subscribers()
    #             subscriber_id = getattr(data_obj, 'subscriber_id', None)
    #             if subscriber_id:
    #                 for i in range(self.driver_subscriber_link.count()):
    #                     if self.driver_subscriber_link.itemData(i) == subscriber_id:
    #                         self.driver_subscriber_link.setCurrentIndex(i)
    #                         break

    #     # ─────────────────────────────────────────────
    #     # 9. Rafraîchir la visibilité après tous les chargements
    #     # ─────────────────────────────────────────────
    #     self._update_visibility()

    def _load_data(self):
        """Charge les données existantes (Contact, Assure ou Driver)."""
        # ─────────────────────────────────────────────
        # 0. Mode création
        # ─────────────────────────────────────────────
        if not self.contact_data:
            combo = self.type_client.currentText()
            if combo == "Souscripteur":
                self._generate_and_set_client_code()
            elif combo == "Assuré":
                self._generate_and_set_assure_code()
            return

        # ─────────────────────────────────────────────
        # 1. Déterminer la source de données
        # ─────────────────────────────────────────────
        source_type = getattr(self.contact_data, 'source_type', None)

        if source_type in ('contact', 'assure', 'driver'):
            data_obj = self.contact_data.data
        else:
            data_obj = self.contact_data
            source_type = 'contact'

        # ─────────────────────────────────────────────
        # 2. Section "Type de client" (synchroniser le combo)
        # ─────────────────────────────────────────────
        combo_map = {
            'contact': "Souscripteur",
            'assure':  "Assuré",
            'driver':  "Chauffeur",
        }
        if source_type in combo_map:
            idx = self.type_client.findText(combo_map[source_type])
            if idx >= 0:
                self.type_client.setCurrentIndex(idx)

        self._on_type_changed(self.type_client.currentIndex())

        # ─────────────────────────────────────────────
        # 3. Section Administration
        # ─────────────────────────────────────────────
        if hasattr(data_obj, 'nature') and data_obj.nature:
            idx = self.nature.findText(data_obj.nature)
            if idx >= 0:
                self.nature.setCurrentIndex(idx)

        if hasattr(data_obj, 'statut') and data_obj.statut:
            idx = self.statut.findText(data_obj.statut)
            if idx >= 0:
                self.statut.setCurrentIndex(idx)

        if hasattr(data_obj, 'charge_clientele'):
            self.charge_client.setText(data_obj.charge_clientele or '')

        # ─────────────────────────────────────────────
        # 4. Section Identité
        # ─────────────────────────────────────────────
        self.nom.setText(getattr(data_obj, 'nom', '') or '')
        self.prenom.setText(getattr(data_obj, 'prenom', '') or '')

        if hasattr(data_obj, 'civilite') and data_obj.civilite:
            idx = self.civilite.findText(data_obj.civilite)
            if idx >= 0:
                self.civilite.setCurrentIndex(idx)

        if hasattr(data_obj, 'date_naissance') and data_obj.date_naissance:
            self.date_naiss.setDate(self._to_qdate(data_obj.date_naissance))

        if hasattr(data_obj, 'nationalite') and data_obj.nationalite:
            index = self.nationalite.findText(data_obj.nationalite)
            if index >= 0:
                self.nationalite.setCurrentIndex(index)
            else:
                self.nationalite.addItem(data_obj.nationalite)
                self.nationalite.setCurrentText(data_obj.nationalite)

        # NIU
        niu_loaded = (getattr(data_obj, 'num_contribuable', '') or '').strip().upper()
        if niu_loaded:
            self.num_contribuable.blockSignals(True)
            self.num_contribuable.setText(niu_loaded)
            self.num_contribuable.blockSignals(False)
            self._on_niu_changed(niu_loaded)
        else:
            self._apply_niu_prefix()

        # ─────────────────────────────────────────────
        # 5. Section Coordonnées
        # ─────────────────────────────────────────────
        self.tel.setText(getattr(data_obj, 'telephone', '') or '')
        self.fax.setText(getattr(data_obj, 'fax', '') or '')
        self.email.setText(getattr(data_obj, 'email', '') or '')
        self.adresse.setText(getattr(data_obj, 'adresse', '') or '')

        if hasattr(data_obj, 'ville') and data_obj.ville:
            self._update_cities(self.nationalite.currentText())
            index = self.ville.findText(data_obj.ville)
            if index >= 0:
                self.ville.setCurrentIndex(index)
            else:
                self.ville.addItem(data_obj.ville)
                self.ville.setCurrentText(data_obj.ville)

        # ─────────────────────────────────────────────
        # 6. Section Notes
        # ─────────────────────────────────────────────
        self.notes.setText(getattr(data_obj, 'notes', '') or '')

        # ─────────────────────────────────────────────
        # 7. Section Permis (commun)
        # ─────────────────────────────────────────────
        self.num_permis.setText(getattr(data_obj, 'num_permis', '') or '')
        if hasattr(data_obj, 'cat_permis') and data_obj.cat_permis:
            idx = self.cat_permis.findText(data_obj.cat_permis)
            if idx >= 0:
                self.cat_permis.setCurrentIndex(idx)
        if hasattr(data_obj, 'date_permis') and data_obj.date_permis:
            self.date_permis.setDate(self._to_qdate(data_obj.date_permis))

        # ─────────────────────────────────────────────
        # 8. Champs spécifiques selon la source
        # ─────────────────────────────────────────────

        # ═════════ SOUSCRIPTEUR ═════════
        if source_type == 'contact':
            # Code client
            if hasattr(self, 'subscriber_code'):
                existing_code = getattr(data_obj, 'code_client', '') or ''
                if existing_code:
                    self.subscriber_code.setText(existing_code)
                    self.subscriber_code.setStyleSheet("""
                        QLineEdit#readonly {
                            background: #f1f5f9;
                            color: #2563eb;
                            font-weight: bold;
                            border: 2px solid #2563eb;
                            border-radius: 8px;
                            padding: 9px 14px;
                        }
                    """)
                else:
                    self._generate_and_set_client_code()

            # Profession / Catégorie socio-professionnelle
            if hasattr(self, 'profession'):
                profession = getattr(data_obj, 'profession', '') or ''
                idx = self.profession.findText(profession)
                if idx >= 0:
                    self.profession.setCurrentIndex(idx)
                elif profession:
                    self.profession.setCurrentText(profession)

            if hasattr(self, 'cat_socio_prof'):
                cat_socio = getattr(data_obj, 'cat_socio_prof', '') or ''
                idx = self.cat_socio_prof.findText(cat_socio)
                if idx >= 0:
                    self.cat_socio_prof.setCurrentIndex(idx)
                elif cat_socio:
                    self.cat_socio_prof.setCurrentText(cat_socio)

            # ─── Détection "aussi chauffeur" ───
            contact_id = getattr(data_obj, 'id', None)
            existing_driver = None
            if contact_id:
                try:
                    existing_driver = self.controller.contacts.get_driver_by_subscriber(contact_id)
                except Exception as e:
                    print(f"⚠️ Impossible de vérifier le driver associé : {e}")
                    existing_driver = None

            if existing_driver:
                self.is_also_driver.setChecked(True)
                self.num_permis.setText(getattr(existing_driver, 'num_permis', '') or '')
                if hasattr(existing_driver, 'cat_permis') and existing_driver.cat_permis:
                    idx = self.cat_permis.findText(existing_driver.cat_permis)
                    if idx >= 0:
                        self.cat_permis.setCurrentIndex(idx)
                if hasattr(existing_driver, 'date_permis') and existing_driver.date_permis:
                    self.date_permis.setDate(self._to_qdate(existing_driver.date_permis))

                if hasattr(self, 'driver_specialite') and hasattr(existing_driver, 'specialite'):
                    spec = existing_driver.specialite or ''
                    idx = self.driver_specialite.findText(spec)
                    if idx >= 0:
                        self.driver_specialite.setCurrentIndex(idx)
                    elif spec:
                        self.driver_specialite.setCurrentText(spec)

                if hasattr(self, 'driver_experience') and hasattr(existing_driver, 'annees_experience'):
                    exp = str(getattr(existing_driver, 'annees_experience', 0) or 0)
                    idx = self.driver_experience.findText(exp)
                    if idx >= 0:
                        self.driver_experience.setCurrentIndex(idx)
                    else:
                        self.driver_experience.setCurrentText(exp)

                if hasattr(self, 'driver_code'):
                    code = getattr(existing_driver, 'code_chauffeur', '') or 'Généré automatiquement'
                    self.driver_code.setText(code)

            # ─── Détection "aussi assuré" ───
            existing_assure = None
            if contact_id:
                try:
                    assures = self.controller.contacts.get_assures_by_subscriber(contact_id)
                    if assures:
                        existing_assure = assures[0]
                except Exception as e:
                    print(f"⚠️ Impossible de vérifier l'assuré associé : {e}")
                    existing_assure = None

            if existing_assure:
                self.is_also_assure.setChecked(True)

                # Code assuré
                if hasattr(self, 'assure_code'):
                    self.assure_code.setText(
                        getattr(existing_assure, 'code_assure', '') or 'Généré automatiquement'
                    )

                # Lien avec souscripteur
                if hasattr(self, 'lien_souscripteur') and hasattr(existing_assure, 'lien_avec_souscripteur'):
                    lien = existing_assure.lien_avec_souscripteur or ''
                    idx = self.lien_souscripteur.findText(lien)
                    if idx >= 0:
                        self.lien_souscripteur.setCurrentIndex(idx)
                    elif lien:
                        self.lien_souscripteur.setCurrentText(lien)

                # Profession / Catégorie socio-pro de l'assuré
                if hasattr(self, 'assure_profession') and hasattr(existing_assure, 'profession'):
                    prof = existing_assure.profession or ''
                    idx = self.assure_profession.findText(prof)
                    if idx >= 0:
                        self.assure_profession.setCurrentIndex(idx)
                    elif prof:
                        self.assure_profession.setCurrentText(prof)

                if hasattr(self, 'assure_cat_socio') and hasattr(existing_assure, 'cat_socio_prof'):
                    cat = existing_assure.cat_socio_prof or ''
                    idx = self.assure_cat_socio.findText(cat)
                    if idx >= 0:
                        self.assure_cat_socio.setCurrentIndex(idx)
                    elif cat:
                        self.assure_cat_socio.setCurrentText(cat)

                # Souscripteur associé (c'est lui-même)
                if hasattr(self, 'assure_subscriber_link'):
                    if self.assure_subscriber_link.count() <= 1:
                        self._load_subscribers()
                    for i in range(self.assure_subscriber_link.count()):
                        if self.assure_subscriber_link.itemData(i) == contact_id:
                            self.assure_subscriber_link.setCurrentIndex(i)
                            break

                # Assuré aussi chauffeur ?
                try:
                    assure_drivers = self.controller.contacts.get_drivers_by_assure(existing_assure.id)
                except Exception:
                    assure_drivers = []
                if assure_drivers:
                    self.is_also_driver.setChecked(True)
                    drv = assure_drivers[0]
                    self.num_permis.setText(getattr(drv, 'num_permis', '') or '')
                    if hasattr(self, 'driver_specialite'):
                        spec = getattr(drv, 'specialite', '') or ''
                        idx = self.driver_specialite.findText(spec)
                        if idx >= 0:
                            self.driver_specialite.setCurrentIndex(idx)

        # ═════════ ASSURÉ PUR ═════════
        elif source_type == 'assure':
            # Code assuré
            if hasattr(self, 'assure_code'):
                code = getattr(data_obj, 'code_assure', '') or ''
                if code:
                    self.assure_code.setText(code)
                    self.assure_code.setStyleSheet("""
                        QLineEdit#readonly {
                            background: #f1f5f9;
                            color: #2563eb;
                            font-weight: bold;
                            border: 2px solid #2563eb;
                            border-radius: 8px;
                            padding: 9px 14px;
                        }
                    """)
                else:
                    self._generate_and_set_assure_code()

            # Lien avec souscripteur
            if hasattr(self, 'lien_souscripteur') and hasattr(data_obj, 'lien_avec_souscripteur'):
                lien = data_obj.lien_avec_souscripteur or ''
                idx = self.lien_souscripteur.findText(lien)
                if idx >= 0:
                    self.lien_souscripteur.setCurrentIndex(idx)
                elif lien:
                    self.lien_souscripteur.setCurrentText(lien)

            # Profession / Catégorie socio-pro
            if hasattr(self, 'assure_profession') and hasattr(data_obj, 'profession'):
                prof = data_obj.profession or ''
                idx = self.assure_profession.findText(prof)
                if idx >= 0:
                    self.assure_profession.setCurrentIndex(idx)
                elif prof:
                    self.assure_profession.setCurrentText(prof)

            if hasattr(self, 'assure_cat_socio') and hasattr(data_obj, 'cat_socio_prof'):
                cat = data_obj.cat_socio_prof or ''
                idx = self.assure_cat_socio.findText(cat)
                if idx >= 0:
                    self.assure_cat_socio.setCurrentIndex(idx)
                elif cat:
                    self.assure_cat_socio.setCurrentText(cat)

            # Souscripteur associé
            if hasattr(self, 'assure_subscriber_link'):
                if self.assure_subscriber_link.count() <= 1:
                    self._load_subscribers()
                sub_id = getattr(data_obj, 'subscriber_id', None)
                if sub_id:
                    for i in range(self.assure_subscriber_link.count()):
                        if self.assure_subscriber_link.itemData(i) == sub_id:
                            self.assure_subscriber_link.setCurrentIndex(i)
                            break

            # Détection "aussi chauffeur" pour cet assuré
            existing_driver = None
            try:
                drivers = self.controller.contacts.get_drivers_by_assure(data_obj.id)
                if drivers:
                    existing_driver = drivers[0]
            except Exception as e:
                print(f"⚠️ Impossible de vérifier le driver associé : {e}")

            if existing_driver:
                self.is_also_driver.setChecked(True)
                self.num_permis.setText(getattr(existing_driver, 'num_permis', '') or '')
                if hasattr(existing_driver, 'cat_permis') and existing_driver.cat_permis:
                    idx = self.cat_permis.findText(existing_driver.cat_permis)
                    if idx >= 0:
                        self.cat_permis.setCurrentIndex(idx)
                if hasattr(existing_driver, 'date_permis') and existing_driver.date_permis:
                    self.date_permis.setDate(self._to_qdate(existing_driver.date_permis))

                if hasattr(self, 'driver_specialite') and hasattr(existing_driver, 'specialite'):
                    spec = existing_driver.specialite or ''
                    idx = self.driver_specialite.findText(spec)
                    if idx >= 0:
                        self.driver_specialite.setCurrentIndex(idx)
                    elif spec:
                        self.driver_specialite.setCurrentText(spec)

                if hasattr(self, 'driver_experience') and hasattr(existing_driver, 'annees_experience'):
                    exp = str(getattr(existing_driver, 'annees_experience', 0) or 0)
                    idx = self.driver_experience.findText(exp)
                    if idx >= 0:
                        self.driver_experience.setCurrentIndex(idx)
                    else:
                        self.driver_experience.setCurrentText(exp)

                if hasattr(self, 'driver_code'):
                    self.driver_code.setText(
                        getattr(existing_driver, 'code_chauffeur', '') or 'Généré automatiquement'
                    )

        # ═════════ CHAUFFEUR PUR ═════════
        elif source_type == 'driver':
            # Code chauffeur
            if hasattr(self, 'driver_code'):
                code = getattr(data_obj, 'code_chauffeur', '') or ''
                if code:
                    self.driver_code.setText(code)
                    self.driver_code.setStyleSheet("""
                        QLineEdit#readonly {
                            background: #f1f5f9;
                            color: #2563eb;
                            font-weight: bold;
                            border: 2px solid #2563eb;
                            border-radius: 8px;
                            padding: 9px 14px;
                        }
                    """)
                else:
                    self.driver_code.setText("Généré automatiquement")

            # Spécialité
            if hasattr(self, 'driver_specialite'):
                spec = getattr(data_obj, 'specialite', '') or ''
                idx = self.driver_specialite.findText(spec)
                if idx >= 0:
                    self.driver_specialite.setCurrentIndex(idx)
                elif spec:
                    self.driver_specialite.setCurrentText(spec)

            # Années d'expérience
            if hasattr(self, 'driver_experience'):
                exp = str(getattr(data_obj, 'annees_experience', 0) or 0)
                idx = self.driver_experience.findText(exp)
                if idx >= 0:
                    self.driver_experience.setCurrentIndex(idx)
                else:
                    self.driver_experience.setCurrentText(exp)

            # Souscripteur associé (obligatoire)
            if hasattr(self, 'driver_subscriber_link'):
                if self.driver_subscriber_link.count() <= 1:
                    self._load_subscribers()
                subscriber_id = getattr(data_obj, 'subscriber_id', None)
                if subscriber_id:
                    for i in range(self.driver_subscriber_link.count()):
                        if self.driver_subscriber_link.itemData(i) == subscriber_id:
                            self.driver_subscriber_link.setCurrentIndex(i)
                            break

            # Si le driver est rattaché à un assuré, cocher aussi la case (informatif)
            assure_id = getattr(data_obj, 'assure_id', None)
            if assure_id:
                self.is_also_driver.setChecked(True)

        # ─────────────────────────────────────────────
        # 9. Rafraîchir la visibilité après tous les chargements
        # ─────────────────────────────────────────────
        self._update_visibility()

    # def _on_type_changed(self, index):
    #     self.nom.setPlaceholderText("Nom complet du chauffeur")

    def _on_type_changed(self, index):
        self._update_visibility()
        combo = self.type_client.currentText()

        if combo == "Chauffeur":
            self._load_subscribers()
            self._generate_and_set_driver_code()
        elif combo == "Assuré":
            self._load_subscribers()
            self._generate_and_set_assure_code()
        else:  # Souscripteur
            self._generate_and_set_client_code()

        if combo == "Souscripteur":
            self.nom.setPlaceholderText("Nom / Raison sociale")
        elif combo == "Assuré":
            self.nom.setPlaceholderText("Nom complet de l'assuré")
        else:
            self.nom.setPlaceholderText("Nom complet du chauffeur")

    def toggle_maximize(self):
        """Bascule plein écran"""
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()
    
    def _generate_assure_code(self):
        nom = self.nom.text().strip().upper() if hasattr(self, 'nom') and self.nom.text().strip() else "ASS"
        prefix = nom[:3] if len(nom) >= 3 else nom + "XX"
        short_uuid = datetime.now().strftime('%Y%m%d%H%M%S')
        return f"ASS-{prefix}-{short_uuid}"

    def _generate_and_set_assure_code(self):
        if hasattr(self, 'assure_code'):
            code = self._generate_assure_code()
            self.assure_code.setText(code)
            self.assure_code.setStyleSheet("""
                QLineEdit#readonly {
                    background: #f1f5f9;
                    color: #2563eb;
                    font-weight: bold;
                    border: 2px solid #2563eb;
                    border-radius: 8px;
                    padding: 9px 14px;
                }
            """)
    # ============================================================
    # CAMÉRA
    # ============================================================
    
    def toggle_camera(self):
        """Active/désactive la caméra"""
        if self.cap is None:
            self.cap = cv2.VideoCapture(0)
            if self.cap.isOpened():
                self.timer.start(30)
                self.btn_power.setText("🔴 Éteindre")
                self.btn_power.setStyleSheet("""
                    QPushButton {
                        background: #ef4444;
                        color: white;
                        padding: 10px;
                        border-radius: 8px;
                        font-weight: 600;
                        font-size: 12px;
                        border: none;
                        min-height: 38px;
                    }
                    QPushButton:hover {
                        background: #dc2626;
                    }
                """)
                self.btn_snap.setEnabled(True)
                self.camera_view.setStyleSheet("""
                    background: #0f172a;
                    border-radius: 12px;
                    border: 3px solid #10b981;
                """)
                self.status_dot.setStyleSheet("background: #10b981; border-radius: 4px;")
                self.status_label.setText("Caméra active")
                self.status_label.setStyleSheet("color: #10b981; font-size: 11px; font-weight: 600;")
            else:
                QMessageBox.critical(self, "Erreur", "Impossible d'accéder à la webcam.")
                self.cap = None
        else:
            self.stop_camera()

    def stop_camera(self):
        """Arrête la caméra"""
        self.timer.stop()
        if self.cap:
            self.cap.release()
        self.cap = None
        
        self.camera_view.clear()
        self.camera_view.setText("APPAREIL PHOTO")
        self.camera_view.setStyleSheet("""
            background: #0f172a;
            border-radius: 12px;
            color: #64748b;
            font-size: 14px;
            border: 3px dashed #475569;
        """)
        self.btn_power.setText("📷 Allumer")
        self.btn_power.setStyleSheet("""
            QPushButton {
                background: #1e293b;
                color: white;
                padding: 10px;
                border-radius: 8px;
                font-weight: 600;
                font-size: 12px;
                border: none;
                min-height: 38px;
            }
            QPushButton:hover {
                background: #0f172a;
            }
        """)
        self.btn_snap.setEnabled(False)
        self.status_dot.setStyleSheet("background: #94a3b8; border-radius: 4px;")
        self.status_label.setText("Caméra éteinte")
        self.status_label.setStyleSheet("color: #64748b; font-size: 11px;")

    def _update_frame(self):
        """Met à jour le flux vidéo"""
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.flip(frame, 1)
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = frame.shape
            img = QImage(frame.data, w, h, ch * w, QImage.Format_RGB888)
            self.camera_view.setPixmap(QPixmap.fromImage(img).scaled(
                self.camera_view.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
            ))

    def capture_photo(self):
        """Capture une photo"""
        ret, frame = self.cap.read()
        if ret:
            self.captured_image = frame
            self.stop_camera()
            
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = frame_rgb.shape
            img = QImage(frame_rgb.data, w, h, ch * w, QImage.Format_RGB888)
            self.camera_view.setPixmap(QPixmap.fromImage(img).scaled(
                self.camera_view.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
            ))
            self.camera_view.setStyleSheet("""
                border: 4px solid #10b981;
                border-radius: 12px;
                background: #0f172a;
            """)
            self.btn_clear.setEnabled(True)
            self.status_dot.setStyleSheet("background: #2563eb; border-radius: 4px;")
            self.status_label.setText("Photo capturée ✅")
            self.status_label.setStyleSheet("color: #2563eb; font-size: 11px; font-weight: 600;")
            QMessageBox.information(self, "Succès", "📸 Photo capturée avec succès !")

    def clear_photo(self):
        """Efface la photo"""
        self.captured_image = None
        self.camera_view.clear()
        self.camera_view.setText("APPAREIL PHOTO")
        self.camera_view.setStyleSheet("""
            background: #0f172a;
            border-radius: 12px;
            color: #64748b;
            font-size: 14px;
            border: 3px dashed #475569;
        """)
        self.btn_clear.setEnabled(False)
        self.status_dot.setStyleSheet("background: #94a3b8; border-radius: 4px;")
        self.status_label.setText("Photo effacée")
        self.status_label.setStyleSheet("color: #64748b; font-size: 11px;")

    # def validate_and_save(self):
    #     """Valide et sauvegarde — délègue la logique au contrôleur."""
    #     errors = self._validate()
    #     if errors:
    #         QMessageBox.warning(
    #             self, "⚠️ Champs obligatoires",
    #             "Veuillez corriger les erreurs suivantes :\n\n" + "\n".join(errors)
    #         )
    #         return

    #     try:
    #         data = self._get_data()

    #         # ✅ Cas chauffeur pur (type_client == "Chauffeur")
    #         if self.type_client.currentText() == "Chauffeur":
    #             if self.mode == "edit" and self.contact_data:
    #                 result = self.controller.contacts.update_driver(self.contact_data.id, data)
    #             else:
    #                 result = self.controller.contacts.create_driver(data)
    #         else:
    #             # ✅ Cas souscripteur (avec ou sans case "aussi chauffeur")
    #             result = self.controller.contacts.create_or_update_contact(
    #                 data,
    #                 contact_id=(
    #                     self.contact_data.id
    #                     if self.mode == "edit" and self.contact_data
    #                     else None
    #                 ),
    #             )

    #         if result and result[1]:
    #             self.contact_saved.emit(result[0])
    #             QMessageBox.information(self, "✅ Succès", result[2])
    #             self.accept()
    #         else:
    #             QMessageBox.critical(
    #                 self, "❌ Erreur",
    #                 result[2] if result else "Erreur inconnue"
    #             )

    #     except Exception as e:
    #         QMessageBox.critical(self, "❌ Erreur", f"Erreur : {str(e)}")
    #         import traceback
    #         traceback.print_exc()

    def validate_and_save(self):
        errors = self._validate()
        if errors:
            QMessageBox.warning(
                self, "⚠️ Champs obligatoires",
                "Veuillez corriger les erreurs suivantes :\n\n" + "\n".join(errors)
            )
            return

        try:
            data = self._get_data()
            combo = self.type_client.currentText()

            if combo == "Chauffeur":
                if self.mode == "edit" and self.contact_data:
                    result = self.controller.contacts.update_driver(self.contact_data.id, data)
                else:
                    result = self.controller.contacts.create_driver(data)

            elif combo == "Assuré":
                result = self.controller.contacts.create_or_update_assure(
                    data,
                    assure_id=(
                        self.contact_data.id
                        if self.mode == "edit" and self.contact_data
                        else None
                    ),
                )

            else:  # Souscripteur
                result = self.controller.contacts.create_or_update_contact(
                    data,
                    contact_id=(
                        self.contact_data.id
                        if self.mode == "edit" and self.contact_data
                        else None
                    ),
                )

            if result and result[1]:
                self.contact_saved.emit(result[0])
                QMessageBox.information(self, "✅ Succès", result[2])
                self.accept()
            else:
                QMessageBox.critical(
                    self, "❌ Erreur",
                    result[2] if result else "Erreur inconnue"
                )

        except Exception as e:
            QMessageBox.critical(self, "❌ Erreur", f"Erreur : {str(e)}")
            import traceback
            traceback.print_exc()

    # def _validate(self):
    #     errors = []

    #     if not self.nom.text().strip():
    #         errors.append("❌ Nom / Raison sociale obligatoire")

    #     is_driver_type = self.type_client.currentText() == "Chauffeur"
    #     also_driver = self._is_subscriber_also_driver()

    #     if is_driver_type:
    #         if not self.driver_subscriber_link.currentData():
    #             errors.append("❌ Un chauffeur doit être lié à un souscripteur")
    #         if not self.num_permis.text().strip():
    #             errors.append("❌ N° de permis obligatoire pour un chauffeur")

    #     if also_driver:
    #         # On ne peut pas lier un souscripteur à lui-même dans driver_subscriber_link
    #         # donc pas de contrôle sur ce champ ici.
    #         if not self.num_permis.text().strip():
    #             errors.append("❌ N° de permis obligatoire si le souscripteur est aussi chauffeur")

    #     niu_value = self.num_contribuable.text().strip().upper()
    #     if not niu_value or len(niu_value) <= 1:
    #         errors.append("❌ N° Contribuable (NIU) obligatoire")
    #     elif not self._is_valid_niu(niu_value):
    #         expected = self._expected_niu_prefix()
    #         errors.append(
    #             f"❌ NIU invalide : format attendu {expected} + 12 chiffres + 1 lettre "
    #             f"(ex : {expected}012345678901A)"
    #         )

    #     return errors

    def _validate(self):
        errors = []
        combo = self.type_client.currentText()
        also_driver = self._is_also_driver()
        also_assure = self._is_also_assure()

        if not self.nom.text().strip():
            errors.append("❌ Nom / Raison sociale obligatoire")

        niu_value = self.num_contribuable.text().strip().upper()
        niu_required = combo in ("Souscripteur", "Assuré") or also_assure
        if niu_required:
            if not niu_value or len(niu_value) <= 1:
                errors.append("❌ N° Contribuable (NIU) obligatoire")
            elif not self._is_valid_niu(niu_value):
                expected = self._expected_niu_prefix()
                errors.append(
                    f"❌ NIU invalide : format attendu {expected} + 12 chiffres + 1 lettre "
                    f"(ex : {expected}012345678901A)"
                )
        elif niu_value and len(niu_value) > 1 and not self._is_valid_niu(niu_value):
            errors.append("❌ NIU invalide (format attendu : [MP] + 12 chiffres + 1 lettre)")

        if combo == "Chauffeur":
            if not self.driver_subscriber_link.currentData():
                errors.append("❌ Un chauffeur doit être lié à un souscripteur")
            if not self.num_permis.text().strip():
                errors.append("❌ N° de permis obligatoire pour un chauffeur")

        if combo == "Assuré":
            if not self.assure_subscriber_link.currentData():
                errors.append("❌ Un assuré doit être lié à un souscripteur")

        if also_driver:
            if not self.num_permis.text().strip():
                errors.append("❌ N° de permis obligatoire si l'entité est aussi chauffeur")

        return errors

    # def _get_data(self):
    #     is_driver_type = self.type_client.currentText() == "Chauffeur"
    #     also_driver = self._is_subscriber_also_driver()

    #     data = {
    #         "type_client": self.type_client.currentText(),
    #         "statut": self.statut.currentText(),
    #         "nature": self.nature.currentText(),
    #         "charge_clientele": self.charge_client.text().strip(),
    #         "civilite": self.civilite.currentText(),
    #         "nom": self.nom.text().strip().upper(),
    #         "prenom": self.prenom.text().strip().title() if self.prenom.isVisible() else "",
    #         "date_naissance": self.date_naiss.date().toPython() if self.date_naiss.isVisible() else None,
    #         "nationalite": self.nationalite.currentText().strip(),
    #         "num_contribuable": self.num_contribuable.text().strip().upper(),
    #         "telephone": self.tel.text().strip(),
    #         "fax": self.fax.text().strip(),
    #         "email": self.email.text().strip().lower(),
    #         "adresse": self.adresse.text().strip(),
    #         "ville": self.ville.currentText().strip(),
    #         "cat_permis": self.cat_permis.currentText() if self.permis_container.isVisible() else "",
    #         "num_permis": self.num_permis.text().strip() if self.permis_container.isVisible() else "",
    #         "date_permis": self.date_permis.date().toPython() if self.permis_container.isVisible() else None,
    #         "notes": self.notes.text().strip(),
    #     }

    #     # --- Spécifique Souscripteur (et pas aussi chauffeur) ---
    #     if not is_driver_type:
    #         data.update({
    #             "code_client": self.subscriber_code.text().strip() if hasattr(self, 'subscriber_code') else "",
    #             "profession": self.profession.currentText() if hasattr(self, 'profession') and self.profession.isVisible() else "",
    #             "cat_socio_prof": self.cat_socio_prof.currentText() if hasattr(self, 'cat_socio_prof') and self.cat_socio_prof.isVisible() else "",
    #         })

    #     # --- Spécifique Chauffeur (type = chauffeur OU souscripteur aussi chauffeur) ---
    #     if is_driver_type or also_driver:
    #         code_chauffeur = self.driver_code.text().strip() if hasattr(self, 'driver_code') else ""
    #         if not code_chauffeur or code_chauffeur == "Généré automatiquement":
    #             nom_prefix = self.nom.text().strip().upper()[:3] or "DRV"
    #             code_chauffeur = f"{nom_prefix}-{uuid.uuid4().hex[:8].upper()}"

    #         data.update({
    #             "code_chauffeur": code_chauffeur,
    #             "specialite": self.driver_specialite.currentText() if hasattr(self, 'driver_specialite') else "",
    #             "annees_experience": int(self.driver_experience.currentText()) if hasattr(self, 'driver_experience') and self.driver_experience.currentText().isdigit() else 0,
    #             "subscriber_id": (
    #                 self.driver_subscriber_link.currentData()
    #                 if is_driver_type and hasattr(self, 'driver_subscriber_link')
    #                 else None
    #             ),
    #         })

    #     # ✅ Marquer le mode "aussi chauffeur" pour le contrôleur
    #     data["also_driver"] = also_driver

    #     return data

    def _get_data(self):
        combo = self.type_client.currentText()
        also_driver = self._is_also_driver()
        also_assure = self._is_also_assure()

        data = {
            "type_client": combo,
            "statut": self.statut.currentText(),
            "nature": self.nature.currentText(),
            "charge_clientele": self.charge_client.text().strip(),
            "civilite": self.civilite.currentText(),
            "nom": self.nom.text().strip().upper(),
            "prenom": self.prenom.text().strip().title() if self.prenom.isVisible() else "",
            "date_naissance": self.date_naiss.date().toPython() if self.date_naiss.isVisible() else None,
            "nationalite": self.nationalite.currentText().strip(),
            "num_contribuable": self.num_contribuable.text().strip().upper(),
            "telephone": self.tel.text().strip(),
            "fax": self.fax.text().strip(),
            "email": self.email.text().strip().lower(),
            "adresse": self.adresse.text().strip(),
            "ville": self.ville.currentText().strip(),
            "notes": self.notes.text().strip(),
            "cat_permis": self.cat_permis.currentText() if self.permis_container.isVisible() else "",
            "num_permis": self.num_permis.text().strip() if self.permis_container.isVisible() else "",
            "date_permis": self.date_permis.date().toPython() if self.permis_container.isVisible() else None,
        }

        # Souscripteur
        if combo == "Souscripteur" and not also_assure:
            data["code_client"] = self.subscriber_code.text().strip() if hasattr(self, 'subscriber_code') else ""
            data["profession"] = self.profession.currentText() if self.profession.isVisible() else ""
            data["cat_socio_prof"] = self.cat_socio_prof.currentText() if self.cat_socio_prof.isVisible() else ""

        # Assuré
        if combo == "Assuré" or also_assure:
            code_assure = self.assure_code.text().strip() if hasattr(self, 'assure_code') else ""
            if not code_assure or code_assure == "Généré automatiquement":
                nom_prefix = self.nom.text().strip().upper()[:3] or "ASS"
                code_assure = f"ASS-{nom_prefix}-{uuid.uuid4().hex[:8].upper()}"
            data["code_assure"] = code_assure
            data["lien_avec_souscripteur"] = self.lien_souscripteur.currentText() if hasattr(self, 'lien_souscripteur') else ""
            data["profession"] = self.assure_profession.currentText() if hasattr(self, 'assure_profession') else data.get("profession", "")
            data["cat_socio_prof"] = self.assure_cat_socio.currentText() if hasattr(self, 'assure_cat_socio') else data.get("cat_socio_prof", "")
            if combo == "Assuré":
                data["subscriber_id"] = (
                    self.assure_subscriber_link.currentData()
                    if hasattr(self, 'assure_subscriber_link') else None
                )

        # Chauffeur
        if combo == "Chauffeur" or also_driver:
            code_chauffeur = self.driver_code.text().strip() if hasattr(self, 'driver_code') else ""
            if not code_chauffeur or code_chauffeur == "Généré automatiquement":
                nom_prefix = self.nom.text().strip().upper()[:3] or "DRV"
                code_chauffeur = f"{nom_prefix}-{uuid.uuid4().hex[:8].upper()}"
            data["code_chauffeur"] = code_chauffeur
            data["specialite"] = self.driver_specialite.currentText() if hasattr(self, 'driver_specialite') else ""
            data["annees_experience"] = (
                int(self.driver_experience.currentText())
                if hasattr(self, 'driver_experience') and self.driver_experience.currentText().isdigit()
                else 0
            )
            if combo == "Chauffeur":
                data["subscriber_id"] = (
                    self.driver_subscriber_link.currentData()
                    if hasattr(self, 'driver_subscriber_link') else None
                )

        data["also_driver"] = also_driver
        data["also_assure"] = also_assure
        return data

    def _to_qdate(self, dt):
        """Convertit datetime en QDate"""
        if dt is None:
            return QDate.currentDate()
        if isinstance(dt, datetime):
            return QDate(dt.year, dt.month, dt.day)
        if hasattr(dt, 'year'):
            return QDate(dt.year, dt.month, dt.day)
        return QDate.currentDate()

    def closeEvent(self, event):
        """Gère la fermeture de la fenêtre"""
        # ✅ Arrêter la caméra si elle est active
        if hasattr(self, 'cap') and self.cap is not None:
            self.stop_camera()
        
        # ✅ Arrêter le timer
        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()
        
        event.accept()

    def _generate_client_code(self):
        """
        Génère un code client unique
        
        Format: CL-{PREMIERES_LETTRES_NOM}-{UUID_COURT}
        Exemple: CL-DUP-7F3A2B1C
        """
        import uuid
        from datetime import datetime
        
        # Récupérer les premières lettres du nom si disponible
        nom = self.nom.text().strip().upper() if hasattr(self, 'nom') and self.nom.text().strip() else "CLT"
        prefix = nom[:3] if len(nom) >= 3 else nom + "XX"
        
        # Générer un UUID court (8 premiers caractères)
        short_uuid = datetime.now().strftime('%Y%m%d%H%M%S')
        
        return f"CL-{prefix}-{short_uuid}"

    def _generate_driver_code(self):
        """
        Génère un code chauffeur unique
        
        Format: DRV-{PREMIERES_LETTRES_NOM}-{UUID_COURT}
        Exemple: DRV-DUP-7F3A2B1C
        """
        import uuid
        from datetime import datetime
        # Récupérer les premières lettres du nom si disponible
        nom = self.nom.text().strip().upper() if hasattr(self, 'nom') and self.nom.text().strip() else "DRV"
        prefix = nom[:3] if len(nom) >= 3 else nom + "XX"
        
        # Générer un UUID court (8 premiers caractères)
        short_uuid = datetime.now().strftime('%Y%m%d%H%M%S')
        
        return f"DRV-{prefix}-{short_uuid}"

    def _generate_and_set_client_code(self):
        """Génère et affiche le code client dans le champ dédié"""
        if hasattr(self, 'subscriber_code'):
            code = self._generate_client_code()
            self.subscriber_code.setText(code)
            self.subscriber_code.setStyleSheet("""
                QLineEdit#readonly {
                    background: #f1f5f9;
                    color: #2563eb;
                    font-weight: bold;
                    border: 2px solid #2563eb;
                    border-radius: 8px;
                    padding: 9px 14px;
                }
            """)

    def _create_assured_fields(self):
        """Champs spécifiques assuré."""
        widget = QWidget()
        layout = QGridLayout(widget)
        layout.setSpacing(12)
        layout.setContentsMargins(0, 5, 0, 5)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 1)
        layout.setColumnStretch(2, 1)

        # Code assuré
        self.assure_code = QLineEdit()
        self.assure_code.setPlaceholderText("Généré automatiquement")
        self.assure_code.setObjectName("readonly")
        self.assure_code.setReadOnly(True)
        layout.addWidget(QLabel("Code assuré"), 0, 0)
        layout.addWidget(self.assure_code, 1, 0)

        # Lien avec souscripteur
        self.lien_souscripteur = QComboBox()
        self.lien_souscripteur.addItems([
            "Lui-même", "Conjoint(e)", "Enfant", "Salarié",
            "Ascendant", "Autre"
        ])
        self.lien_souscripteur.setEditable(True)
        self.lien_souscripteur.setStyleSheet(self.combo_popup_style)
        layout.addWidget(QLabel("Lien avec le souscripteur"), 0, 1)
        layout.addWidget(self.lien_souscripteur, 1, 1)

        # Profession
        self.assure_profession = QComboBox()
        self.assure_profession.addItems([
            "Agent commercial", "Agent de recouvrement", "Agriculteur",
            "Artisan", "Conjoint", "Employeur", "Religieux",
            "Retraité", "Salarié", "Sans emploi", "VRP", "Autre profession"
        ])
        self.assure_profession.setEditable(True)
        self.assure_profession.setStyleSheet(self.combo_popup_style)
        layout.addWidget(QLabel("Profession"), 0, 2)
        layout.addWidget(self.assure_profession, 1, 2)

        # Catégorie socio-pro
        self.assure_cat_socio = QComboBox()
        self.assure_cat_socio.addItems([
            "Cadre supérieur", "Profession libérale", "Employé",
            "Ouvrier", "Commerçant", "Industriel", "Sans profession"
        ])
        self.assure_cat_socio.setEditable(True)
        self.assure_cat_socio.setStyleSheet(self.combo_popup_style)
        layout.addWidget(QLabel("Catégorie socio-professionnelle"), 2, 0)
        layout.addWidget(self.assure_cat_socio, 3, 0)

        # Souscripteur associé (obligatoire en mode Assuré pur)
        lbl = QLabel("Souscripteur associé *")
        lbl.setStyleSheet("color: #dc2626; font-weight: 600;")
        layout.addWidget(lbl, 2, 1, 1, 2)

        self.assure_subscriber_link = QComboBox()
        self.assure_subscriber_link.setPlaceholderText("Sélectionner un souscripteur...")
        self.assure_subscriber_link.setStyleSheet(self.combo_popup_style)
        layout.addWidget(self.assure_subscriber_link, 3, 1, 1, 2)

        layout.setRowStretch(4, 1)
        return widget

    def _generate_and_set_driver_code(self):
        """Génère et affiche le code chauffeur dans le champ dédié"""
        if hasattr(self, 'driver_code'):
            code = self._generate_driver_code()
            self.driver_code.setText(code)
            self.driver_code.setStyleSheet("""
                QLineEdit#readonly {
                    background: #f1f5f9;
                    color: #2563eb;
                    font-weight: bold;
                    border: 2px solid #2563eb;
                    border-radius: 8px;
                    padding: 9px 14px;
                }
            """)