
import os
import re
from datetime import date, datetime, timedelta
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QListWidget, QListWidgetItem, QVBoxLayout, 
    QHBoxLayout, QGridLayout, QProgressBar, QLabel, QLineEdit, 
    QComboBox, QPushButton, QFrame, QGraphicsDropShadowEffect, 
    QWidget, QScrollArea, QTextEdit, QDateEdit, QMessageBox, 
    QApplication, QGroupBox, QSplitter, QTabWidget, QFormLayout,
    QSpinBox, QDoubleSpinBox, QButtonGroup, QRadioButton, QSizePolicy
)
from PySide6.QtCore import Qt, QPoint, QDate, QPropertyAnimation, QEasingCurve, QTimer
from PySide6.QtGui import QColor, QPixmap, QFont, QLinearGradient, QBrush

import socket
import platform
import requests

from core.widgets.global_loader import get_global_loader
from core.workers.database_worker import async_query
from addons.Automobiles.controllers.compagnies_controller import CompagnieController

# Importer le style unifié
from addons.Automobiles.views.style import Colors, Fonts, Spacing, create_shadow

def _round_int(self, value):
    """
    Arrondit une valeur à l'entier le plus proche
    
    Args:
        value: Valeur à arrondir (float, int, str)
    
    Returns:
        int: Valeur arrondie
    """
    try:
        return int(round(float(value)))
    except (ValueError, TypeError):
        return 0

VEHICLE_BRANDS = [
    "ACURA", "ALFA ROMEO", "ALPINE", "ASTON MARTIN", "AUDI", "BENTLEY", "BMW",
    "BUGATTI", "BUICK", "CADILLAC", "CHERY", "CHEVROLET", "CHRYSLER", "CITROEN",
    "DACIA", "DAEWOO", "DAIHATSU", "DODGE", "DS", "FERRARI", "FIAT", "FORD",
    "GEELY", "GMC", "GREAT WALL", "HONDA", "HUMMER", "HYUNDAI", "INFINITI",
    "ISUZU", "JAGUAR", "JEEP", "KIA", "LAMBORGHINI", "LANCIA", "LAND ROVER",
    "LEXUS", "LINCOLN", "LOTUS", "MASERATI", "MAYBACH", "MAZDA", "MCLAREN",
    "MERCEDES-BENZ", "MG", "MINI", "MITSUBISHI", "NISSAN", "OPEL", "PEUGEOT",
    "PONTIAC", "PORSCHE", "RENAULT", "ROLLS-ROYCE", "ROVER", "SAAB", "SEAT",
    "SKODA", "SMART", "SSANGYONG", "SUBARU", "SUZUKI", "TESLA", "TOYOTA",
    "VOLKSWAGEN", "VOLVO", "YUCHAI", "ZX"
]

class VehicleForm(QDialog):
    """
    Formulaire complet de gestion des véhicules
    Conforme aux spécifications API ASAC
    """
    FIELD_STYLE = """
        QLineEdit, QComboBox, QDateEdit, QTextEdit, QSpinBox, QDoubleSpinBox {
            border: 2px solid #e2e8f0;
            border-radius: 12px;
            padding: 10px 14px;
            background-color: white;
            font-size: 13px;
            color: #2d3748;
            font-family: 'Segoe UI';
        }
        QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTextEdit:focus {
            border-color: #3498db;
            background-color: #f0f9ff;
        }
        QLabel {
            color: #4a5568;
            font-weight: 600;
            font-size: 12px;
            margin-bottom: 4px;
        }
    """
    
    GROUP_STYLE = """
        QGroupBox {
            font-size: 14px;
            font-weight: bold;
            border: 2px solid #e2e8f0;
            border-radius: 16px;
            margin-top: 12px;
            padding-top: 12px;
            background: white;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 20px;
            padding: 0 12px 0 12px;
            color: #2c3e50;
        }
    """
    # Constantes pour les codes ASAC
    ASAC_CUSTOMER_TYPES = {
        "TSPP": "Personne Physique",
        "TSPM": "Personne Morale"
    }
    
    ASAC_VEHICLE_CATEGORIES = {
        "VP01": "Véhicule de tourisme (Personne physique)",
        "VP02": "Transport pour propre compte",
        "VP03": "Transport public de marchandises",
        "VP04": "Transport public de voyageurs",
        "VP05": "Véhicule motorisé à 2 ou 3 roues",
        "VP06": "Véhicule des garagistes",
        "VP07": "Véhicule d'auto-écoles",
        "VP08": "Véhicule de location",
        "VP09": "Engin de chantier",
        "VP10": "Véhicules spéciaux",
        "VP11": "Catégorie 11",
        "VP12": "Véhicule de tourisme (Personne morale)"
    }
    
    ASAC_VEHICLE_GENRES = {
        "GV01": "Camion",
        "GV02": "Camionnette",
        "GV03": "Cyclomoteur (2/3 Roues)",
        "GV04": "Voiture (4 Roues)",
        "GV05": "Engins de chantiers",
        "GV06": "Car",
        "GV07": "Fourgonnette",
        "GV08": "Remorque",
        "GV09": "Scooter",
        "GV10": "Semi-remorque",
        "GV11": "Tracteur agricole",
        "GV12": "Tracteur routier"
    }
    
    ASAC_VEHICLE_TYPES = {
        "TV01": "Ambulance",
        "TV02": "Auto Car (Plus de 41 places)",
        "TV03": "Corbiard",
        "TV04": "Mini Car (9 à 40 places)",
        "TV05": "Taxi Communaux",
        "TV06": "Taxi Urbain (MATCA, VTC)",
        "TV07": "Véhicule Auto-École",
        "TV08": "Véhicule de Service Public",
        "TV09": "Véhicule de Tourisme (max 9 places, avec chauffeur)",
        "TV10": "Véhicule Particulier (PTAC max 3,5 T)",
        "TV11": "Véhicule Utilitaire",
        "TV12": "Voiture de Location",
        "TV13": "Cyclomoteur (2/3 Roues)"
    }
    
    ASAC_VEHICLE_USAGES = {
        "UV001": "Promenade ou Affaire",
        "UV201": "Transport Privé de Marchandises",
        "UV202": "Transport Privé de Produits",
        "UV203": "Vehicule Utilitaire",
        "UV204": "Vehicule Utilitaire Autre carrosserie",
        "UV301": "Commercial",
        "UV302": "Remorque",
        "UV303": "TRACTEUR",
        "UV304": "Transport Public de Marchandises",
        "UV305": "Transport Public de Produits",
        "UV601": "WW' Garage",
        "UV701": "Auto-école",
        "UV702": "Avec Double Commande",
        "UV703": "Sans Double Commande",
        "UV704": "Vehicule de Tourisme Avec Double Commande",
        "UV705": "Vehicule de Tourisme Sans Double Commande",
        "UV706": "Vehicule Utilitaire Avec Double Commande",
        "UV707": "Vehicule Utilitaire Sans Double Commande",
        "UV801": "Location",
        "UV901": "Engin de Chantier",
        "UV902": "Engins Portuaires et de Manutention",
        "UV903": "Tracteur Agricole Normal",
        "UV904": "Tracteur Agricole Spécial",
        "UV905": "Travaux de Chantiers",
        "UV906": "Travaux en Aérodromes",
        "UV907": "Vehicules pour la traction des avions",
        "UV101": "Ambulance",
        "UV102": "Corbillard",
        "UV103": "Fourgon Funéraire",
        "UV104": "Ramassage de Produits",
        "UV105": "Travaux Agricoles, Forestiers",
        "UV106": "Véhicule Collectivité Publique,Voitures de Vidange",
        "UV4A01": "Transport Public de Personnes",
        "UV4B01": "Tranport de passagers à titre Onéreux",
        "UV4B02": "Transport Public de Voyageurs",
        "UV4C01": "Transport Elèves",
        "UV4C02": "Transport Personnel",
        "UV4C03": "Transport Privé d'élèves",
        "UV5A01": "Deux Roues Personnel & Privés",
        "UV5B01": "Deux Roues Commercial",
        "UV5B02": "Moto-Taxi",
    }
    
    ASAC_VEHICLE_ENERGIES = {
        "SEES": "Essence",
        "SEDI": "Diesel",
        "SEEL": "Electrique = Tarif diesel",
        "SEHY": "Hybride",
        "SEHY-ES": "Hybride-Essence  = Tarif essence",
        "SEHY-DI": "Hybride-Diesel = Tarif diesel",
    }
    
    ASAC_CIRCULATION_ZONES = {
        "ZA": "A",
        "ZB": "B",
        "ZC": "C"
    }
    
    ASAC_INSURED_PROFESSIONS = {
        "ST01": "Agent commercial",
        "ST02": "Agent de recouvrement",
        "ST03": "Agriculteur",
        "ST04": "Artisan",
        "ST05": "Conjoint",
        "ST06": "Employeur",
        "ST07": "Religieux",
        "ST08": "Retraité",
        "ST09": "Salarié",
        "ST10": "Sans emploi",
        "ST11": "VRP (Vendeur, Représentant et Placer)",
        "ST12": "Autre profession"
    }

    def __init__(self, controller, contacts_list=None, current_user=None, data=None, mode="add", vehicle_to_edit=None):
        super().__init__()

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.controller = controller
        self.contacts = contacts_list or []
        self.current_user = current_user
        self.mode = mode
        self.initial_data = data
        self.vehicle_to_edit = vehicle_to_edit
        self.vehicle_id = vehicle_to_edit.id if hasattr(vehicle_to_edit, 'id') else None
        self.selected_cie_id = None
        self.old_pos = None
        self.is_maximized = False
        self.normal_geometry = None
        self.preselected_owner_id = data.get('owner_id') if data else None
        self._pending_tarif_data = None

        self.garanties_widgets = {}

        self.setup_ui()

        # ✅ 1. Connecter les signaux AVANT de charger les données
        self._connect_signals()

        # ✅ 2. Charger les données du véhicule
        if vehicle_to_edit:
            self.load_existing_data(vehicle_to_edit)

        if self.initial_data:
            self.fill_form(self.initial_data)

        if self.mode == "view":
            self.freeze_ui()

        self._tarif_montants = {}
        self._compagnie_reductions = {}

    def _connect_signals(self):
        """Connecte les signaux pour les calculs automatiques"""
        if hasattr(self, 'combo_zone'):
            self.combo_zone.currentTextChanged.connect(self.on_zone_changed)
        if hasattr(self, 'combo_cat'):
            self.combo_cat.currentTextChanged.connect(self.on_category_changed)
        if hasattr(self, 'combo_usage'):
            self.combo_usage.currentTextChanged.connect(self.on_usage_changed)
        if hasattr(self, 'usage_input'):
            self.usage_input.textChanged.connect(self.on_power_changed)
        
        # ✅ Correction ici : on connecte le QDateEdit de début
        if hasattr(self, 'date_debut'):
            self.date_debut.dateChanged.connect(self.on_date_changed)
            
        # ✅ Correction ici : on connecte le QSpinBox du nombre de mois
        if hasattr(self, 'mois_spin'):
            self.mois_spin.valueChanged.connect(self.on_date_changed)
            
        if hasattr(self, 'preset_combo'):
            self.preset_combo.currentIndexChanged.connect(self.on_preset_changed)

        if hasattr(self, 'code_tarif'):
            self.code_tarif.currentTextChanged.connect(self.on_code_tarif_changed)
        if hasattr(self, 'combo_fleet'):
            self.combo_fleet.currentTextChanged.connect(self.on_code_tarif_changed)

    def on_zone_changed(self, zone):
        self.update_rc_calculation_async()
        
    def on_category_changed(self, category):
        self.update_rc_calculation_async()
        
    def on_usage_changed(self, usage):
        self.update_rc_calculation_async()

    def on_power_changed(self, power):
        """Met à jour le calcul RC et la vignette lors du changement de puissance"""
        self.update_rc_calculation_async()
        
        # ✅ Mettre à jour la vignette si l'exonération est active
        if hasattr(self, 'check_exonere_dta') and self.check_exonere_dta.isChecked():
            cv_val = self.get_int_value(self.usage_input)
            
            if 2 <= cv_val <= 7:
                vignette_value = "30000"
            elif 8 <= cv_val <= 13:
                vignette_value = "50000"
            elif 14 <= cv_val <= 20:
                vignette_value = "75000"
            elif cv_val > 20:
                vignette_value = "200000"
            else:
                vignette_value = "0"
            
            idx = self.vignette.findText(vignette_value)
            if idx >= 0:
                self.vignette.setCurrentIndex(idx)
            else:
                self.vignette.setCurrentText(vignette_value)
            
            self.calculate_pttc()
        
    def on_date_changed(self, *args):
        """Recalcule les dates, la prorata et les garanties quand la date ou la durée change"""
        self._update_date_fin()
        self.calculate_prorata()
        self.refresh_all_garanties()

    def on_preset_changed(self, index):
        """Met à jour le nombre de mois quand on sélectionne un preset"""
        presets = {0: 3, 1: 6, 2: 12}
        if index in presets:
            self.mois_spin.blockSignals(True)
            self.mois_spin.setValue(presets[index])
            self.mois_spin.blockSignals(False)
            self.on_date_changed()

    def _update_date_fin(self):
        """Calcule la date de fin (QDate) et le nombre de jours"""
        if not hasattr(self, 'date_debut') or not hasattr(self, 'mois_spin'):
            return
            
        from calendar import monthrange
        from datetime import date
        
        # Date de début
        debut = self.date_debut.date()
        d_debut = date(debut.year(), debut.month(), debut.day())
        
        # Ajout des mois
        mois = self.mois_spin.value()
        total_months = d_debut.month - 1 + mois
        year = d_debut.year + total_months // 12
        month = total_months % 12 + 1
        day = min(d_debut.day, monthrange(year, month)[1])
        
        d_fin = date(year, month, day)
        
        # Mise à jour de l'UI (QLabel)
        if hasattr(self, 'date_fin'):
            self.date_fin.setText(d_fin.strftime("%d/%m/%Y"))
            
        if hasattr(self, 'nbr_jour'):
            nb_jours = (d_fin - d_debut).days
            self.nbr_jour.setText(f"{nb_jours} jours")

    def _create_classification_tab(self):
        """Crée l'onglet de classification ASAC avec ScrollArea"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # ScrollArea pour tout le contenu
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                border: none;
                background: #f1f2f6;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #cbd5e0;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #3498db;
            }
        """)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(20)
        content_layout.setContentsMargins(25, 25, 25, 25)
        
        field_style = """
            QLineEdit, QComboBox, QDateEdit {
                border: 2px solid #e2e8f0;
                border-radius: 12px;
                padding: 10px 14px;
                background-color: white;
                font-size: 13px;
                color: #2d3748;
                font-family: 'Segoe UI';
            }
            QLineEdit:focus, QComboBox:focus, QDateEdit:focus {
                border-color: #3498db;
                background-color: #f0f9ff;
            }
            QLabel {
                color: #4a5568;
                font-weight: 600;
                font-size: 12px;
                margin-bottom: 4px;
            }
        """
        
        group_style = """
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                border: 2px solid #e2e8f0;
                border-radius: 16px;
                margin-top: 12px;
                padding-top: 12px;
                background: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 20px;
                padding: 0 12px 0 12px;
                color: #2c3e50;
            }
        """
        
        # Groupe: Classification ASAC
        group_class = QGroupBox("📊 Classification ASAC")
        group_class.setStyleSheet(group_style)
        
        class_layout = QGridLayout(group_class)
        class_layout.setSpacing(15)
        class_layout.setContentsMargins(25, 25, 25, 25)
        
        # Catégorie
        class_layout.addWidget(self._create_label("🏷️", "Catégorie *"), 0, 0)
        self.asac_combo_cat = QComboBox()
        self.asac_combo_cat.setStyleSheet(field_style)
        self.asac_combo_cat.setEditable(True)
        self.asac_combo_cat.addItem("", "")
        for code, label in self.ASAC_VEHICLE_CATEGORIES.items():
            self.asac_combo_cat.addItem(f"{code} - {label}", code)
        self.asac_combo_cat.currentTextChanged.connect(self.on_category_changed)
        class_layout.addWidget(self.asac_combo_cat, 1, 0)
        
        # Genre
        class_layout.addWidget(self._create_label("🚗", "Genre *"), 0, 1)
        self.combo_genre = QComboBox()
        self.combo_genre.setStyleSheet(field_style)
        self.combo_genre.addItem("", "")
        for code, label in self.ASAC_VEHICLE_GENRES.items():
            self.combo_genre.addItem(f"{code} - {label}", code)
        class_layout.addWidget(self.combo_genre, 1, 1)
        
        # Type
        class_layout.addWidget(self._create_label("📱", "Type *"), 2, 0)
        self.combo_type = QComboBox()
        self.combo_type.setStyleSheet(field_style)
        self.combo_type.addItem("", "")
        for code, label in self.ASAC_VEHICLE_TYPES.items():
            self.combo_type.addItem(f"{code} - {label}", code)
        class_layout.addWidget(self.combo_type, 3, 0)
        
        # Usage
        class_layout.addWidget(self._create_label("📊", "Usage *"), 2, 1)
        self.combo_usage = QComboBox()
        self.combo_usage.setStyleSheet(field_style)
        self.combo_usage.addItem("", "")
        for code, label in self.ASAC_VEHICLE_USAGES.items():
            self.combo_usage.addItem(f"{code} - {label}", code)
        self.combo_usage.currentTextChanged.connect(self.on_usage_changed)
        class_layout.addWidget(self.combo_usage, 3, 1)
        
        # Énergie
        class_layout.addWidget(self._create_label("⛽", "Énergie *"), 4, 0)
        self.combo_energie = QComboBox()
        self.combo_energie.setStyleSheet(field_style)
        self.combo_energie.addItem("", "")
        for code, label in self.ASAC_VEHICLE_ENERGIES.items():
            self.combo_energie.addItem(f"{code} - {label}", code)
        class_layout.addWidget(self.combo_energie, 5, 0)
        
        # Zone de circulation
        class_layout.addWidget(self._create_label("🗺️", "Zone de circulation *"), 4, 1)
        self.combo_zone = QComboBox()
        self.combo_zone.setStyleSheet(field_style)
        self.combo_zone.addItem("", "")
        for code, label in self.ASAC_CIRCULATION_ZONES.items():
            self.combo_zone.addItem(f"{code} - {label}", code)
        self.combo_zone.currentTextChanged.connect(self.on_zone_changed)
        class_layout.addWidget(self.combo_zone, 5, 1)
        
        content_layout.addWidget(group_class)
        
        # Groupe: Options et compléments
        group_options = QGroupBox("⚙️ Options et compléments")
        group_options.setStyleSheet(group_style)
        
        options_layout = QGridLayout(group_options)
        options_layout.setSpacing(15)
        options_layout.setContentsMargins(25, 25, 25, 25)
        
        # Remorque
        self.check_remorque = QCheckBox("🚛 Véhicule avec Remorque")
        self.check_remorque.setStyleSheet("""
            QCheckBox {
                font-size: 13px;
                font-weight: 600;
                color: #4a5568;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #cbd5e0;
            }
            QCheckBox::indicator:checked {
                background-color: #3498db;
                border-color: #3498db;
            }
        """)
        # self.check_remorque.stateChanged.connect(self.on_remorque_changed)
        options_layout.addWidget(self.check_remorque, 0, 0)
        
        # Immatriculation remorque
        options_layout.addWidget(self._create_label("🔢", "Immatriculation Remorque"), 1, 0)
        self.remorque_immat = QLineEdit()
        self.remorque_immat.setPlaceholderText("Immatriculation de la remorque")
        # self.remorque_immat.setText(self.immat_input.textChanged())
        self.remorque_immat.setStyleSheet(field_style)
        # self.remorque_immat.setEnabled(False)
        options_layout.addWidget(self.remorque_immat, 2, 0)
        
        # Matières inflammables
        self.check_inflammable = QCheckBox("🔥 Remorque transportant des matières inflammables")
        self.check_inflammable.setStyleSheet("""
            QCheckBox {
                font-size: 13px;
                font-weight: 600;
                color: #4a5568;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #cbd5e0;
            }
            QCheckBox::indicator:checked {
                background-color: #3498db;
                border-color: #3498db;
            }
        """)
        # self.check_inflammable.setEnabled(False)
        options_layout.addWidget(self.check_inflammable, 0, 1)
        
        # Double commande (auto-école)
        self.check_double_commande = QCheckBox("🎓 Double commande (Auto-école)")
        self.check_double_commande.setStyleSheet("""
            QCheckBox {
                font-size: 13px;
                font-weight: 600;
                color: #4a5568;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #cbd5e0;
            }
            QCheckBox::indicator:checked {
                background-color: #3498db;
                border-color: #3498db;
            }
        """)
        options_layout.addWidget(self.check_double_commande, 1, 1)
        
        # RC élèves (auto-école)
        self.check_rc_eleves = QCheckBox("👨‍🎓 Garantie RC élèves (Auto-école)")
        self.check_rc_eleves.setStyleSheet("""
            QCheckBox {
                font-size: 13px;
                font-weight: 600;
                color: #4a5568;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #cbd5e0;
            }
            QCheckBox::indicator:checked {
                background-color: #3498db;
                border-color: #3498db;
            }
        """)
        options_layout.addWidget(self.check_rc_eleves, 2, 1)
        
        # Engin portuaire
        self.check_engin_portuaire = QCheckBox("⚓ Engin portuaire")
        self.check_engin_portuaire.setStyleSheet("""
            QCheckBox {
                font-size: 13px;
                font-weight: 600;
                color: #4a5568;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #cbd5e0;
            }
            QCheckBox::indicator:checked {
                background-color: #3498db;
                border-color: #3498db;
            }
        """)
        options_layout.addWidget(self.check_engin_portuaire, 3, 1)
        
        content_layout.addWidget(group_options)
        content_layout.addStretch()
        
        scroll.setWidget(content_widget)
        layout.addWidget(scroll)
        
        return tab

    def on_fleet_changed(self, libelle):
        """Met à jour le code tarif en fonction du libellé"""
        if libelle:
            # Chercher le code correspondant
            for i in range(self.combo_fleet.count()):
                data = self.combo_fleet.itemData(i)
                if data and data.get('libelle') == libelle:
                    code = data.get('code')
                    if code:
                        self.code_tarif.setCurrentText(code)
                    break

    # def calculate_prorata(self):
    #     try:
    #         d_debut = self.date_debut.date().toPython()
    #         d_fin = self.date_fin.date().toPython()
    #         nbr_jr = (max(0, (d_fin - d_debut).days))
            
    #         self.nbr_jour.setText(str(nbr_jr))
    #         return nbr_jr / 365.0 if nbr_jr > 0 else 1
    #     except Exception:
    #         return 1

    def calculate_prorata(self):
        try:
            from calendar import monthrange
            from datetime import date
            
            debut = self.date_debut.date()
            d_debut = date(debut.year(), debut.month(), debut.day())
            
            # On recalcule la date de fin à partir des mois
            mois = self.mois_spin.value()
            total_months = d_debut.month - 1 + mois
            year = d_debut.year + total_months // 12
            month = total_months % 12 + 1
            day = min(d_debut.day, monthrange(year, month)[1])
            d_fin = date(year, month, day)
            
            nbr_jr = (d_fin - d_debut).days
            
            # Mise à jour du label si besoin
            if hasattr(self, 'nbr_jour'):
                self.nbr_jour.setText(f"{nbr_jr} jours")
                
            return nbr_jr / 365.0 if nbr_jr > 0 else 1
        except Exception as e:
            print(f"Erreur calculate_prorata: {e}")
            return 1

    def setup_ui(self):
        """Configure l'interface utilisateur avec style unifié"""
        self.resize(1100, 900)
        self.setMinimumSize(1000, 800)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(0)

        # Carte principale
        self.card = QFrame()
        self.card.setObjectName("MainCard")
        self.card.setStyleSheet(f"""
            QFrame#MainCard {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {Colors.WHITE}, stop:1 {Colors.GRAY_50});
                border-radius: 24px;
                border: 1px solid rgba(0,0,0,0.08);
            }}
        """)
        
        shadow = create_shadow(blur=40, offset_y=10, color=QColor(0, 0, 0, 40))
        self.card.setGraphicsEffect(shadow)
        
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        # --- HEADER GRADIENT ---
        self._setup_header(card_layout)
        
        # --- BANNIÈRE D'ALERTE ---
        # self._setup_alert_banner(card_layout)
        
        # --- CONTENU AVEC ONGLETS ---
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet(f"""
            QTabWidget::pane {{
                border: none;
                background: transparent;
            }}
            QTabBar::tab {{
                padding: 10px 20px;
                font-weight: 600;
                font-size: 13px;
                border-radius: 10px 10px 0 0;
                margin-right: 4px;
                color: {Colors.TEXT_SECONDARY};
            }}
            QTabBar::tab:selected {{
                background: {Colors.PRIMARY};
                color: {Colors.WHITE};
            }}
            QTabBar::tab:hover:!selected {{
                background: {Colors.GRAY_200};
                color: {Colors.TEXT_PRIMARY};
            }}
        """)
        
        # Créer les onglets
        self.tab_widget.addTab(self._create_identification_tab(), "🔍 Identification")
        self.tab_widget.addTab(self._create_classification_tab(), "🏷️ Classification")
        self.tab_widget.addTab(self._create_technical_tab(), "⚙️ Caractéristiques")
        self.tab_widget.addTab(self._create_owner_tab(), "👤 Propriétaire")
        self.tab_widget.addTab(self._create_guarantees_tab(), "🛡️ Garanties")
        self.tab_widget.addTab(self._create_financial_tab(), "💰 Financier")
        
        card_layout.addWidget(self.tab_widget)
        
        # --- FOOTER ---
        self._setup_footer(card_layout)
        
        main_layout.addWidget(self.card)

    def _setup_header(self, parent_layout):
        """Configure l'en-tête du formulaire"""
        header_widget = QFrame()
        header_widget.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {Colors.PRIMARY}, stop:1 {Colors.PRIMARY_DARK});
                border-top-left-radius: 24px;
                border-top-right-radius: 24px;
            }}
        """)
        header_widget.setFixedHeight(80)
        
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(30, 0, 20, 0)
        
        # Titre avec icône
        mode_text = "MODIFICATION" if self.mode == "edit" else "NOUVEAU"
        title_text = QLabel(f"🚗 FICHE VÉHICULE - {mode_text}")
        title_text.setStyleSheet(f"""
            font-size: 20px;
            font-weight: 800;
            color: {Colors.WHITE};
            font-family: 'Segoe UI', 'Arial';
            letter-spacing: 0.5px;
        """)
        
        # Boutons de contrôle
        btn_style = f"""
            QPushButton {{
                background: rgba(255,255,255,0.2);
                border: none;
                border-radius: 8px;
                color: {Colors.WHITE};
                font-size: 16px;
                padding: 8px 12px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background: rgba(255,255,255,0.3);
            }}
            QPushButton#closeBtn:hover {{
                background: {Colors.DANGER};
            }}
        """
        
        self.btn_minimize = QPushButton("─")
        self.btn_minimize.setFixedSize(32, 32)
        self.btn_minimize.setStyleSheet(btn_style)
        self.btn_minimize.clicked.connect(self.showMinimized)
        
        self.btn_maximize = QPushButton("□")
        self.btn_maximize.setFixedSize(32, 32)
        self.btn_maximize.setStyleSheet(btn_style)
        self.btn_maximize.clicked.connect(self.toggle_maximize)
        
        self.btn_close = QPushButton("✕")
        self.btn_close.setObjectName("closeBtn")
        self.btn_close.setFixedSize(32, 32)
        self.btn_close.setStyleSheet(btn_style)
        self.btn_close.clicked.connect(self.reject)
        
        header_layout.addWidget(title_text)
        header_layout.addStretch()
        header_layout.addWidget(self.btn_minimize)
        header_layout.addWidget(self.btn_maximize)
        header_layout.addWidget(self.btn_close)
        
        parent_layout.addWidget(header_widget)

    def _create_label(self, icon, text):
        """Crée un label avec icône"""
        label = QLabel(f"{icon} {text}")
        label.setStyleSheet(f"""
            font-size: 12px;
            font-weight: 600;
            color: {Colors.TEXT_SECONDARY};
            margin-bottom: 4px;
        """)
        return label

    def _get_field_style(self):
        """Retourne le style unifié pour les champs"""
        return f"""
            QLineEdit, QComboBox, QDateEdit, QTextEdit, QSpinBox, QDoubleSpinBox {{
                border: 2px solid {Colors.BORDER};
                border-radius: 10px;
                padding: 9px 12px;
                background-color: {Colors.WHITE};
                font-size: 13px;
                color: {Colors.TEXT_PRIMARY};
                font-family: {Fonts.FAMILY};
            }}
            QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTextEdit:focus {{
                border-color: {Colors.PRIMARY};
                background-color: {Colors.PRIMARY}10;
            }}
            QLineEdit:disabled, QComboBox:disabled, QDateEdit:disabled {{
                background-color: {Colors.GRAY_100};
                color: {Colors.TEXT_MUTED};
            }}
        """

    def _get_group_style(self):
        """Retourne le style unifié pour les groupes"""
        return f"""
            QGroupBox {{
                font-size: 13px;
                font-weight: bold;
                border: 2px solid {Colors.BORDER};
                border-radius: 14px;
                margin-top: 10px;
                padding-top: 10px;
                background: {Colors.WHITE};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 16px;
                padding: 0 10px 0 10px;
                color: {Colors.TEXT_PRIMARY};
            }}
        """

    def calculate_tva(self):
        """Calcule la TVA (19.25%)"""
        try:
            prime_nette = self.get_float_value(self.prime_nette)
            accessoires = self.get_float_value(self.accessoire)
            asac = self.get_float_value(self.asac)
            
            base_tva = prime_nette + accessoires + asac
            tva = base_tva * 0.1925
            
            self.tva.setText(f"{tva:,.0f}".replace(",", " "))
            return tva
        except Exception as e:
            print(f"Erreur TVA: {e}")
            return 0
    
    def calculate_pttc(self):
        """Calcule le PTTC"""
        try:
            prime_nette = self.get_float_value(self.prime_nette)
            accessoires = self.get_float_value(self.accessoire)
            asac = self.get_float_value(self.asac)
            tva = self.get_float_value(self.tva)
            vignette_text = self.vignette.currentText() if hasattr(self, 'vignette') else "0"
            vignette = float(vignette_text.replace(" ", "")) if vignette_text else 0
            carte_rose = self.get_float_value(self.carte_rose)
            
            pttc = int(prime_nette + accessoires + asac + tva + vignette + carte_rose)


            
            self.pttc.setText(f"{pttc:,.0f}".replace(",", " "))
            return pttc
        except Exception as e:
            print(f"Erreur PTTC: {e}")
            return 0

    def load_tarif_categories_by_code_async(self, code):
        """Charge les catégories associées à un code tarif sélectionné."""
        if not self.selected_cie_id or not self.controller or not code:
            return

        loader = get_global_loader()
        loader.show_loading("Chargement des catégories...")

        def fetch():
            return self.controller.vehicles.get_tarif_categories_by_compagnie_and_code(
                self.selected_cie_id,
                code
            )

        async_query.execute(
            fetch,
            on_finished=self._on_tarif_categories_loaded,
            on_error=self._on_tarif_codes_error
        )

    def get_rc_base_amount(self):
        """
        Récupère le montant de base de la RC (utile pour les garanties dépendantes)
        
        Returns:
            float: Montant de la RC (0 si non calculée)
        """
        try:
            garantie_data = self.result_labels.get("rc")
            if garantie_data:
                montant_brut_label = garantie_data['montant_brut']
                if montant_brut_label and montant_brut_label.isVisible():
                    txt = montant_brut_label.text().replace(" FCFA", "").replace(" ", "").replace(",", ".")
                    return int(txt) if txt else 0.0
            return 0.0
        except (ValueError, AttributeError):
            return 0.0
    
    # ============================================================
    # ONGLET PROPRIÉTAIRE AVEC SCROLLAREA
    # ============================================================
    
    def _create_owner_tab(self):
        """Crée l'onglet des propriétaires avec ScrollArea"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # ScrollArea pour tout le contenu
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                border: none;
                background: transparent;
            }}
            QScrollBar:vertical {{
                border: none;
                background: {Colors.GRAY_100};
                width: 8px;
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical {{
                background: {Colors.GRAY_400};
                border-radius: 4px;
                min-height: 20px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {Colors.PRIMARY};
            }}
        """)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(20)
        content_layout.setContentsMargins(25, 25, 25, 25)
        
        field_style = self._get_field_style()
        group_style = self._get_group_style()
        
        # ====== SOUSCRIPTEUR ======
        group_customer = QGroupBox("👤 Souscripteur *")
        group_customer.setStyleSheet(group_style)
        customer_layout = QVBoxLayout(group_customer)
        customer_layout.setSpacing(12)
        customer_layout.setContentsMargins(20, 20, 20, 20)
        
        # Barre de recherche
        search_layout = QHBoxLayout()
        search_layout.setSpacing(10)
        
        self.search_customer = QLineEdit()
        self.search_customer.setPlaceholderText("🔍 Rechercher un souscripteur (nom, téléphone, code)...")
        self.search_customer.setStyleSheet(field_style)
        self.search_customer.textChanged.connect(self.filter_customers)
        search_layout.addWidget(self.search_customer, 1)
        
        new_customer_btn = QPushButton("➕ Nouveau")
        new_customer_btn.setStyleSheet(f"""
            QPushButton {{
                background: {Colors.SUCCESS};
                color: {Colors.WHITE};
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background: {Colors.SUCCESS}cc;
            }}
        """)
        new_customer_btn.clicked.connect(self._open_new_contact_dialog)
        search_layout.addWidget(new_customer_btn)
        
        customer_layout.addLayout(search_layout)
        
        # Séparateur
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet(f"background: {Colors.BORDER}; margin: 4px 0;")
        customer_layout.addWidget(sep)
        
        # Contenu principal : Liste + Détails
        customer_content = QHBoxLayout()
        customer_content.setSpacing(15)
        
        # Liste
        self.customer_list = QListWidget()
        self.customer_list.setFixedWidth(280)
        self.customer_list.setMinimumHeight(150)
        self.customer_list.setStyleSheet(f"""
            QListWidget {{
                border: 2px solid {Colors.BORDER};
                border-radius: 10px;
                background: {Colors.WHITE};
                outline: none;
                padding: 4px;
            }}
            QListWidget::item {{
                padding: 10px 12px;
                border-radius: 6px;
                margin: 1px;
                font-size: 12px;
            }}
            QListWidget::item:hover {{
                background: {Colors.GRAY_100};
            }}
            QListWidget::item:selected {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {Colors.PRIMARY}, stop:1 {Colors.PRIMARY_DARK});
                color: {Colors.WHITE};
            }}
        """)
        self.customer_list.currentRowChanged.connect(self.display_customer_details)
        customer_content.addWidget(self.customer_list)
        
        # Carte de détails
        self.customer_card = QFrame()
        self.customer_card.setObjectName("CustomerCard")
        self.customer_card.setStyleSheet(f"""
            QFrame#CustomerCard {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {Colors.GRAY_50}, stop:1 {Colors.GRAY_100});
                    border-radius: 12px;
                    border: 2px solid {Colors.BORDER};
                    padding: 16px;
                }}
        """)
        customer_card_layout = QHBoxLayout(self.customer_card)
        customer_card_layout.setSpacing(15)
        
        # Avatar
        avatar_container = QFrame()
        avatar_container.setFixedSize(70, 70)
        avatar_container.setStyleSheet(f"""
            QFrame {{
                background: {Colors.PRIMARY};
                border-radius: 35px;
                border: 3px solid {Colors.WHITE};
            }}
        """)
        avatar_layout = QVBoxLayout(avatar_container)
        avatar_layout.setAlignment(Qt.AlignCenter)
        avatar_layout.setContentsMargins(0, 0, 0, 0)
        
        self.customer_photo = QLabel("👤")
        self.customer_photo.setStyleSheet(f"""
            font-size: 28px;
            color: {Colors.WHITE};
            background: transparent;
        """)
        self.customer_photo.setAlignment(Qt.AlignCenter)
        avatar_layout.addWidget(self.customer_photo)
        customer_card_layout.addWidget(avatar_container)
        
        # Informations
        info_widget = QWidget()
        info_layout = QVBoxLayout(info_widget)
        info_layout.setSpacing(6)
        info_layout.setContentsMargins(0, 0, 0, 0)
        
        self.lbl_customer_name = QLabel("Aucun souscripteur sélectionné")
        self.lbl_customer_name.setStyleSheet(f"""
            font-size: 15px;
            font-weight: 700;
            color: {Colors.TEXT_PRIMARY};
        """)
        
        self.lbl_customer_info = QLabel("Sélectionnez un souscripteur dans la liste")
        self.lbl_customer_info.setStyleSheet(f"""
            font-size: 12px;
            color: {Colors.TEXT_MUTED};
            line-height: 1.6;
        """)
        self.lbl_customer_info.setWordWrap(True)
        
        info_layout.addWidget(self.lbl_customer_name)
        info_layout.addWidget(self.lbl_customer_info)
        info_layout.addStretch()
        
        customer_card_layout.addWidget(info_widget, 1)
        customer_content.addWidget(self.customer_card, 1)
        
        customer_layout.addLayout(customer_content)
        content_layout.addWidget(group_customer)
        
        # ====== CHAUFFEUR (avec liste et recherche) ======
        group_driver = QGroupBox("🚗 Chauffeur")
        group_driver.setStyleSheet(group_style)
        driver_layout = QVBoxLayout(group_driver)
        driver_layout.setSpacing(12)
        driver_layout.setContentsMargins(20, 20, 20, 20)
        
        # ✅ Barre de recherche pour chauffeurs
        search_driver_layout = QHBoxLayout()
        search_driver_layout.setSpacing(10)
        
        self.search_driver = QLineEdit()
        self.search_driver.setPlaceholderText("🔍 Rechercher un chauffeur (nom, permis)...")
        self.search_driver.setStyleSheet(field_style)
        self.search_driver.textChanged.connect(self.filter_drivers)
        search_driver_layout.addWidget(self.search_driver, 1)
        
        new_driver_btn = QPushButton("➕ Nouveau")
        new_driver_btn.setStyleSheet(f"""
            QPushButton {{
                background: {Colors.SUCCESS};
                color: {Colors.WHITE};
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background: {Colors.SUCCESS}cc;
            }}
        """)
        new_driver_btn.clicked.connect(self._open_new_driver_dialog)
        search_driver_layout.addWidget(new_driver_btn)
        
        driver_layout.addLayout(search_driver_layout)
        
        # Séparateur
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.HLine)
        sep2.setStyleSheet(f"background: {Colors.BORDER}; margin: 4px 0;")
        driver_layout.addWidget(sep2)
        
        # Contenu principal : Liste + Détails du chauffeur
        driver_content = QHBoxLayout()
        driver_content.setSpacing(15)
        
        # ✅ Liste des chauffeurs
        self.driver_list = QListWidget()
        self.driver_list.setFixedWidth(280)
        self.driver_list.setMinimumHeight(150)
        self.driver_list.setStyleSheet(self.customer_list.styleSheet())
        self.driver_list.currentRowChanged.connect(self.display_driver_details)
        driver_content.addWidget(self.driver_list)
        
        # Carte de détails du chauffeur
        self.driver_card = QFrame()
        self.driver_card.setObjectName("DriverCard")
        self.driver_card.setStyleSheet(f"""
            QFrame#DriverCard {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {Colors.GRAY_50}, stop:1 {Colors.GRAY_100});
                border-radius: 12px;
                border: 2px solid {Colors.BORDER};
                padding: 16px;
            }}
        """)
        driver_card_layout = QHBoxLayout(self.driver_card)
        driver_card_layout.setSpacing(15)
        
        # Avatar du chauffeur
        avatar_container2 = QFrame()
        avatar_container2.setFixedSize(70, 70)
        avatar_container2.setStyleSheet(f"""
            QFrame {{
                background: {Colors.WARNING};
                border-radius: 35px;
                border: 3px solid {Colors.WHITE};
            }}
        """)
        avatar_layout2 = QVBoxLayout(avatar_container2)
        avatar_layout2.setAlignment(Qt.AlignCenter)
        avatar_layout2.setContentsMargins(0, 0, 0, 0)
        
        self.driver_photo = QLabel("🚗")
        self.driver_photo.setStyleSheet(f"""
            font-size: 28px;
            color: {Colors.WHITE};
            background: transparent;
        """)
        self.driver_photo.setAlignment(Qt.AlignCenter)
        avatar_layout2.addWidget(self.driver_photo)
        driver_card_layout.addWidget(avatar_container2)
        
        # Informations du chauffeur
        info_widget2 = QWidget()
        info_layout2 = QVBoxLayout(info_widget2)
        info_layout2.setSpacing(6)
        info_layout2.setContentsMargins(0, 0, 0, 0)
        
        self.lbl_driver_name = QLabel("Aucun chauffeur sélectionné")
        self.lbl_driver_name.setStyleSheet(f"""
            font-size: 15px;
            font-weight: 700;
            color: {Colors.TEXT_PRIMARY};
        """)
        
        self.lbl_driver_info = QLabel("Sélectionnez un chauffeur dans la liste ou créez-en un")
        self.lbl_driver_info.setStyleSheet(f"""
            font-size: 12px;
            color: {Colors.TEXT_MUTED};
            line-height: 1.6;
        """)
        self.lbl_driver_info.setWordWrap(True)
        
        info_layout2.addWidget(self.lbl_driver_name)
        info_layout2.addWidget(self.lbl_driver_info)
        info_layout2.addStretch()
        
        driver_card_layout.addWidget(info_widget2, 1)
        driver_content.addWidget(self.driver_card, 1)
        
        driver_layout.addLayout(driver_content)
        content_layout.addWidget(group_driver)
        # ====== COMPAGNIE ======
        group_company = QGroupBox("🏢 Compagnie d'assurance *")
        group_company.setStyleSheet(group_style)
        company_layout = QVBoxLayout(group_company)
        company_layout.setSpacing(12)
        company_layout.setContentsMargins(20, 20, 20, 20)
        
        # Barre de recherche avec bouton
        search_layout3 = QHBoxLayout()
        search_layout3.setSpacing(10)
        
        self.search_company = QLineEdit()
        self.search_company.setPlaceholderText("🔍 Rechercher une compagnie...")
        self.search_company.setStyleSheet(field_style)
        self.search_company.textChanged.connect(self.filter_companies)
        search_layout3.addWidget(self.search_company, 1)
        
        new_company_btn = QPushButton("➕ Nouveau")
        new_company_btn.setStyleSheet(f"""
            QPushButton {{
                background: {Colors.INFO};
                color: {Colors.WHITE};
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background: {Colors.INFO}cc;
            }}
        """)
        new_company_btn.clicked.connect(self._open_new_company_dialog)
        search_layout3.addWidget(new_company_btn)
        
        company_layout.addLayout(search_layout3)
        
        sep3 = QFrame()
        sep3.setFrameShape(QFrame.HLine)
        sep3.setStyleSheet(f"background: {Colors.BORDER}; margin: 4px 0;")
        company_layout.addWidget(sep3)
        
        # Contenu principal
        company_content = QHBoxLayout()
        company_content.setSpacing(15)
        
        self.company_list = QListWidget()
        self.company_list.setFixedWidth(280)
        self.company_list.setMinimumHeight(120)
        self.company_list.setStyleSheet(self.customer_list.styleSheet())
        self.company_list.currentRowChanged.connect(self.display_company_details)
        company_content.addWidget(self.company_list)
        
        self.company_card = QFrame()
        self.company_card.setObjectName("CompanyCard")
        self.company_card.setStyleSheet(f"""
            QFrame#CompanyCard {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {Colors.GRAY_50}, stop:1 {Colors.GRAY_100});
                    border-radius: 12px;
                    border: 2px solid {Colors.BORDER};
                    padding: 16px;
                }}
        """)
        company_card_layout = QHBoxLayout(self.company_card)
        company_card_layout.setSpacing(15)
        
        avatar_container3 = QFrame()
        avatar_container3.setFixedSize(70, 70)
        avatar_container3.setStyleSheet(f"""
            QFrame {{
                background: {Colors.INFO};
                border-radius: 35px;
                border: 3px solid {Colors.WHITE};
            }}
        """)
        avatar_layout3 = QVBoxLayout(avatar_container3)
        avatar_layout3.setAlignment(Qt.AlignCenter)
        avatar_layout3.setContentsMargins(0, 0, 0, 0)
        
        self.company_photo = QLabel("🏢")
        self.company_photo.setStyleSheet(f"""
            font-size: 28px;
            color: {Colors.WHITE};
            background: transparent;
        """)
        self.company_photo.setAlignment(Qt.AlignCenter)
        avatar_layout3.addWidget(self.company_photo)
        company_card_layout.addWidget(avatar_container3)
        
        info_widget3 = QWidget()
        info_layout3 = QVBoxLayout(info_widget3)
        info_layout3.setSpacing(6)
        info_layout3.setContentsMargins(0, 0, 0, 0)
        
        self.lbl_company_name = QLabel("Aucune compagnie sélectionnée")
        self.lbl_company_name.setStyleSheet(f"""
            font-size: 15px;
            font-weight: 700;
            color: {Colors.TEXT_PRIMARY};
        """)
        
        self.lbl_company_info = QLabel("Sélectionnez une compagnie dans la liste")
        self.lbl_company_info.setStyleSheet(f"""
            font-size: 12px;
            color: {Colors.TEXT_MUTED};
            line-height: 1.6;
        """)
        self.lbl_company_info.setWordWrap(True)
        
        info_layout3.addWidget(self.lbl_company_name)
        info_layout3.addWidget(self.lbl_company_info)
        info_layout3.addStretch()
        
        company_card_layout.addWidget(info_widget3, 1)
        company_content.addWidget(self.company_card, 1)
        
        company_layout.addLayout(company_content)
        content_layout.addWidget(group_company)
        
        content_layout.addStretch()
        
        # Assigner le contenu à la ScrollArea
        scroll.setWidget(content_widget)
        layout.addWidget(scroll)
        
        return tab

    # ============================================================
    # MÉTHODES DE FILTRAGE ET AFFICHAGE
    # ============================================================

    def _open_new_contact_dialog(self):
        """Ouvre le dialogue de création d'un nouveau contact"""
        try:
            from addons.Automobiles.views.contacts_view import ContactDialog
            
            dialog = ContactDialog(self.controller, current_user=self.current_user)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                if hasattr(self, 'search_customer'):
                    self.filter_customers(self.search_customer.text())
                if hasattr(self, 'search_insured'):
                    self.filter_insured(self.search_insured.text())
                QMessageBox.information(self, "Succès", "Contact créé avec succès")
        except ImportError:
            QMessageBox.information(self, "Nouveau contact", 
                "Veuillez créer le contact depuis l'onglet 'Clients'")
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Erreur lors de la création: {str(e)}")

    def _open_new_company_dialog(self):
        """Ouvre le dialogue de création d'une nouvelle compagnie"""
        try:
            from addons.Automobiles.views.compagnies_view import CompanyDialog
            
            dialog = CompanyDialog(self.controller, current_user=self.current_user)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                if hasattr(self, 'search_company'):
                    self.filter_companies(self.search_company.text())
                QMessageBox.information(self, "Succès", "Compagnie créée avec succès")
        except ImportError:
            QMessageBox.information(self, "Nouvelle compagnie",
                "Veuillez créer la compagnie depuis l'onglet 'Compagnies'")
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Erreur lors de la création: {str(e)}")

    def filter_customers(self, text):
        """Filtre les souscripteurs selon la recherche"""
        self.customer_list.clear()
        if len(text) < 2:
            item = QListWidgetItem("🔍 Saisissez au moins 2 caractères")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.customer_list.addItem(item)
            return
        
        try:
            contacts = self.controller.contacts.search_contacts(text)
            if not contacts:
                item = QListWidgetItem("Aucun souscripteur trouvé")
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                self.customer_list.addItem(item)
                return
            
            for contact in contacts:
                display = f"{contact.nom} {contact.prenom or ''} - {contact.telephone or ''}"
                item = QListWidgetItem(display)
                item.setData(Qt.UserRole, contact)
                self.customer_list.addItem(item)
        except Exception as e:
            print(f"Erreur filtrage souscripteurs: {e}")
            item = QListWidgetItem(f"Erreur: {str(e)}")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.customer_list.addItem(item)

    def filter_insured(self, text):
        """Filtre les assurés selon la recherche"""
        self.driver_list.clear()
        if len(text) < 2:
            item = QListWidgetItem("🔍 Saisissez au moins 2 caractères")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.driver_list.addItem(item)
            return
        
        try:
            drivers = self.controller.contacts.search_drivers(text)
            if not drivers:
                item = QListWidgetItem("Aucun chauffeur trouvé")
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                self.driver_list.addItem(item)
                return
            
            for contact in drivers:
                display = f"{contact.nom} {contact.prenom or ''} - {contact.telephone or ''}"
                item = QListWidgetItem(display)
                item.setData(Qt.UserRole, contact)
                self.driver_list.addItem(item)
        except Exception as e:
            print(f"Erreur filtrage chauffeur: {e}")
            item = QListWidgetItem(f"Erreur: {str(e)}")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.driver_list.addItem(item)

    def filter_companies(self, text):
        """Filtre les compagnies selon la recherche"""
        self.company_list.clear()
        if len(text) < 2:
            item = QListWidgetItem("🔍 Saisissez au moins 2 caractères")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.company_list.addItem(item)
            return
        
        try:
            if hasattr(self.controller, 'compagnies'):
                companies = self.controller.compagnies.search_companies(text)
            else:
                from core.database import SessionLocal
                
                session = SessionLocal()
                controller = CompagnieController(session)
                companies = controller.search_companies(text)
                session.close()
            
            if not companies:
                item = QListWidgetItem("Aucune compagnie trouvée")
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                self.company_list.addItem(item)
                return
            
            for company in companies:
                display = f"{company.nom} - {company.code or ''}"
                item = QListWidgetItem(display)
                item.setData(Qt.UserRole, company)
                self.company_list.addItem(item)
                
        except Exception as e:
            print(f"Erreur filtrage compagnies: {e}")
            item = QListWidgetItem(f"Erreur: {str(e)}")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.company_list.addItem(item)

    def filter_drivers(self, text):
        """Filtre les chauffeurs selon la recherche"""
        self.driver_list.clear()
        if len(text) < 2:
            item = QListWidgetItem("🔍 Saisissez au moins 2 caractères")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.driver_list.addItem(item)
            return
        
        try:
            from addons.Automobiles.models.driver_models import Driver
            
            # ✅ Recherche directe dans la table drivers
            pattern = f"%{text}%"
            drivers = self.controller.session.query(Driver).filter(
                Driver.nom.ilike(pattern) |
                Driver.num_permis.ilike(pattern) |
                Driver.cat_permis.ilike(pattern)
                # ✅ Ne pas chercher sur driver.id (entier)
            ).limit(10).all()
            
            if not drivers:
                item = QListWidgetItem("Aucun chauffeur trouvé")
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                self.driver_list.addItem(item)
                return
            
            for driver in drivers:
                display = f"{driver.nom} - {driver.num_permis or ''}"
                item = QListWidgetItem(display)
                item.setData(Qt.UserRole, driver)
                self.driver_list.addItem(item)
                
        except Exception as e:
            print(f"❌ Erreur filtrage chauffeurs: {e}")
            item = QListWidgetItem(f"Erreur: {str(e)}")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.driver_list.addItem(item)

    def display_driver_details(self, row):
        """Affiche les détails du chauffeur sélectionné"""
        if row < 0:
            return
        
        item = self.driver_list.currentItem()
        if not item or not item.data(Qt.UserRole):
            return
        
        driver = item.data(Qt.UserRole)  # ✅ Maintenant un vrai objet Driver
        self.selected_driver_id = driver.id
        
        # ✅ Utiliser les attributs du modèle Driver
        name = getattr(driver, 'nom', 'Chauffeur')
        self.lbl_driver_name.setText(name)
        
        info = f"""🪪 Permis: {getattr(driver, 'num_permis', 'N/A')}
    📋 Catégorie: {getattr(driver, 'driver_licence_category', 'N/A')}
    📅 Date d'obtention: {getattr(driver, 'driver_licence_issued_at', None).strftime('%d/%m/%Y') if getattr(driver, 'driver_licence_issued_at', None) else 'N/A'}
    🏷️ Spécialité: {getattr(driver, 'specialite', 'N/A')}
    ⭐ Expérience: {getattr(driver, 'annees_experience', 0)} ans"""
        self.lbl_driver_info.setText(info)
        
        # Avatar
        initials = ''.join([part[0].upper() for part in name.split()[:2]])
        self.driver_photo.setText(initials or "🚗")

    def _open_new_driver_dialog(self):
        """Ouvre le dialogue de création d'un nouveau chauffeur"""
        try:
            from addons.Automobiles.views.contact_form_view import ContactForm
            
            # Créer un contact de type chauffeur
            dialog = ContactForm(self.controller, parent=self)
            # Forcer le type à chauffeur
            dialog.type_client.setCurrentIndex(1)  # Chauffeur
            if dialog.exec() == QDialog.DialogCode.Accepted:
                # Rafraîchir la liste des chauffeurs
                if hasattr(self, 'search_driver'):
                    self.filter_drivers(self.search_driver.text())
                QMessageBox.information(self, "Succès", "Chauffeur créé avec succès")
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Erreur lors de la création: {str(e)}")

    def display_customer_details(self, row):
        """Affiche les détails du souscripteur sélectionné"""
        if row < 0:
            return
        
        item = self.customer_list.currentItem()
        if not item or not item.data(Qt.UserRole):
            return
        
        contact = item.data(Qt.UserRole)
        self.selected_customer_id = contact.id
        
        name = f"{contact.nom} {contact.prenom or ''}".upper()
        self.lbl_customer_name.setText(name)
        
        info = f"""📌 Type: {contact.nature or 'Particulier'}
        📞 Tél: {contact.telephone or 'N/A'}
        📧 Email: {contact.email or 'N/A'}
        🆔 code: {contact.code_client or 'N/A'}
        📍 adresse: {contact.adresse or 'N/A'}"""
        self.lbl_customer_info.setText(info)
        
        initials = f"{contact.nom[0]}{contact.prenom[0] if contact.prenom else ''}".upper()
        self.customer_photo.setText(initials)
        self.customer_photo.setStyleSheet(f"""
            font-size: 24px;
            color: {Colors.WHITE};
            background: transparent;
        """)

    def display_insured_details(self, row):
        """Affiche les détails de l'assuré sélectionné"""
        if row < 0:
            return
        
        item = self.driver_list.currentItem()
        if not item or not item.data(Qt.UserRole):
            return
        
        contact = item.data(Qt.UserRole)
        self.selected_insured_id = contact.id
        
        name = f"{contact.nom} {contact.prenom or ''}".upper()
        self.lbl_insured_name.setText(name)
        
        info = f"""📌 Type: {contact.nature or 'Particulier'}
📞 Tél: {contact.telephone or 'N/A'}
📧 Email: {contact.email or 'N/A'}
🆔 Code: {contact.code_client or 'N/A'}
📍 Adresse: {contact.adresse or 'N/A'}"""
        self.lbl_insured_info.setText(info)
        
        initials = f"{contact.nom[0]}{contact.prenom[0] if contact.prenom else ''}".upper()
        self.insured_photo.setText(initials)
        self.insured_photo.setStyleSheet(f"""
            font-size: 24px;
            color: {Colors.WHITE};
            background: transparent;
        """)

    def display_company_details(self, row):
        """Affiche les détails de la compagnie sélectionnée"""
        if row < 0:
            return
        
        item = self.company_list.currentItem()
        if not item or not item.data(Qt.UserRole):
            return
        
        company = item.data(Qt.UserRole)
        self.selected_cie_id = company.id
        
        self.lbl_company_name.setText(company.nom.upper())
        
        info = f"""📌 Code: {company.code or 'N/A'}
📞 Tél: {company.telephone or 'N/A'}
📧 Email: {company.email or 'N/A'}
📍 Adresse: {company.adresse or 'N/A'}"""
        self.lbl_company_info.setText(info)
        
        if hasattr(company, 'logo') and company.logo:
            pixmap = QPixmap()
            pixmap.loadFromData(company.logo)
            self.company_photo.setPixmap(pixmap.scaled(60, 60, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.company_photo.setText("🏢")
            self.company_photo.setStyleSheet(f"""
                font-size: 28px;
                color: {Colors.WHITE};
                background: transparent;
            """)

        self._load_compagnie_reductions(company)
        
        self.load_tarif_codes_async()

    def _add_contact_to_list(self, contact, list_widget):
        """Ajoute un contact à une liste"""
        for i in range(list_widget.count()):
            item = list_widget.item(i)
            if item and item.data(Qt.UserRole) and hasattr(item.data(Qt.UserRole), 'id'):
                if item.data(Qt.UserRole).id == contact.id:
                    list_widget.setCurrentItem(item)
                    return
        
        display = f"{contact.nom} {contact.prenom or ''} - {contact.telephone or ''}"
        item = QListWidgetItem(display)
        item.setData(Qt.UserRole, contact)
        list_widget.addItem(item)
        list_widget.setCurrentItem(item)

    def load_owner_details_by_id(self, owner_id):
        """Charge les détails du propriétaire par son ID (souscripteur ET assuré)."""
        if not owner_id:
            return
        self._load_contact_for_list(owner_id, self.customer_list)
        self._load_insured_for_list(owner_id, self.driver_list)

    def load_tarif_codes_async(self):
        """Charge les codes tarif de manière asynchrone"""
        if not self.selected_cie_id or not self.controller:
            return
        
        loader = get_global_loader()
        loader.show_loading("Chargement des tarifs...")
        
        def fetch():
            return self.controller.vehicles.get_tarif_codes_by_compagnie(self.selected_cie_id)
        
        async_query.execute(
            fetch,
            on_finished=self._on_tarif_codes_loaded,
            on_error=self._on_tarif_codes_error
        )

    def _on_tarif_codes_loaded(self, codes):
        get_global_loader().hide_loading()

        if hasattr(self, 'code_tarif'):
            self.code_tarif.clear()
            self.code_tarif.addItem("", "")

        if hasattr(self, 'combo_fleet'):
            self.combo_fleet.clear()
            self.combo_fleet.addItem("", "")

        for code, libelle in codes:
            if hasattr(self, 'code_tarif'):
                self.code_tarif.addItem(code, {"code": code, "libelle": libelle})
            if hasattr(self, 'combo_fleet'):
                self.combo_fleet.addItem(libelle, {"code": code, "libelle": libelle})

        # ✅ Restaurer les valeurs mémorisées (mode édition)
        if self._pending_tarif_data:
            self._apply_pending_tarif_selection()
            self._pending_tarif_data = None

    def _apply_pending_tarif_selection(self):
        """Applique les code_tarif et libele_tarif mémorisés après chargement."""
        if not self._pending_tarif_data:
            return

        data = self._pending_tarif_data
        code_tarif = data.get("code_tarif")
        libele_tarif = data.get("libele_tarif")

        # Code tarif
        if hasattr(self, 'code_tarif') and code_tarif:
            idx = self.code_tarif.findText(str(code_tarif))
            if idx >= 0:
                self.code_tarif.setCurrentIndex(idx)
            else:
                # Ajouter l'entrée si elle n'existe pas dans la liste
                self.code_tarif.addItem(str(code_tarif), {"code": code_tarif, "libelle": libele_tarif})
                self.code_tarif.setCurrentIndex(self.code_tarif.count() - 1)

        # Libellé tarif
        if hasattr(self, 'combo_fleet') and libele_tarif:
            idx = self.combo_fleet.findText(str(libele_tarif))
            if idx >= 0:
                self.combo_fleet.setCurrentIndex(idx)
            else:
                self.combo_fleet.addItem(str(libele_tarif), {"code": code_tarif, "libelle": libele_tarif})
                self.combo_fleet.setCurrentIndex(self.combo_fleet.count() - 1)

    def on_code_tarif_changed(self, *args):
        """Recharge les montants de sinistres quand le code tarif change."""
        code = self.code_tarif.currentText().strip() if hasattr(self, 'code_tarif') else ""
        if not code or not self.selected_cie_id or not self.controller:
            self._tarif_montants = {}
            return

        try:
            tarif = self.controller.tarifs.get_tarif_by_compagnie_and_code(
                self.selected_cie_id, code
            )
            if tarif:
                self._tarif_montants = {
                    k: float(getattr(tarif, f"mt_{k}", 0) or 0)
                    for k in ['rc', 'dr', 'vol', 'vb', 'in', 'bris', 'ar', 'dta', 'ipt']
                }
            else:
                self._tarif_montants = {}
        except Exception as e:
            print(f"⚠️ Erreur chargement montants tarif: {e}")
            self._tarif_montants = {}

        # Rafraîchir les garanties déjà cochées
        self.refresh_all_garanties()

    def _on_tarif_codes_error(self, error):
        get_global_loader().hide_loading()
        print(f"Erreur chargement tarifs: {error}")

    def _on_immat_change(self, text):
        """Formate l'immatriculation en majuscules"""
        self.immat_input.setText(text.upper())

    def _on_tarif_codes_error(self, error):
        get_global_loader().hide_loading()
        print(f"Erreur chargement tarifs: {error}")

        # ✅ Restaurer quand même ce qu'on avait en mémoire
        if self._pending_tarif_data:
            self._apply_pending_tarif_selection()
            self._pending_tarif_data = None

    # ============================================================
    # MÉTHODES DE GESTION DES GARANTIES (simplifiées)
    # ============================================================

    def refresh_all_garanties(self):
        """Rafraîchit toutes les garanties"""
        for key in self.garanties_widgets:
            checkbox = self.garanties_widgets[key].get('checkbox')
            if checkbox and checkbox.isChecked():
                self.update_garantie_price(key, 2)

    # def update_garantie_price(self, key, state):
    #     if not state:
    #         return
    #     garantie = self.garanties_widgets.get(key)
    #     if not garantie:
    #         return

    #     try:
    #         prorata = self.calculate_prorata()

    #         if key == 'ipt':
    #             current = garantie['montant_brut_input'].text().strip()
    #             current = current.replace(" ", "").replace(",", ".")
    #             try:
    #                 current_val = float(current) if current else 0.0
    #             except ValueError:
    #                 current_val = 0.0

    #             if current_val <= 0:
    #                 default_brut = self.calculate_garantie_amount(key, prorata)
    #                 garantie['montant_brut_input'].setText(
    #                     f"{default_brut:,.0f}".replace(",", " ")
    #                 )
    #         else:
    #             montant_brut = self.calculate_garantie_amount(key, prorata)
    #             garantie['montant_brut_label'].setText(
    #                 f"{montant_brut:,.0f} FCFA".replace(",", " ")
    #             )

    #         garantie['montant_brut_container'].setVisible(True)
    #         garantie['taux'].setVisible(True)
    #         garantie['montant_taux'].setVisible(True)
    #         garantie['montant_net'].setVisible(True)

    #         self.update_net_amount(key)
    #         self.calculate_total_premium()
    #     except Exception as e:
    #         print(f"Erreur update_garantie_price({key}): {e}")

    # def update_garantie_price(self, key, state):
    #     if not state:
    #         return
    #     garantie = self.garanties_widgets.get(key)
    #     if not garantie:
    #         return

    #     try:
    #         prorata = self.calculate_prorata()

    #         if key == 'ipt':
    #             current = garantie['montant_brut_input'].text().strip()
    #             current = current.replace(" ", "").replace(",", ".")
    #             try:
    #                 current_val = float(current) if current else 0.0
    #             except ValueError:
    #                 current_val = 0.0

    #             if current_val <= 0:
    #                 default_brut = self.calculate_garantie_amount(key, prorata)
    #                 garantie['montant_brut_input'].setText(
    #                     f"{default_brut:,.0f}".replace(",", " ")
    #                 )
    #         else:
    #             montant_brut = self.calculate_garantie_amount(key, prorata)
    #             garantie['montant_brut_label'].setText(
    #                 f"{montant_brut:,.0f} FCFA".replace(",", " ")
    #             )

    #         # ✅ CORRECTION ICI : on ne gère plus 'montant_brut_container'
    #         garantie['taux'].setVisible(True)
    #         garantie['montant_taux'].setVisible(True)
    #         garantie['montant_net'].setVisible(True)

    #         self.update_net_amount(key)
    #         self.calculate_total_premium()
    #     except Exception as e:
    #         print(f"Erreur update_garantie_price({key}): {e}")

    def update_garantie_price(self, key, state):
        garantie = self.garanties_widgets.get(key)
        if not garantie:
            return

        try:
            if not state:
                # ✅ Si décoché, on remet les valeurs par défaut (tirets) et on cache les champs
                if key == 'ipt':
                    garantie['montant_brut_input'].setText("")
                else:
                    garantie['montant_brut_label'].setText("-")
                
                garantie['taux'].setText("0")
                garantie['montant_taux'].setText("-")
                garantie['montant_net'].setText("-")
                
                # On cache l'input du taux
                garantie['taux'].setVisible(False)
                
                # On met à jour le total des primes
                self.calculate_total_premium()
                return

            # Si coché, on affiche et on calcule
            prorata = self.calculate_prorata()
            garantie['taux'].setVisible(True)
            garantie['montant_taux'].setVisible(True)
            garantie['montant_net'].setVisible(True)

            if key == 'ipt':
                current = garantie['montant_brut_input'].text().strip()
                current = current.replace(" ", "").replace(",", ".")
                try:
                    current_val = float(current) if current else 0.0
                except ValueError:
                    current_val = 0.0

                if current_val <= 0:
                    default_brut = self.calculate_garantie_amount(key, prorata)
                    garantie['montant_brut_input'].setText(
                        f"{default_brut:,.0f}".replace(",", " ")
                    )
            else:
                montant_brut = self.calculate_garantie_amount(key, prorata)
                garantie['montant_brut_label'].setText(
                    f"{montant_brut:,.0f} FCFA".replace(",", " ")
                )

            self.update_net_amount(key)
            self.calculate_total_premium()
            
        except Exception as e:
            print(f"Erreur update_garantie_price({key}): {e}")

    def update_rc_calculation_async(self):
        """Met à jour le calcul de la RC en tâche de fond"""
        pass

    def _load_compagnie_reductions(self, company):
        """
        Charge les 9 taux de réduction depuis l'objet Compagnie.
        Si un taux est absent ou 0, on le laisse à 0 (le défaut codé en dur
        dans calculate_garantie_amount prendra le relais).
        """
        try:
            self._compagnie_reductions = {
                k: float(getattr(company, f"red_{k}", 0) or 0)
                for k in ['rc', 'dr', 'vol', 'vb', 'in', 'bris', 'ar', 'dta', 'ipt']
            }
            print(f"✅ Réductions compagnie {company.nom}: {self._compagnie_reductions}")
        except Exception as e:
            print(f"⚠️ Erreur chargement réductions: {e}")
            self._compagnie_reductions = {}

        # Rafraîchir les garanties déjà cochées (pour appliquer les nouveaux taux)
        self.refresh_all_garanties()

    # ============================================================
    # AUTRES MÉTHODES UTILITAIRES
    # ============================================================

    def toggle_maximize(self):
        """Bascule entre mode normal et plein écran"""
        if self.is_maximized:
            if self.normal_geometry:
                self.setGeometry(self.normal_geometry)
            self.btn_maximize.setText("□")
        else:
            self.normal_geometry = self.geometry()
            screen_geometry = self.screen().availableGeometry()
            self.setGeometry(screen_geometry)
            self.btn_maximize.setText("❐")
        self.is_maximized = not self.is_maximized

    def mousePressEvent(self, event):
        """Gère le déplacement de la fenêtre"""
        if event.button() == Qt.LeftButton and not self.is_maximized:
            child = self.childAt(event.pos())
            if not isinstance(child, (QPushButton, QLineEdit, QComboBox, QTextEdit, QListWidget, QCheckBox, QTabWidget)):
                self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                event.accept()

    def mouseMoveEvent(self, event):
        """Déplace la fenêtre"""
        if event.buttons() == Qt.LeftButton and hasattr(self, 'drag_position') and not self.is_maximized:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        """Libère le déplacement"""
        if hasattr(self, 'drag_position'):
            delattr(self, 'drag_position')

    def fill_form(self, data):
        """Pré-remplit le formulaire"""
        if not data:
            return
        
        owner_id = data.get('owner_id')
        if owner_id:
            self.preselected_owner_id = owner_id
            self.load_owner_details_by_id(owner_id)

    def _to_qdate(self, dt):
        """
        Convertit un datetime ou date en QDate.
        
        Args:
            dt: datetime, date ou None
        
        Returns:
            QDate: Date convertie ou date courante
        """
        if dt is None:
            return QDate.currentDate()
        if isinstance(dt, datetime):
            return QDate(dt.year, dt.month, dt.day)
        if isinstance(dt, date):
            return QDate(dt.year, dt.month, dt.day)
        return QDate.currentDate()

    def load_existing_data(self, vehicle):
        """
        Charge les données d'un véhicule existant dans le formulaire.
        Cette méthode est appelée lors de l'édition d'un véhicule.
        
        Args:
            vehicle: Objet Vehicle chargé depuis la base de données
        """
        try:
            # ============================================================
            # 1. IDENTIFICATION
            # ============================================================
            if hasattr(self, 'immat_input') and vehicle.immatriculation:
                self.immat_input.setText(vehicle.immatriculation)
            
            if hasattr(self, 'chassis_input') and vehicle.chassis:
                self.chassis_input.setText(vehicle.chassis)
            
            # ✅ Marque (QComboBox)
            if hasattr(self, 'marque_input') and vehicle.marque:
                # Chercher la marque dans la liste
                index = self.marque_input.findText(vehicle.marque.upper())
                if index >= 0:
                    self.marque_input.setCurrentIndex(index)
                else:
                    # Si la marque n'est pas dans la liste, l'ajouter
                    self.marque_input.addItem(vehicle.marque.upper(), vehicle.marque.upper())
                    self.marque_input.setCurrentText(vehicle.marque.upper())
            
            if hasattr(self, 'modele_input') and vehicle.modele:
                self.modele_input.setText(vehicle.modele)
            
            if hasattr(self, 'annee_input') and vehicle.annee:
                self.annee_input.setText(str(vehicle.annee))
            
            if hasattr(self, 'date_mise_circulation') and vehicle.date_mise_circulation:
                self.date_mise_circulation.setDate(self._to_qdate(vehicle.date_mise_circulation))
            
            # ============================================================
            # 2. CLASSIFICATION ASAC
            # ============================================================
            # Catégorie
            if hasattr(self, 'asac_combo_cat') and vehicle.categorie:
                # Chercher l'item correspondant
                for i in range(self.asac_combo_cat.count()):
                    item_text = self.asac_combo_cat.itemText(i)
                    if vehicle.categorie in item_text:
                        self.asac_combo_cat.setCurrentIndex(i)
                        break
            
            # Genre
            if hasattr(self, 'combo_genre') and vehicle.genre:
                for i in range(self.combo_genre.count()):
                    item_text = self.combo_genre.itemText(i)
                    if vehicle.genre in item_text:
                        self.combo_genre.setCurrentIndex(i)
                        break
            
            # Type
            if hasattr(self, 'combo_type') and vehicle.type_vehicule:
                for i in range(self.combo_type.count()):
                    item_text = self.combo_type.itemText(i)
                    if vehicle.type_vehicule in item_text:
                        self.combo_type.setCurrentIndex(i)
                        break
            
            # Usage
            if hasattr(self, 'combo_usage') and vehicle.usage:
                for i in range(self.combo_usage.count()):
                    item_text = self.combo_usage.itemText(i)
                    if vehicle.usage in item_text:
                        self.combo_usage.setCurrentIndex(i)
                        break
            
            # Énergie
            if hasattr(self, 'combo_energie') and vehicle.energie:
                for i in range(self.combo_energie.count()):
                    item_text = self.combo_energie.itemText(i)
                    if vehicle.energie in item_text:
                        self.combo_energie.setCurrentIndex(i)
                        break
            
            # Zone
            if hasattr(self, 'combo_zone') and vehicle.zone:
                for i in range(self.combo_zone.count()):
                    item_text = self.combo_zone.itemText(i)
                    if not item_text:  # Ignorer les items vides
                        continue
                    # Vérifier si la zone est dans le texte ou si c'est la dernière lettre
                    if vehicle.zone in item_text or vehicle.zone == item_text[-1]:
                        self.combo_zone.setCurrentIndex(i)
                        break
            
            # ============================================================
            # 3. CARACTÉRISTIQUES TECHNIQUES
            # ============================================================
            if hasattr(self, 'usage_input') and vehicle.puissance_fiscale:
                self.usage_input.setText(str(vehicle.puissance_fiscale))
            
            if hasattr(self, 'places_input') and vehicle.places:
                self.places_input.setText(str(vehicle.places))
            
            if hasattr(self, 'cylindree_input') and vehicle.cylindree:
                self.cylindree_input.setText(str(vehicle.cylindree))
            
            if hasattr(self, 'ptac_input') and vehicle.ptac:
                self.ptac_input.setText(str(vehicle.ptac))
            
            if hasattr(self, 'charge_utile_input') and vehicle.charge_utile:
                self.charge_utile_input.setText(str(vehicle.charge_utile))
            
            if hasattr(self, 'val_neuf') and vehicle.valeur_neuf:
                self.val_neuf.setText(f"{vehicle.valeur_neuf:,.0f}".replace(",", " "))
            
            if hasattr(self, 'val_venale') and vehicle.valeur_venale:
                self.val_venale.setText(f"{vehicle.valeur_venale:,.0f}".replace(",", " "))
            
            # ============================================================
            # 4. OPTIONS
            # ============================================================
            if hasattr(self, 'check_remorque'):
                self.check_remorque.setChecked(vehicle.has_remorque or False)
            
            if hasattr(self, 'check_inflammable'):
                self.check_inflammable.setChecked(vehicle.remorque_inflammable or False)
            
            if hasattr(self, 'check_double_commande'):
                self.check_double_commande.setChecked(vehicle.double_commande or False)
            
            if hasattr(self, 'check_rc_eleves'):
                self.check_rc_eleves.setChecked(vehicle.rc_eleves or False)
            
            if hasattr(self, 'check_engin_portuaire'):
                self.check_engin_portuaire.setChecked(vehicle.engin_portuaire or False)
            
            if hasattr(self, 'remorque_immat') and vehicle.remorque_immat:
                self.remorque_immat.setText(vehicle.remorque_immat)
                self.remorque_immat.setEnabled(vehicle.has_remorque or False)
            
            # ============================================================
            # 5. CODES TARIFAIRES
            # ============================================================
            self._pending_tarif_data = {
                "code_tarif": getattr(vehicle, 'code_tarif', None) or "",
                "libele_tarif": getattr(vehicle, 'libele_tarif', None) or "",
            }

            if hasattr(self, 'code_assure') and vehicle.code_assure:
                self.code_assure.setText(vehicle.code_assure)
            # ============================================================
            # 6. PROPRIÉTAIRES (Souscripteur et Assuré)
            # ============================================================
            # if hasattr(self, 'owner_id') and vehicle.owner_id:
            #     self.selected_customer_id = vehicle.owner_id
            #     self.selected_insured_id = vehicle.owner_id
                
            #     # Charger les détails du propriétaire
            #     self.load_owner_details_by_id(vehicle.owner_id)

            owner_id = getattr(vehicle, 'owner_id', None)
            customer_id = getattr(vehicle, 'customer_id', None) or owner_id
            insured_id = getattr(vehicle, 'insured_id', None) or owner_id

            if customer_id:
                self.selected_customer_id = customer_id

            if insured_id:
                self.selected_insured_id = insured_id

            # Charger le souscripteur (contact)
            if customer_id:
                self._load_contact_for_list(customer_id, self.customer_list)

            # Charger l'assuré / chauffeur (Driver ou Contact)
            if insured_id:
                self._load_insured_for_list(insured_id, self.driver_list)
            
            # ============================================================
            # 7. COMPAGNIE
            # ============================================================
            if hasattr(self, 'selected_cie_id') and vehicle.compagny_id:
                self.selected_cie_id = vehicle.compagny_id
                # Charger les détails de la compagnie
                self._load_company_by_id(vehicle.compagny_id)
            
            # ============================================================
            # 8. CONDUCTEUR (Driver)
            # ============================================================

            if hasattr(vehicle, 'driver') and vehicle.driver is not None:
                driver = vehicle.driver
                self.selected_driver_id = getattr(driver, 'id', None)

                if hasattr(self, 'driver_list'):
                    self._load_insured_for_list(driver.id, self.driver_list)

                if hasattr(self, 'lbl_driver_name'):
                    self.lbl_driver_name.setText(getattr(driver, 'driver_name', '') or getattr(driver, 'nom', ''))

            # ============================================================
            # 9. GARANTIES
            # ============================================================
            self._load_guarantee_values(vehicle)
            
            # ============================================================
            # 10. DATES
            # ============================================================
            if hasattr(self, 'date_debut') and vehicle.date_debut:
                self.date_debut.setDate(self._to_qdate(vehicle.date_debut))
                
            # Si un nombre de mois est stocké, l'appliquer (facultatif si vous n'avez pas le champ)
            if hasattr(self, 'mois_spin') and hasattr(vehicle, 'nb_mois') and vehicle.nb_mois:
                self.mois_spin.setValue(vehicle.nb_mois)
                
            # ✅ Recalculer l'affichage de la date de fin et du nombre de jours
            self._update_date_fin()
            
            # ============================================================
            # 11. FINANCES
            # ============================================================
            if hasattr(self, 'prime_brute') and vehicle.prime_brute:
                self.prime_brute.setText(f"{vehicle.prime_brute:,.0f}".replace(",", " "))
            
            if hasattr(self, 'reduction') and vehicle.reduction:
                self.reduction.setText(f"{vehicle.reduction:,.0f}".replace(",", " "))
            
            if hasattr(self, 'prime_nette') and vehicle.prime_nette:
                self.prime_nette.setText(f"{vehicle.prime_nette:,.0f}".replace(",", " "))
            
            if hasattr(self, 'accessoire') and vehicle.accessoires:
                self.accessoire.setText(f"{vehicle.accessoires:,.0f}".replace(",", " "))
            
            if hasattr(self, 'tva') and vehicle.tva:
                self.tva.setText(f"{vehicle.tva:,.0f}".replace(",", " "))
            
            if hasattr(self, 'asac') and vehicle.fichier_asac:
                self.asac.setText(f"{vehicle.fichier_asac:,.0f}".replace(",", " "))
            
            if hasattr(self, 'carte_rose') and vehicle.carte_rose:
                self.carte_rose.setText(f"{vehicle.carte_rose:,.0f}".replace(",", " "))
            
            if hasattr(self, 'vignette') and vehicle.vignette:
                self.vignette.setItemText(0, f"{vehicle.vignette:,.0f}".replace(",", " "))
            
            if hasattr(self, 'pttc') and vehicle.pttc:
                self.pttc.setText(f"{vehicle.pttc:,.0f}".replace(",", " "))
            
            print(f"✅ Données du véhicule {vehicle.immatriculation} chargées avec succès")

            # ============================================================
            # EXONÉRATION DTA
            # ============================================================
            if hasattr(self, 'check_exonere_dta'):
                # Vérifier si le véhicule a l'attribut exonere_dta
                if hasattr(vehicle, 'exonere_dta'):
                    self.check_exonere_dta.setChecked(vehicle.exonere_dta or False)
                elif hasattr(vehicle, 'vignette') and vehicle.vignette > 0:
                    # Si vignette > 0, c'est qu'il y a une exonération
                    self.check_exonere_dta.setChecked(True)
                    self.vignette.setVisible(True)
                    # Définir la valeur de la vignette
                    idx = self.vignette.findText(str(int(vehicle.vignette)))
                    if idx >= 0:
                        self.vignette.setCurrentIndex(idx)
            
        except Exception as e:
            print(f"❌ Erreur lors du chargement des données: {e}")
            import traceback
            traceback.print_exc()

    # def _load_guarantee_values(self, vehicle):
    #     """
    #     Charge les valeurs des garanties depuis l'objet Vehicle.
        
    #     Structure attendue :
    #     - vehicle.guarantees            : VehicleGuarantee (montants bruts)
    #     - vehicle.guarantee_reductions  : VehicleGuaranteeReduction (montants de réduction)
    #     - vehicle.guarantee_rates       : VehicleGuaranteeRate (taux %)
    #     - vehicle.guarantee_options     : VehicleGuaranteeOption (checkboxes)
    #     - vehicle.fleet_guarantees      : VehicleFleetGuarantee (garanties flotte)
    #     """
    #     try:
    #         guarantees         = getattr(vehicle, 'guarantees', None)
    #         reductions         = getattr(vehicle, 'guarantee_reductions', None)
    #         rates              = getattr(vehicle, 'guarantee_rates', None)
    #         options            = getattr(vehicle, 'guarantee_options', None)

    #         # Mapping clé formulaire → nom d'attribut dans le modèle
    #         mapping = {
    #             'rc': 'rc',
    #             'dr': 'dr',
    #             'vol': 'vol',
    #             'vb': 'vb',
    #             'in': 'in_garantie',
    #             'bris': 'bris',
    #             'ar': 'ar',
    #             'dta': 'dta',
    #             'ipt': 'ipt',
    #         }

    #         for form_key, model_key in mapping.items():
    #             if form_key not in self.garanties_widgets:
    #                 continue

    #             g = self.garanties_widgets[form_key]

    #             valeur_brute = float(getattr(guarantees, model_key, 0) or 0) if guarantees else 0.0
    #             valeur_taux  = float(getattr(rates, model_key, 0) or 0) if rates else 0.0
    #             valeur_red   = float(getattr(reductions, model_key, 0) or 0) if reductions else 0.0

    #             # Une garantie est "active" si elle a un montant brut > 0
    #             if valeur_brute > 0:
    #                 # 1. Cocher sans déclencher le handler
    #                 g['checkbox'].blockSignals(True)
    #                 g['checkbox'].setChecked(True)
    #                 g['checkbox'].blockSignals(False)

    #                 # 2. Configurer l'UI
    #                 self.handle_garantie_click(form_key, Qt.CheckState.Checked.value)

    #                 # 3. Récupérer les références fraîches (le widget IPT a pu être remplacé)
    #                 g = self.garanties_widgets[form_key]

    #                 # 4. Injecter les valeurs
    #                 if form_key == 'ipt':
    #                     g['montant_brut_input'].setText(
    #                         f"{valeur_brute:,.0f}".replace(",", " ")
    #                     )
    #                     g['montant_brut_label'].hide()
    #                     g['montant_brut_input'].show()
    #                 else:
    #                     g['montant_brut_label'].setText(
    #                         f"{valeur_brute:,.0f} FCFA".replace(",", " ")
    #                     )
    #                     g['montant_brut_input'].hide()
    #                     g['montant_brut_label'].show()

    #                 g['taux'].setText(f"{valeur_taux:.0f}" if valeur_taux > 0 else "")
    #                 g['montant_taux'].setText(f"{valeur_red:,.0f} FCFA".replace(",", " "))

    #                 # Recalculer le net pour cohérence
    #                 self.update_net_amount(form_key)
    #             else:
    #                 g['checkbox'].blockSignals(True)
    #                 g['checkbox'].setChecked(False)
    #                 g['checkbox'].blockSignals(False)
    #                 # g['montant_brut_container'].setVisible(False)
    #                 g['taux'].setVisible(False)
    #                 g['montant_taux'].setVisible(False)
    #                 g['montant_net'].setVisible(False)

    #     except Exception as e:
    #         print(f"Erreur _load_guarantee_values: {e}")
    #         import traceback
    #         traceback.print_exc()

    def _load_guarantee_values(self, vehicle):
        try:
            guarantees         = getattr(vehicle, 'guarantees', None)
            reductions         = getattr(vehicle, 'guarantee_reductions', None)
            rates              = getattr(vehicle, 'guarantee_rates', None)
            
            mapping = {
                'rc': 'rc', 'dr': 'dr', 'vol': 'vol', 'vb': 'vb',
                'in': 'in_garantie', 'bris': 'bris', 'ar': 'ar',
                'dta': 'dta', 'ipt': 'ipt',
            }

            for form_key, model_key in mapping.items():
                if form_key not in self.garanties_widgets:
                    continue

                g = self.garanties_widgets[form_key]

                valeur_brute = float(getattr(guarantees, model_key, 0) or 0) if guarantees else 0.0
                valeur_taux  = float(getattr(rates, model_key, 0) or 0) if rates else 0.0
                valeur_red   = float(getattr(reductions, model_key, 0) or 0) if reductions else 0.0

                if valeur_brute > 0:
                    # 1. Cocher sans déclencher le handler
                    g['checkbox'].blockSignals(True)
                    g['checkbox'].setChecked(True)
                    g['checkbox'].blockSignals(False)

                    # 2. Mettre à jour l'UI directement sans passer par handle_garantie_click
                    self.update_garantie_price(form_key, Qt.CheckState.Checked.value)

                    # 4. Injecter les valeurs
                    if form_key == 'ipt':
                        # Pour l'IPT, l'input existe
                        g['montant_brut_input'].setText(
                            f"{valeur_brute:,.0f}".replace(",", " ")
                        )
                        g['montant_brut_label'].hide()
                        g['montant_brut_input'].show()
                    else:
                        # Pour les autres, l'input est None, on ne touche qu'au label
                        g['montant_brut_label'].setText(
                            f"{valeur_brute:,.0f} FCFA".replace(",", " ")
                        )
                        # ✅ On vérifie que l'input existe avant de le cacher
                        if g.get('montant_brut_input') is not None:
                            g['montant_brut_input'].hide()
                        g['montant_brut_label'].show()

                    g['taux'].setText(f"{valeur_taux:.0f}" if valeur_taux > 0 else "")
                    g['montant_taux'].setText(f"{valeur_red:,.0f} FCFA".replace(",", " "))

                    self.update_net_amount(form_key)
                else:
                    g['checkbox'].blockSignals(True)
                    g['checkbox'].setChecked(False)
                    g['checkbox'].blockSignals(False)
                    
                    # ✅ L'appel suivant gère le masquage et affiche "-"
                    self.update_garantie_price(form_key, Qt.CheckState.Unchecked.value)
                    
        except Exception as e:
            print(f"Erreur _load_guarantee_values: {e}")
            import traceback
            traceback.print_exc()

    def _on_ipt_brut_changed(self, key, text):
        """Appelée quand l'utilisateur modifie le montant brut de l'IPT."""
        if key != 'ipt':
            return

        # Ne pas reformater pendant la frappe — juste recalculer
        self.update_net_amount(key)

    def _format_brut_on_finish(self, key, widget):
        """
        Reformate le montant brut de l'IPT à la sortie du champ.
        Évite de perturber la frappe (contrairement à un formatage en temps réel).

        Args:
            key: Clé de la garantie (doit être 'ipt')
            widget: Le QLineEdit concerné
        """
        if key != 'ipt':
            return

        try:
            # Nettoyer la saisie
            text = widget.text().strip().replace(" ", "").replace(",", ".").replace("FCFA", "")
            try:
                val = float(text) if text else 0.0
            except ValueError:
                val = 0.0

            # Reformater proprement (ex: "15000" -> "15 000")
            formatted = f"{val:,.0f}".replace(",", " ")

            # Bloquer les signaux le temps d'écrire (évite un rappel de textChanged)
            widget.blockSignals(True)
            widget.setText(formatted)
            widget.blockSignals(False)

            # Recalculer le net avec la valeur finale
            self.update_net_amount(key)

        except Exception as e:
            print(f"⚠️ Erreur lors du formatage du montant brut IPT: {e}")

    def update_net_amount(self, key):
        garantie = self.garanties_widgets.get(key)
        if not garantie:
            return
        try:
            if key == 'ipt':
                brut_text = garantie['montant_brut_input'].text() or "0"
            else:
                brut_text = garantie['montant_brut_label'].text() or "0 FCFA"

            brut_text = brut_text.replace(" FCFA", "").replace(" ", "").replace(",", ".")
            try:
                montant_brut = float(brut_text) if brut_text else 0.0
            except ValueError:
                montant_brut = 0.0

            taux_text = garantie['taux'].text().strip()
            if taux_text.endswith('%'):
                taux_text = taux_text[:-1]
            try:
                taux = float(taux_text) if taux_text else 0.0
            except ValueError:
                taux = 0.0

            if taux > 0:
                reduction = montant_brut * (taux / 100.0)
                montant_net = montant_brut - reduction
            else:
                reduction = 0.0
                montant_net = montant_brut

            garantie['montant_taux'].setText(f"{reduction:,.0f} FCFA".replace(",", " "))
            garantie['montant_net'].setText(f"{montant_net:,.0f} FCFA".replace(",", " "))
            self.calculate_total_premium()
        except Exception as e:
            print(f"Erreur update_net_amount({key}): {e}")

    def _load_company_by_id(self, compagny_id):
        """Charge les détails d'une compagnie par son ID."""
        try:
            compagny = self.controller.vehicles.get_compagnie_by_id(compagny_id)
            if not compagny:
                return

            # ✅ Vérifier si la compagnie est déjà dans la liste
            found = False
            if hasattr(self, 'company_list'):
                for i in range(self.company_list.count()):
                    item = self.company_list.item(i)
                    if item and item.data(Qt.UserRole):
                        if getattr(item.data(Qt.UserRole), 'id', None) == compagny_id:
                            self.company_list.setCurrentItem(item)
                            found = True
                            break

                # ✅ Si absente, l'ajouter à la liste
                if not found:
                    display = f"{compagny.nom} - {compagny.code or ''}"
                    item = QListWidgetItem(display)
                    item.setData(Qt.UserRole, compagny)
                    self.company_list.addItem(item)
                    self.company_list.setCurrentItem(item)

            # Mettre à jour les détails (même si display_company_details
            # est appelé par le signal currentRowChanged)
            if hasattr(self, 'lbl_company_name'):
                self.lbl_company_name.setText(compagny.nom.upper())

            if hasattr(self, 'lbl_company_info'):
                info = f"""📌 Code: {compagny.code or 'N/A'}
    📞 Tél: {compagny.telephone or 'N/A'}
    📧 Email: {compagny.email or 'N/A'}
    📍 Adresse: {compagny.adresse or 'N/A'}"""
                self.lbl_company_info.setText(info)

            # Charger les tarifs de la compagnie
            self.selected_cie_id = compagny.id

            self._load_compagnie_reductions(compagny)


        except Exception as e:
            print(f"❌ Erreur chargement compagnie {compagny_id}: {e}")
            import traceback
            traceback.print_exc()

    def freeze_ui(self):
        """Désactive tous les champs pour la consultation"""
        for widget in self.findChildren((QLineEdit, QComboBox, QTextEdit, QCheckBox, QDateEdit)):
            widget.setEnabled(False)
        for widget in self.findChildren(QListWidget):
            widget.setEnabled(False)
        if hasattr(self, 'btn_save'):
            self.btn_save.setEnabled(False)
        self.setWindowTitle("Consultation du véhicule")

    def _setup_footer(self, parent_layout):
        """Configure le pied de page"""
        footer = QHBoxLayout()
        footer.setContentsMargins(30, 20, 30, 30)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: none;
                border-radius: 6px;
                background-color: {Colors.GRAY_100};
                height: 8px;
                text-align: center;
                font-size: 10px;
                font-weight: 500;
                color: {Colors.TEXT_PRIMARY};
            }}
            QProgressBar::chunk {{
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {Colors.PRIMARY}, stop:1 {Colors.PRIMARY_DARK});
                border-radius: 6px;
            }}
        """)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        
        self.btn_save = QPushButton("💾 ENREGISTRER LE VÉHICULE")
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {Colors.PRIMARY}, stop:1 {Colors.PRIMARY_DARK});
                color: {Colors.WHITE};
                font-size: 15px;
                font-weight: bold;
                border-radius: 16px;
                padding: 14px 32px;
                font-family: 'Segoe UI';
                letter-spacing: 1px;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {Colors.PRIMARY_HOVER}, stop:1 {Colors.PRIMARY});
            }}
            QPushButton:pressed {{
                padding-top: 15px;
                padding-bottom: 13px;
            }}
        """)
        self.btn_save.clicked.connect(self.validate_and_save)
        
        footer.addStretch()
        footer.addWidget(self.progress_bar)
        footer.addStretch()
        footer.addWidget(self.btn_save)
        footer.addStretch()
        
        parent_layout.addLayout(footer)

    # ============================================================
    # MÉTHODES DE SAUVEGARDE (simplifiées)
    # ============================================================

    def get_form_data(self):
        """
        Récupère toutes les données du formulaire pour la sauvegarde
        
        Returns:
            dict: Dictionnaire des données du formulaire
        """
        data = {}
        
        # ============================================================
        # IDENTIFICATION
        # ============================================================
        if hasattr(self, 'immat_input'):
            data["immatriculation"] = self.immat_input.text().strip().upper()
        else:
            data["immatriculation"] = ""
        
        if hasattr(self, 'chassis_input'):
            data["chassis"] = self.chassis_input.text().strip().upper()
        else:
            data["chassis"] = ""
        
        if hasattr(self, 'marque_input'):
            data["marque"] = self.marque_input.currentText().strip().upper()
        else:
            data["marque"] = ""
        
        if hasattr(self, 'modele_input'):
            data["modele"] = self.modele_input.text().strip()
        else:
            data["modele"] = ""
        
        if hasattr(self, 'annee_input'):
            data["annee"] = int(self.annee_input.text()) if self.annee_input.text().isdigit() else None
        else:
            data["annee"] = None
        
        if hasattr(self, 'date_mise_circulation'):
            data["date_mise_circulation"] = self.date_mise_circulation.date().toPython()
        else:
            data["date_mise_circulation"] = None
        
        # ============================================================
        # CLASSIFICATION ASAC
        # ============================================================
        if hasattr(self, 'asac_combo_cat'):
            cat_text = self.asac_combo_cat.currentText().strip()
            # Extraire le code avant le " - "
            data["categorie"] = cat_text.split(" - ")[0] if " - " in cat_text else cat_text
        elif hasattr(self, 'combo_cat'):
            cat_text = self.combo_cat.currentText().strip()
            data["categorie"] = cat_text.split(" - ")[0] if " - " in cat_text else cat_text
        else:
            data["categorie"] = ""
        
        if hasattr(self, 'combo_genre'):
            genre_text = self.combo_genre.currentText().strip()
            data["genre"] = genre_text.split(" - ")[0] if " - " in genre_text else genre_text
        else:
            data["genre"] = ""
        
        if hasattr(self, 'combo_type'):
            type_text = self.combo_type.currentText().strip()
            data["type_vehicule"] = type_text.split(" - ")[0] if " - " in type_text else type_text
        else:
            data["type_vehicule"] = ""
        
        if hasattr(self, 'combo_usage'):
            usage_text = self.combo_usage.currentText().strip()
            data["usage"] = usage_text.split(" - ")[0] if " - " in usage_text else usage_text
        else:
            data["usage"] = ""
        
        if hasattr(self, 'combo_energie'):
            energie_text = self.combo_energie.currentText().strip()
            data["energie"] = energie_text.split(" - ")[0] if " - " in energie_text else energie_text
        else:
            data["energie"] = ""
        
        if hasattr(self, 'combo_zone'):
            zone_text = self.combo_zone.currentText().strip()
            # Extraire la lettre après "ZA - Zone A" -> "A"
            if " - " in zone_text:
                # Prendre la dernière lettre (ex: "ZA" -> "A")
                code = zone_text.split(" - ")[0].strip()  # "ZA"
                data["zone"] = code[-1] if code else ""   # "A"
            else:
                # Si c'est déjà "A", "B" ou "C"
                data["zone"] = zone_text
        else:
            data["zone"] = ""
        
        # ============================================================
        # CARACTÉRISTIQUES TECHNIQUES
        # ============================================================
        if hasattr(self, 'usage_input'):
            data["puissance_fiscale"] = self.get_int_value(self.usage_input)
        else:
            data["puissance_fiscale"] = 0
        
        if hasattr(self, 'places_input'):
            data["places"] = self.get_int_value(self.places_input)
        else:
            data["places"] = 5
        
        if hasattr(self, 'cylindree_input'):
            data["cylindree"] = self.get_int_value(self.cylindree_input)
        else:
            data["cylindree"] = 0
        
        if hasattr(self, 'ptac_input'):
            data["ptac"] = self.get_int_value(self.ptac_input)
        else:
            data["ptac"] = 0
        
        if hasattr(self, 'charge_utile_input'):
            data["charge_utile"] = self.get_int_value(self.charge_utile_input)
        else:
            data["charge_utile"] = 0
        
        if hasattr(self, 'val_neuf'):
            data["valeur_neuf"] = self.get_float_value(self.val_neuf)
        else:
            data["valeur_neuf"] = 0
        
        if hasattr(self, 'val_venale'):
            data["valeur_venale"] = self.get_float_value(self.val_venale)
        else:
            data["valeur_venale"] = 0
        
        # ============================================================
        # OPTIONS
        # ============================================================
        if hasattr(self, 'check_remorque'):
            data["has_remorque"] = self.check_remorque.isChecked()
        else:
            data["has_remorque"] = False
        
        if hasattr(self, 'check_inflammable'):
            data["remorque_inflammable"] = self.check_inflammable.isChecked()
        else:
            data["remorque_inflammable"] = False
        
        if hasattr(self, 'check_double_commande'):
            data["double_commande"] = self.check_double_commande.isChecked()
        else:
            data["double_commande"] = False
        
        if hasattr(self, 'check_rc_eleves'):
            data["rc_eleves"] = self.check_rc_eleves.isChecked()
        else:
            data["rc_eleves"] = False
        
        if hasattr(self, 'check_engin_portuaire'):
            data["engin_portuaire"] = self.check_engin_portuaire.isChecked()
        else:
            data["engin_portuaire"] = False
        
        if hasattr(self, 'remorque_immat'):
            data["remorque_immat"] = self.remorque_immat.text().strip().upper()
        else:
            data["remorque_immat"] = ""
        
        # ============================================================
        # CODES TARIFAIRES
        # ============================================================
        if hasattr(self, 'code_tarif'):
            data["code_tarif"] = self.code_tarif.currentText().strip()
        else:
            data["code_tarif"] = ""
        
        if hasattr(self, 'combo_fleet'):
            data["libele_tarif"] = self.combo_fleet.currentText().strip()
        else:
            data["libele_tarif"] = ""
        
        if hasattr(self, 'code_assure'):
            data["code_assure"] = self.code_assure.text().strip()
        else:
            data["code_assure"] = ""
        
        # ============================================================
        # PROPRIÉTAIRES
        # ============================================================
        data["customer_id"] = getattr(self, 'selected_customer_id', None)
        data["insured_id"] = getattr(self, 'selected_insured_id', None)
        data["compagny_id"] = self.selected_cie_id if hasattr(self, 'selected_cie_id') else None
        data["owner_id"] = getattr(self, 'selected_customer_id', None)  # Alias pour compatibilité
        
        # ============================================================
        # CONDUCTEUR
        # ============================================================
        if hasattr(self, 'selected_driver_id') and self.selected_driver_id:
            # ✅ Récupérer le chauffeur depuis la base
            driver = self.controller.contacts.get_driver_by_id(self.selected_driver_id)
            if driver:
                # ✅ Préparer les données du conducteur pour la table Driver
                driver_data = {
                    'nom': getattr(driver, 'nom', ''),
                    'date_naissance': getattr(driver, 'date_naissance', None),
                    'num_permis': getattr(driver, 'num_permis', ''),
                    'cat_permis': getattr(driver, 'cat_permis', ''),
                    'date_permis': getattr(driver, 'date_permis', None),
                    'subscriber': getattr(driver, 'subscriber', ''),
                }
                data["driver"] = driver_data
        else:
            data["driver"] = {}
        
        # ============================================================
        # DATES (source de vérité : garantie_date_section si présente)
        # ============================================================
        if hasattr(self, 'garantie_date_section'):
            data["date_debut"] = self.garantie_date_section.get_date_debut().toPython()
            data["date_fin"]   = self.garantie_date_section.get_date_fin().toPython()
            data["nbr_jour"]   = self.garantie_date_section.get_nb_jours()
            data["nb_mois"]    = self.garantie_date_section.get_nb_mois()
        else:
            # fallback sur les anciens widgets
            if hasattr(self, 'date_debut'):
                data["date_debut"] = self.date_debut.date().toPython()
                d_debut = self.date_debut.date().toPython()
            else:
                data["date_debut"] = None
                d_debut = None

            if d_debut and hasattr(self, 'mois_spin'):
                from calendar import monthrange
                mois = self.mois_spin.value()
                total_months = d_debut.month - 1 + mois
                year = d_debut.year + total_months // 12
                month = total_months % 12 + 1
                day = min(d_debut.day, monthrange(year, month)[1])
                data["date_fin"] = date(year, month, day)
                data["nbr_jour"] = (data["date_fin"] - d_debut).days
                data["nb_mois"] = mois
            else:
                data["date_fin"] = None
                data["nbr_jour"] = 0
                data["nb_mois"] = 0

        # ============================================================
        # CONDUCTEUR - Préparer les données pour la table Driver
        # ============================================================
        driver_data = {}
        
        if hasattr(self, 'nom'):
            driver_data["nom"] = self.nom.text().strip()
        else:
            driver_data["nom"] = ""
        
        if hasattr(self, 'date_naissance'):
            driver_data["date_naissance"] = self.driver_birth.date().toPython()
        else:
            driver_data["date_naissance"] = None
        
        if hasattr(self, 'num_permis'):
            driver_data["num_permis"] = self.num_permis.text().strip()
        else:
            driver_data["num_permis"] = ""
        
        if hasattr(self, 'categorie_permis'):
            driver_data["categorie_permis"] = self.cat_permis.currentText()
        else:
            driver_data["categorie_permis"] = ""
        
        if hasattr(self, 'date_permis'):
            driver_data["date_permis"] = self.date_permis.date().toPython()
        else:
            driver_data["date_permis"] = None
        
        if hasattr(self, 'driver_licence_authority'):
            driver_data["autorite_delivrance"] = self.driver_licence_authority.text().strip()
        else:
            driver_data["autorite_delivrance"] = ""
        
        # Ajouter les données du conducteur au dictionnaire principal
        data["driver"] = driver_data
        
        # ============================================================
        # FINANCES (récupérées depuis les champs de l'onglet financier)
        # ============================================================
        if hasattr(self, 'prime_brute'):
            data["prime_brute"] = self.get_float_value(self.prime_brute)
        else:
            data["prime_brute"] = 0
        
        if hasattr(self, 'reduction'):
            data["reduction"] = self.get_float_value(self.reduction)
        else:
            data["reduction"] = 0
        
        if hasattr(self, 'prime_nette'):
            data["prime_nette"] = self.get_float_value(self.prime_nette)
        else:
            data["prime_nette"] = 0
        
        if hasattr(self, 'accessoire'):
            data["accessoires"] = self.get_float_value(self.accessoire)
        else:
            data["accessoires"] = 0
        
        if hasattr(self, 'tva'):
            data["tva"] = self.get_float_value(self.tva)
        else:
            data["tva"] = 0
        
        if hasattr(self, 'asac'):
            data["fichier_asac"] = self.get_float_value(self.asac)
        else:
            data["fichier_asac"] = 0
        
        if hasattr(self, 'carte_rose'):
            data["carte_rose"] = self.get_float_value(self.carte_rose)
        else:
            data["carte_rose"] = 0
        
        if hasattr(self, 'vignette'):
            data["vignette"] = self.get_float_value(self.vignette)
        else:
            data["vignette"] = 0
        
        if hasattr(self, 'pttc'):
            data["pttc"] = self.get_float_value(self.pttc)
        else:
            data["pttc"] = 0

        # ============================================================
        # EXONÉRATION DTA ET VIGNETTE
        # ============================================================
        if hasattr(self, 'check_exonere_dta'):
            data["exonere_dta"] = self.check_exonere_dta.isChecked()
        else:
            data["exonere_dta"] = False
        
        # Récupérer la vignette depuis la combo box
        if hasattr(self, 'vignette'):
            vignette_text = self.vignette.currentText()
            data["vignette"] = float(vignette_text.replace(" ", "")) if vignette_text else 0
        else:
            data["vignette"] = 0
        
        # ============================================================
        # GARANTIES
        # ============================================================
        for key, garantie in self.garanties_widgets.items():
            if garantie['checkbox'].isChecked():
                if key == 'ipt':
                    brut_text = garantie['montant_brut_input'].text() or "0"
                else:
                    brut_text = garantie['montant_brut_label'].text() or "0 FCFA"
                brut_text = brut_text.replace(" FCFA", "").replace(" ", "").replace(",", ".")
                data[f"amt_{key}_brut"] = float(brut_text) if brut_text else 0
                
                # Montant net
                net_text = garantie['montant_net'].text()
                net_text = net_text.replace(" FCFA", "").replace(" ", "").replace(",", ".")
                data[f"amt_{key}_net"] = float(net_text) if net_text else 0
                
                # Réduction
                red_text = garantie['montant_taux'].text()
                red_text = red_text.replace(" FCFA", "").replace(" ", "").replace(",", ".")
                data[f"amt_{key}_red"] = float(red_text) if red_text else 0
                
                # Taux
                taux_text = garantie['taux'].text().strip()
                if taux_text.endswith('%'):
                    taux_text = taux_text[:-1]
                data[f"red_{key}"] = float(taux_text) if taux_text else 0
            else:
                data[f"amt_{key}_brut"] = 0
                data[f"amt_{key}_net"] = 0
                data[f"amt_{key}_red"] = 0
                data[f"red_{key}"] = 0
        
        return data

    def _extract_zone(self, text: str) -> str:
        """
        Extrait la zone de circulation d'une chaîne du type "ZA - Zone A"
        
        Args:
            text: Chaîne contenant le code et le libellé
        
        Returns:
            str: Zone (ex: "A", "B" ou "C")
        """
        if not text:
            return ""
        if " - " in text:
            code = text.split(" - ")[0].strip()  # "ZA"
            return code[-1] if code else ""      # "A"
        return text.strip()

    def validate_and_save(self):
        """
        Valide et sauvegarde le véhicule avec toutes les données du formulaire
        Conforme aux spécifications API ASAC
        """
        print("🔍 validate_and_save() appelée")
        
        # ============================================================
        # 1. VALIDATION DES CHAMPS OBLIGATOIRES
        # ============================================================
        errors = []
        
        # Identification
        if not hasattr(self, 'immat_input') or not self.immat_input.text().strip():
            errors.append("❌ Immatriculation obligatoire")
        if not hasattr(self, 'chassis_input') or not self.chassis_input.text().strip():
            errors.append("❌ N° Châssis obligatoire")
        if not hasattr(self, 'marque_input') or not self.marque_input.currentText().strip():
            errors.append("❌ Marque obligatoire")
        if not hasattr(self, 'modele_input') or not self.modele_input.text().strip():
            errors.append("❌ Modèle obligatoire")
        
        # Classification ASAC
        if hasattr(self, 'combo_cat') and not self.combo_cat.currentText().strip():
            errors.append("❌ Catégorie obligatoire")
        if hasattr(self, 'combo_genre') and not self.combo_genre.currentText().strip():
            errors.append("❌ Genre obligatoire")
        if hasattr(self, 'combo_type') and not self.combo_type.currentText().strip():
            errors.append("❌ Type obligatoire")
        if hasattr(self, 'combo_usage') and not self.combo_usage.currentText().strip():
            errors.append("❌ Usage obligatoire")
        if hasattr(self, 'combo_energie') and not self.combo_energie.currentText().strip():
            errors.append("❌ Énergie obligatoire")
        if hasattr(self, 'combo_zone') and not self.combo_zone.currentText().strip():
            errors.append("❌ Zone de circulation obligatoire")
        
        # Caractéristiques
        if hasattr(self, 'usage_input') and not self.usage_input.text().strip():
            errors.append("❌ Puissance fiscale obligatoire")
        if hasattr(self, 'places_input') and not self.places_input.text().strip():
            errors.append("❌ Nombre de places obligatoire")
        if hasattr(self, 'val_neuf') and not self.val_neuf.text().strip():
            errors.append("❌ Valeur à neuf obligatoire")
        if hasattr(self, 'val_venale') and not self.val_venale.text().strip():
            errors.append("❌ Valeur vénale obligatoire")
        
        # Propriétaire (Souscripteur/Assuré)
        if hasattr(self, 'customer_list') and self.customer_list.currentItem() is None:
            errors.append("❌ Souscripteur obligatoire (sélectionnez un contact)")
        if hasattr(self, 'driver_list') and self.driver_list.currentItem() is None:
            errors.append("❌ Assuré obligatoire (sélectionnez un contact)")
        
        # Conducteur
        if hasattr(self, 'nom') and not self.normalGeometry.text().strip():
            errors.append("❌ Nom du conducteur obligatoire")
        if hasattr(self, 'num_permis') and not self.num_permis.text().strip():
            errors.append("❌ N° de permis obligatoire")
        if hasattr(self, 'cat_permis') and not self.cat_permis.currentText().strip():
            errors.append("❌ Catégorie du permis obligatoire")
        
        # Compagnie
        if hasattr(self, 'company_list') and self.company_list.currentItem() is None:
            errors.append("❌ Compagnie d'assurance obligatoire")
        
        # ============================================================
        # 2. AFFICHAGE DES ERREURS
        # ============================================================
        if errors:
            error_msg = "\n".join(errors)
            QMessageBox.warning(self, "Champs obligatoires", 
                f"Veuillez corriger les erreurs suivantes :\n\n{error_msg}")
            return
        
        # ============================================================
        # 3. CONFIRMATION DE L'UTILISATEUR
        # ============================================================
        mode_text = "modification" if self.mode == "edit" else "création"
        reply = QMessageBox.question(
            self, 
            "Confirmation",
            f"Voulez-vous confirmer la {mode_text} de ce véhicule ?\n\n"
            f"🚗 {self.immat_input.text().strip().upper()}\n"
            f"🏭 {self.marque_input.currentText().strip()} {self.modele_input.text().strip()}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.No:
            return
        
        # ============================================================
        # 4. PRÉPARATION DE L'UI
        # ============================================================
        self._prepare_save_ui()
        
        try:
            # ============================================================
            # 5. RÉCUPÉRATION DES DONNÉES DU FORMULAIRE
            # ============================================================
            data = self.get_form_data()
            
            # ============================================================
            # 6. INFORMATIONS RÉSEAU
            # ============================================================
            local_ip = socket.gethostbyname(socket.gethostname())
            public_ip = None
            try:
                public_ip = requests.get('https://api.ipify.org', timeout=1).text
            except Exception:
                public_ip = "Non disponible"
            
            current_user_id = getattr(self.current_user, 'id', 1)
            
            # ============================================================
            # 7. SAUVEGARDE
            # ============================================================
            self.progress_bar.setValue(30)
            
            def save_vehicle():
                from addons.Automobiles.controllers.automobile_controller import VehicleController
                from core.database import SessionLocal
                
                session = SessionLocal()
                try:
                    vehicle_ctrl = VehicleController(session)
                    
                    if self.vehicle_id:
                        # Mise à jour
                        return vehicle_ctrl.update_vehicle(
                            vehicle_id=self.vehicle_id,
                            new_data=data,
                            user_id=current_user_id,
                            local_ip=local_ip,
                            public_ip=public_ip
                        )
                    else:
                        # Création
                        return vehicle_ctrl.create_vehicle(
                            data=data,
                            user_id=current_user_id,
                            local_ip=local_ip,
                            public_ip=public_ip
                        )
                finally:
                    session.close()
            
            async_query.execute(
                save_vehicle,
                on_finished=self._on_save_finished,
                on_error=self._on_save_error,
                show_loader=True,
                loader_message="Enregistrement du véhicule..."
            )
            
        except Exception as e:
            self._reset_save_ui()
            QMessageBox.critical(self, "Erreur de sauvegarde", f"Détails : {str(e)}")
            import traceback
            traceback.print_exc()

    def _prepare_save_ui(self):
        """Prépare l'interface avant la sauvegarde"""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self.btn_save.setEnabled(False)
        self.btn_save.setText("⏳ Traitement en cours...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(10)
        QApplication.processEvents()

    def _reset_save_ui(self):
        """Réinitialise l'interface après la sauvegarde"""
        QApplication.restoreOverrideCursor()
        self.btn_save.setEnabled(True)
        self.btn_save.setText("💾 ENREGISTRER LE VÉHICULE")
        self.progress_bar.setVisible(False)
        self.progress_bar.setValue(0)

    def _on_save_finished(self, result):
        """Callback en cas de succès de la sauvegarde"""
        QApplication.restoreOverrideCursor()
        self.progress_bar.setValue(100)
        
        if not isinstance(result, (tuple, list)) or len(result) == 0:
            self._reset_save_ui()
            QMessageBox.critical(self, "Erreur de sauvegarde", "Résultat inattendu")
            return
        
        success = result[0]
        if success:
            message = result[1] if len(result) > 1 else "Véhicule enregistré avec succès"
            if self.vehicle_id:
                self.controller.vehicles.invalidate_all_cache()
            QMessageBox.information(self, "Succès", message)
            self.accept()
            return
        
        message = result[1] if len(result) > 1 else "Erreur inconnue"
        self._reset_save_ui()
        QMessageBox.critical(self, "Erreur de sauvegarde", f"Détails : {message}")

    def _on_save_error(self, error):
        """Callback en cas d'erreur de sauvegarde"""
        self._reset_save_ui()
        QMessageBox.critical(self, "Erreur de sauvegarde", f"Détails : {error}")

    # ============================================================
    # MÉTHODES À COMPLÉTER (onglets autres)
    # ============================================================
    
    def _create_identification_tab(self):
        """Crée l'onglet d'identification du véhicule avec ScrollArea"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # ScrollArea pour tout le contenu
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                border: none;
                background: #f1f2f6;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #cbd5e0;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #3498db;
            }
        """)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(20)
        content_layout.setContentsMargins(25, 25, 25, 25)
        
        # Style commun
        field_style = """
            QLineEdit, QComboBox, QDateEdit {
                border: 2px solid #e2e8f0;
                border-radius: 12px;
                padding: 10px 14px;
                background-color: white;
                font-size: 13px;
                color: #2d3748;
                font-family: 'Segoe UI';
            }
            QLineEdit:focus, QComboBox:focus, QDateEdit:focus {
                border-color: #3498db;
                background-color: #f0f9ff;
            }
            QLabel {
                color: #4a5568;
                font-weight: 600;
                font-size: 12px;
                margin-bottom: 4px;
            }
        """
        
        group_style = """
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                border: 2px solid #e2e8f0;
                border-radius: 16px;
                margin-top: 12px;
                padding-top: 12px;
                background: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 20px;
                padding: 0 12px 0 12px;
                color: #2c3e50;
            }
        """
        
        # Groupe: Immatriculation et identification
        group_id = QGroupBox("🔑 Identification du véhicule")
        group_id.setStyleSheet(group_style)
        
        id_layout = QGridLayout(group_id)
        id_layout.setSpacing(15)
        id_layout.setContentsMargins(25, 25, 25, 25)
        
        # Ligne 1: Immatriculation et Châssis
        id_layout.addWidget(self._create_label("🔢", "Immatriculation *"), 0, 0)
        id_layout.addWidget(self._create_label("🔧", "N° Châssis *"), 0, 1)
        
        self.immat_input = QLineEdit()
        self.immat_input.setPlaceholderText("EX: LS-123-AB")
        self.immat_input.setStyleSheet(field_style)
        self.immat_input.textChanged.connect(self._on_immat_change)
        id_layout.addWidget(self.immat_input, 1, 0)
        
        self.chassis_input = QLineEdit()
        self.chassis_input.setPlaceholderText("N° de châssis du véhicule")
        self.chassis_input.setStyleSheet(field_style)
        id_layout.addWidget(self.chassis_input, 1, 1)
        
        # Ligne 2: Marque, Modèle, Année
        id_layout.addWidget(self._create_label("🏭", "Marque *"), 2, 0)
        id_layout.addWidget(self._create_label("📱", "Modèle *"), 2, 1)
        id_layout.addWidget(self._create_label("📅", "Année"), 2, 2)
        
        self.marque_input = QComboBox()
        self.marque_input.setStyleSheet(field_style)
        self.marque_input.setEditable(True)  # Permet de saisir une marque personnalisée
        self.marque_input.setPlaceholderText("Sélectionner ou saisir une marque...")
        id_layout.addWidget(self.marque_input, 3, 0)
        for brand in VEHICLE_BRANDS:
            self.marque_input.addItem(brand, brand)
        
        self.modele_input = QLineEdit()
        self.modele_input.setPlaceholderText("EX: COROLLA")
        self.modele_input.setStyleSheet(field_style)
        id_layout.addWidget(self.modele_input, 3, 1)
        
        self.annee_input = QLineEdit()
        self.annee_input.setPlaceholderText("2024")
        self.annee_input.setStyleSheet(field_style)
        id_layout.addWidget(self.annee_input, 3, 2)
        
        # Ligne 3: Date première mise en circulation
        id_layout.addWidget(self._create_label("📅", "1ère mise en circulation"), 4, 0)
        
        self.date_mise_circulation = QDateEdit()
        self.date_mise_circulation.setDisplayFormat("dd/MM/yyyy")
        self.date_mise_circulation.setCalendarPopup(True)
        self.date_mise_circulation.setDate(QDate.currentDate().addYears(-5))
        self.date_mise_circulation.setStyleSheet(field_style)
        id_layout.addWidget(self.date_mise_circulation, 5, 0)


        fleet_selector = QGroupBox("🔑 Attribution de flotte")
        fleet_selector.setStyleSheet(group_style)
        fleet_selector_layout = QVBoxLayout(fleet_selector)
        fleet_selector_layout.setSpacing(12)
        fleet_selector_layout.setContentsMargins(20, 20, 20, 20)

        #Recherche des flottes
        search_fleet_layout = QHBoxLayout()
        search_fleet_layout.setSpacing(10)
        self.search_fleet = QLineEdit()
        self.search_fleet.setPlaceholderText("Lier ce véhicule à une flotte existante")
        self.search_fleet.setStyleSheet(field_style)
        self.search_fleet.textChanged.connect(self.filter_fleets)
        search_fleet_layout.addWidget(self.search_fleet, 1)

        new_fleet_btn = QPushButton("Ajouter flotte")
        new_fleet_btn.setStyleSheet(f"""
            QPusButton{{
                background: {Colors.SUCCESS};
                color: {Colors.WHITE};
                border-radius: 8px;
                padding: 8px;
                font_weight: 600;
                font-size: 12px
            }}
        """)

        new_fleet_btn.clicked.connect(self._open_new_fleet_dialog)
        search_fleet_layout.addWidget(new_fleet_btn)

        fleet_selector_layout.addLayout(search_fleet_layout)

        #SEPARATEUR
        fleet_sep = QFrame()
        # fleet_sep(QFrame.HLine)
        fleet_sep.setStyleSheet(f"background: {Colors.BORDER}; margin: 4px 0;")
        fleet_selector_layout.addWidget(fleet_sep)

        #Contenu principal : Liste + Détails
        fleet_content = QHBoxLayout()
        fleet_content.setSpacing(15)

        # Liste des flottes disponibles
        self.fleet_list = QListWidget()
        self.fleet_list.setFixedWidth(200)
        self.fleet_list.setMinimumHeight(150)
        self.fleet_list.setStyleSheet(f"""
            QListWidget {{
                border: 2px solid {Colors.BORDER};
                border-radius: 10px;
                background: {Colors.WHITE};
                outline: none;
                padding: 4px;
            }}
            QListWidget::item {{
                padding: 10px 12px;
                border-radius: 6px;
                margin: 1px;
                font-size: 12px;
            }}
            QListWidget::item:hover {{
                background: {Colors.GRAY_100};
            }}
            QListWidget::item:selected {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {Colors.PRIMARY}, stop:1 {Colors.PRIMARY_DARK});
                color: {Colors.WHITE};
            }}
        """)

        self.fleet_list.currentRowChanged.connect(self.display_fleet_details)
        fleet_content.addWidget(self.fleet_list)
        fleet_selector_layout.addLayout(fleet_content)

        #Carte de visualisation de détails
        self.fleet_detail_card = QFrame()
        self.fleet_detail_card.setObjectName("FleetCard")
        self.fleet_detail_card.setStyleSheet(f"""
             QFrame#FleetCard {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {Colors.GRAY_50}, stop:1 {Colors.GRAY_100});
                    border-radius: 12px;
                    border: 2px solid {Colors.BORDER};
                    padding: 16px;
                }}
        """)


        fleet_card_layout = QHBoxLayout(self.fleet_detail_card)
        fleet_card_layout.setSpacing(15)

        #information
        information_fleet_widget = QWidget()
        info_fleet_layout = QVBoxLayout(information_fleet_widget)
        info_fleet_layout.setSpacing(6)
        info_fleet_layout.setContentsMargins(0, 0, 0, 0)

        self.lbl_fleet_name = QLabel("Aucune flotte sélectionnée")
        self.lbl_fleet_name.setStyleSheet(f"""
            font-size: 15px;
            font-weight: 700;
            color: {Colors.TEXT_PRIMARY};
        """)

        self.lbl_fleet_info= QLabel("Sélectionnez une flotte dans la liste")
        self.lbl_fleet_info.setStyleSheet(f"""
            font-size: 12px;
            color: {Colors.TEXT_MUTED};
            line-height: 1.6;
        """)
        self.lbl_fleet_info.setWordWrap(True)

        info_fleet_layout.addWidget(self.lbl_fleet_name)
        info_fleet_layout.addWidget(self.lbl_fleet_info)
        info_fleet_layout.addStretch()

        fleet_card_layout.addWidget(information_fleet_widget, 1)
        fleet_content.addWidget(self.fleet_detail_card, 1)

        content_layout.addWidget(group_id)
        content_layout.addWidget(fleet_selector)
        
        content_layout.addStretch()
        
        scroll.setWidget(content_widget)
        layout.addWidget(scroll)
        
        return tab

    def on_code_tarif_changed(self, code):
        """Charge les catégories liées au code tarif"""
        self.combo_cat.clear()
        self.combo_cat.addItem("", "")

        if code and self.selected_cie_id:
            self.load_tarif_categories_by_code_async(code)

    def _create_technical_tab(self):
        """Crée l'onglet des caractéristiques techniques avec ScrollArea"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # ScrollArea pour tout le contenu
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                border: none;
                background: #f1f2f6;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #cbd5e0;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #3498db;
            }
        """)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(20)
        content_layout.setContentsMargins(25, 25, 25, 25)
        
        field_style = """
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
                border: 2px solid #e2e8f0;
                border-radius: 12px;
                padding: 10px 14px;
                background-color: white;
                font-size: 13px;
                color: #2d3748;
                font-family: 'Segoe UI';
            }
            QLineEdit:focus, QComboBox:focus {
                border-color: #3498db;
                background-color: #f0f9ff;
            }
            QLabel {
                color: #4a5568;
                font-weight: 600;
                font-size: 12px;
                margin-bottom: 4px;
            }
        """
        
        group_style = """
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                border: 2px solid #e2e8f0;
                border-radius: 16px;
                margin-top: 12px;
                padding-top: 12px;
                background: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 20px;
                padding: 0 12px 0 12px;
                color: #2c3e50;
            }
        """
        
        # Groupe: Caractéristiques techniques
        group_tech = QGroupBox("⚙️ Caractéristiques techniques")
        group_tech.setStyleSheet(group_style)
        
        tech_layout = QGridLayout(group_tech)
        tech_layout.setSpacing(15)
        tech_layout.setContentsMargins(25, 25, 25, 25)
        
        # Puissance fiscale
        tech_layout.addWidget(self._create_label("⚡", "Puissance fiscale (CV) *"), 0, 0)
        self.usage_input = QLineEdit()
        self.usage_input.setPlaceholderText("Ex: 7")
        self.usage_input.setStyleSheet(field_style)
        self.usage_input.textChanged.connect(self.on_power_changed)
        tech_layout.addWidget(self.usage_input, 1, 0)
        
        # Nombre de places
        tech_layout.addWidget(self._create_label("👥", "Nombre de places *"), 0, 1)
        self.places_input = QLineEdit()
        self.places_input.setPlaceholderText("5")
        self.places_input.setStyleSheet(field_style)
        tech_layout.addWidget(self.places_input, 1, 1)
        
        # Cylindrée
        tech_layout.addWidget(self._create_label("🔧", "Cylindrée (cm³)"), 2, 0)
        self.cylindree_input = QLineEdit()
        self.cylindree_input.setPlaceholderText("Ex: 1600")
        self.cylindree_input.setStyleSheet(field_style)
        tech_layout.addWidget(self.cylindree_input, 3, 0)
        
        # PTAC
        tech_layout.addWidget(self._create_label("📊", "PTAC (kg)"), 2, 1)
        self.ptac_input = QLineEdit()
        self.ptac_input.setPlaceholderText("Poids total autorisé en charge")
        self.ptac_input.setStyleSheet(field_style)
        tech_layout.addWidget(self.ptac_input, 3, 1)
        
        # Charge utile
        tech_layout.addWidget(self._create_label("📦", "Charge utile (kg)"), 4, 0)
        self.charge_utile_input = QLineEdit()
        self.charge_utile_input.setPlaceholderText("Capacité de charge")
        self.charge_utile_input.setStyleSheet(field_style)
        tech_layout.addWidget(self.charge_utile_input, 5, 0)
        
        content_layout.addWidget(group_tech)
        
        # Groupe: Valeurs
        group_values = QGroupBox("💰 Valeurs")
        group_values.setStyleSheet(group_style)
        
        values_layout = QGridLayout(group_values)
        values_layout.setSpacing(15)
        values_layout.setContentsMargins(25, 25, 25, 25)
        
        # Valeur à neuf
        values_layout.addWidget(self._create_label("💎", "Valeur à neuf (FCFA) *"), 0, 0)
        self.val_neuf = QLineEdit()
        self.val_neuf.setPlaceholderText("0")
        self.val_neuf.setStyleSheet(field_style)
        self.val_neuf.textChanged.connect(self.refresh_all_garanties)
        values_layout.addWidget(self.val_neuf, 1, 0)
        
        # Valeur vénale
        values_layout.addWidget(self._create_label("📉", "Valeur vénale (FCFA) *"), 0, 1)
        self.val_venale = QLineEdit()
        self.val_venale.setPlaceholderText("0")
        self.val_venale.setStyleSheet(field_style)
        self.val_venale.textChanged.connect(self.refresh_all_garanties)
        values_layout.addWidget(self.val_venale, 1, 1)
        
        content_layout.addWidget(group_values)
        content_layout.addStretch()
        
        scroll.setWidget(content_widget)
        layout.addWidget(scroll)
        
        return tab

    def _load_contact_for_list(self, contact_id, list_widget):
        """Charge un contact (souscripteur) et le sélectionne dans la liste."""
        try:
            contact = self.controller.contacts.get_contact_by_id(contact_id)
            if not contact:
                return

            # Vérifier s'il est déjà dans la liste
            for i in range(list_widget.count()):
                item = list_widget.item(i)
                if item and item.data(Qt.UserRole):
                    data = item.data(Qt.UserRole)
                    if getattr(data, 'id', None) == contact.id:
                        list_widget.setCurrentItem(item)
                        return

            # Ajouter et sélectionner
            display = f"{contact.nom} {contact.prenom or ''} - {contact.telephone or ''}"
            item = QListWidgetItem(display)
            item.setData(Qt.UserRole, contact)
            list_widget.addItem(item)
            list_widget.setCurrentItem(item)

        except Exception as e:
            print(f"❌ Erreur chargement contact {contact_id}: {e}")

    def _load_insured_for_list(self, insured_id, list_widget):
        """
        Charge l'assuré.
        - Si c'est un Driver → cherche dans la table Driver.
        - Sinon → cherche dans Contact.
        """
        try:
            driver = None
            contact = None

            # Essayer Driver d'abord
            driver = self.controller.contacts.get_driver_by_id(insured_id)

            if driver:
                # Vérifier s'il est déjà dans la liste
                for i in range(list_widget.count()):
                    item = list_widget.item(i)
                    if item and item.data(Qt.UserRole):
                        data = item.data(Qt.UserRole)
                        if hasattr(data, 'id') and data.id == driver.id and \
                        type(data).__name__ == 'Driver':
                            list_widget.setCurrentItem(item)
                            return

                display = f"{driver.nom} - {driver.num_permis or ''}"
                item = QListWidgetItem(display)
                item.setData(Qt.UserRole, driver)
                list_widget.addItem(item)
                list_widget.setCurrentItem(item)
                return

            # Sinon, essayer Contact
            contact = self.controller.contacts.get_contact_by_id(insured_id)
            if contact:
                for i in range(list_widget.count()):
                    item = list_widget.item(i)
                    if item and item.data(Qt.UserRole):
                        data = item.data(Qt.UserRole)
                        if getattr(data, 'id', None) == contact.id and \
                        type(data).__name__ == 'Contact':
                            list_widget.setCurrentItem(item)
                            return

                display = f"{contact.nom} {contact.prenom or ''} - {contact.telephone or ''}"
                item = QListWidgetItem(display)
                item.setData(Qt.UserRole, contact)
                list_widget.addItem(item)
                list_widget.setCurrentItem(item)

        except Exception as e:
            print(f"❌ Erreur chargement assuré {insured_id}: {e}")

    def handle_garantie_click(self, key, state):
        """
        Active/désactive une garantie.

        Règles :
        - Le Taux est TOUJOURS éditable tant que la garantie est active.
        - Le montant brut IPT est TOUJOURS éditable (input visible).
        - Les autres montants bruts sont calculés (label visible).
        """
        is_checked = (state == Qt.CheckState.Checked.value or state == 2)

        garantie = self.garanties_widgets.get(key)
        if not garantie:
            return

        # container    = garantie['montant_brut_container']
        label        = garantie['montant_brut_label']
        input_w      = garantie['montant_brut_input']
        taux_input   = garantie['taux']
        montant_taux = garantie['montant_taux']
        montant_net  = garantie['montant_net']

        if not is_checked:
            # container.setVisible(False)
            taux_input.setVisible(False)
            montant_taux.setVisible(False)
            montant_net.setVisible(False)
            label.setText("0 FCFA")
            input_w.setText("0")
            montant_taux.setText("0 FCFA")
            montant_net.setText("0 FCFA")
            taux_input.setText("")
            self.calculate_total_premium()
            return

        # ── Activation ──
        # container.setVisible(True)
        taux_input.setVisible(True)
        montant_taux.setVisible(True)
        montant_net.setVisible(True)

        # Taux : TOUJOURS éditable
        taux_input.setReadOnly(False)
        taux_input.setEnabled(True)
        taux_input.setStyleSheet("""
            QLineEdit {
                border: 2px solid #3498db;
                border-radius: 8px;
                padding: 6px 10px;
                font-size: 12px;
                max-width: 80px;
                background-color: #f0f9ff;
            }
            QLineEdit:focus {
                border-color: #2563eb;
                background-color: #ffffff;
            }
        """)
        try:
            taux_input.textChanged.disconnect()
        except (TypeError, RuntimeError):
            pass
        taux_input.textChanged.connect(lambda text, k=key: self.update_net_amount(k))

        # Montant brut : IPT = input, autres = label
        if key == 'ipt':
            label.hide()
            input_w.show()

            try:
                input_w.textChanged.disconnect()
            except (TypeError, RuntimeError):
                pass
            try:
                input_w.editingFinished.disconnect()
            except (TypeError, RuntimeError):
                pass
            input_w.textChanged.connect(
                lambda text, k=key: self._on_ipt_brut_changed(k, text)
            )
            input_w.editingFinished.connect(
                lambda k=key, w=input_w: self._format_brut_on_finish(k, w)
            )
        else:
            input_w.hide()
            label.show()

        self.update_garantie_price(key, state)
    
    def calculate_total_premium(self):
        """
        Calcule le total des primes (brut, net, réduction)
        """
        try:
            total_brut = 0
            total_net = 0
            total_reduction = 0
            
            for key, garantie in self.garanties_widgets.items():
                if garantie['checkbox'].isChecked():
                    if key == 'ipt':
                        brut_text = garantie['montant_brut_input'].text() or "0"
                    else:
                        brut_text = garantie['montant_brut_label'].text() or "0 FCFA"
                    brut_text = brut_text.replace(" FCFA", "").replace(" ", "").replace(",", ".")
                    montant_brut = float(brut_text) if brut_text else 0
                    total_brut += montant_brut
                    
                    # Net
                    net_text = garantie['montant_net'].text()
                    net_text = net_text.replace(" FCFA", "").replace(" ", "").replace(",", ".")
                    montant_net = float(net_text) if net_text else 0
                    total_net += montant_net
                    
                    # Réduction
                    red_text = garantie['montant_taux'].text()
                    red_text = red_text.replace(" FCFA", "").replace(" ", "").replace(",", ".")
                    montant_red = float(red_text) if red_text else 0
                    total_reduction += montant_red
            
            # Mettre à jour les champs de récapitulatif
            self.prime_brute.setText(f"{total_brut:,.0f}".replace(",", " "))
            self.prime_nette.setText(f"{total_net:,.0f}".replace(",", " "))
            self.reduction.setText(f"{total_reduction:,.0f}".replace(",", " "))
            
            # Recalculer la TVA et le PTTC
            self.calculate_tva()
            self.calculate_pttc()
            
        except Exception as e:
            print(f"Erreur lors du calcul du total: {e}")

    # def calculate_garantie_amount(self, key, prorata):
    #     """
    #     Calcule le montant brut d'une garantie
        
    #     Args:
    #         key: Identifiant de la garantie
    #         prorata: Facteur de prorata
        
    #     Returns:
    #         float: Montant brut calculé
    #     """
    #     v_venale = self.get_float_value(self.val_venale)
    #     v_neuf = self.get_float_value(self.val_neuf)
        
    #     if key == "rc":
    #         return self.calculate_rc_brut() * prorata
    #     elif key == "dr":
    #         return (self.calculate_rc_brut() * prorata ) * 0.03 * prorata
    #     elif key == "vol":
    #         return v_venale * 0.02 * prorata
    #     elif key == "vb":
    #         return v_venale * 0.02 * prorata
    #     elif key == "in":
    #         return v_venale * 0.025 * prorata
    #     elif key == "bris":
    #         return v_neuf * 0.005 * prorata
    #     elif key == "ar":
    #         return v_venale * 0.75 * 0.03 * prorata
    #     elif key == "dta":
    #         return v_neuf * 0.05 * prorata
    #     elif key == "ipt":
    #         places = int(self.places_input.text()) if self.places_input.text().isdigit() else 5
    #         if places <= 5:
    #             return 7500 * prorata
    #         else:
    #             return (7500 * places / 5) * prorata
    #     return 0

    def calculate_garantie_amount(self, key, prorata):
        """
        Calcule le montant brut d'une garantie.

        Règles (interprétation A) :
        - RC et IPT : pas de taux compagnie → calcul par défaut, prorata appliqué
        - Les 7 autres garanties : si la compagnie a un taux red_<key> > 0,
            il REMPLACE le coefficient par défaut.
            Sinon, on garde le coefficient codé en dur.

        Le prorata est TOUJOURS appliqué.

        Args:
            key: 'rc', 'dr', 'vol', 'vb', 'in', 'bris', 'ar', 'dta', 'ipt'
            prorata: Facteur de prorata (0..1)

        Returns:
            float: Montant brut calculé
        """
        v_venale = self.get_float_value(self.val_venale)
        v_neuf = self.get_float_value(self.val_neuf)

        # Taux de réduction de la compagnie (0 si absent → fallback sur défaut)
        taux_cie = float(self._compagnie_reductions.get(key, 0) or 0)
        # Coefficient exprimé en fraction (ex: 2% → 0.02)
        coeff_cie = (taux_cie / 100.0) if taux_cie > 0 else None

        # ---- RC : pas de taux compagnie ----
        if key == "rc":
            return self.calculate_rc_brut() * prorata

        # ---- DR : coefficient compagnie ou défaut 3 % de la RC ----
        elif key == "dr":
            coeff = coeff_cie if coeff_cie is not None else 0.03
            return (self.calculate_rc_brut() * prorata) * coeff * prorata

        # ---- VOL : coefficient compagnie ou défaut 2 % de la valeur vénale ----
        elif key == "vol":
            coeff = coeff_cie if coeff_cie is not None else 0.02
            return v_venale * coeff * prorata

        # ---- VB : coefficient compagnie ou défaut 2 % de la valeur vénale ----
        elif key == "vb":
            coeff = coeff_cie if coeff_cie is not None else 0.02
            return v_venale * coeff * prorata

        # ---- IN : coefficient compagnie ou défaut 2,5 % de la valeur vénale ----
        elif key == "in":
            coeff = coeff_cie if coeff_cie is not None else 0.025
            return v_venale * coeff * prorata

        # ---- BRIS : coefficient compagnie ou défaut 0,5 % de la valeur à neuf ----
        elif key == "bris":
            coeff = coeff_cie if coeff_cie is not None else 0.005
            return v_neuf * coeff * prorata

        # ---- AR : 75 % de la valeur vénale × coefficient (compagnie ou défaut 3 %) ----
        elif key == "ar":
            base = v_venale * 0.75
            coeff = coeff_cie if coeff_cie is not None else 0.03
            return base * coeff * prorata

        # ---- DTA : coefficient compagnie ou défaut 5 % de la valeur à neuf ----
        elif key == "dta":
            coeff = coeff_cie if coeff_cie is not None else 0.05
            return v_neuf * coeff * prorata

        # ---- IPT : pas de taux compagnie → forfait par place ----
        elif key == "ipt":
            places = int(self.places_input.text()) if self.places_input.text().isdigit() else 5
            if places <= 5:
                return 7500 * prorata
            else:
                return (7500 * places / 5) * prorata

        return 0

    def _create_guarantees_tab(self):
        """Crée l'onglet Garanties selon le design exact de la capture"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # ScrollArea pour le contenu
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: #f8fafc;
            }
            QScrollBar:vertical {
                border: none;
                background: #f1f5f9;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #cbd5e1;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #94a3b8;
            }
        """)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(16)
        content_layout.setContentsMargins(24, 24, 24, 24)
        
        # =====================================================================
        # CARTE 1 : PARAMÈTRES DE LA GARANTIE (Dates & Durée)
        # =====================================================================
        card_dates = QFrame()
        card_dates.setStyleSheet("""
            QFrame {
                background: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
            }
            QLabel {
                border: none;
                background: transparent;
            }
        """)
        dates_layout = QGridLayout(card_dates)
        dates_layout.setContentsMargins(20, 20, 20, 20)
        dates_layout.setHorizontalSpacing(20)
        dates_layout.setVerticalSpacing(12)
        
        # Ligne 0 : Date de début
        lbl_date_debut = QLabel("Date de début de garantie")
        lbl_date_debut.setStyleSheet("color: #0f172a; font-size: 13px; font-weight: 600;")
        dates_layout.addWidget(lbl_date_debut, 0, 0, 1, 2)
        
        self.date_debut = QDateEdit()
        self.date_debut.setDisplayFormat("dd/MM/yyyy")
        self.date_debut.setCalendarPopup(True)
        self.date_debut.setDate(QDate.currentDate())
        self.date_debut.setStyleSheet("""
            QDateEdit {
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 14px;
                font-weight: 600;
                background: #ffffff;
                color: #1e293b;
                min-width: 150px;
            }
        """)
        dates_layout.addWidget(self.date_debut, 1, 0, 1, 2)
        
        # Ligne 2 : Durée de la garantie (Titre)
        lbl_duree = QLabel("Durée de la garantie")
        lbl_duree.setStyleSheet("color: #0f172a; font-size: 13px; font-weight: 600; margin-top: 8px;")
        dates_layout.addWidget(lbl_duree, 2, 0, 1, 2)
        
        # Ligne 3 : Preset
        lbl_preset = QLabel("Preset :")
        lbl_preset.setStyleSheet("color: #0f172a; font-size: 13px;")
        dates_layout.addWidget(lbl_preset, 3, 0)
        
        self.preset_combo = QComboBox()
        self.preset_combo.addItems(["Personnalisé", "3 mois", "6 mois", "12 mois", "24 mois", "36 mois"])
        self.preset_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 13px;
                background: #ffffff;
                color: #1e293b;
            }
            QComboBox::drop-down { border: none; }
        """)
        dates_layout.addWidget(self.preset_combo, 3, 1)
        
        # Ligne 4 : Nombre de mois
        lbl_mois = QLabel("Nombre de mois :")
        lbl_mois.setStyleSheet("color: #0f172a; font-size: 13px;")
        dates_layout.addWidget(lbl_mois, 4, 0)
        
        self.mois_spin = QSpinBox()
        self.mois_spin.setRange(1, 120)
        self.mois_spin.setValue(12)
        self.mois_spin.setSuffix(" mois")
        self.mois_spin.setStyleSheet("""
            QSpinBox {
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 13px;
                background: #ffffff;
                color: #1e293b;
            }
        """)
        dates_layout.addWidget(self.mois_spin, 4, 1)
        
        # Ajustement des proportions
        dates_layout.setColumnStretch(0, 0)
        dates_layout.setColumnStretch(1, 1)
        
        content_layout.addWidget(card_dates)
        
        # =====================================================================
        # CARTE 2 : RÉSULTATS DU CALCUL (Jours & Date Fin)
        # =====================================================================
        res_layout = QHBoxLayout()
        res_layout.setSpacing(16)
        
        # Box Jours
        box_jours = QFrame()
        box_jours.setStyleSheet("""
            QFrame {
                background: #e0f2fe;
                border: 1px solid #bae6fd;
                border-radius: 12px;
            }
            QLabel { border: none; background: transparent; }
        """)
        layout_jours = QVBoxLayout(box_jours)
        layout_jours.setContentsMargins(16, 12, 16, 12)
        layout_jours.setSpacing(4)
        
        lbl_jours_title = QLabel("NOMBRE DE JOURS")
        lbl_jours_title.setStyleSheet("color: #0369a1; font-size: 11px; font-weight: 600; letter-spacing: 0.5px;")
        self.nbr_jour = QLabel("365 jours")
        self.nbr_jour.setStyleSheet("color: #0284c7; font-size: 20px; font-weight: 700;")
        
        layout_jours.addWidget(lbl_jours_title)
        layout_jours.addWidget(self.nbr_jour)
        res_layout.addWidget(box_jours, 1)
        
        # Box Date Fin
        box_fin = QFrame()
        box_fin.setStyleSheet("""
            QFrame {
                background: #e0f2fe;
                border: 1px solid #bae6fd;
                border-radius: 12px;
            }
            QLabel { border: none; background: transparent; }
        """)
        layout_fin = QVBoxLayout(box_fin)
        layout_fin.setContentsMargins(16, 12, 16, 12)
        layout_fin.setSpacing(4)
        
        lbl_fin_title = QLabel("DATE DE FIN")
        lbl_fin_title.setStyleSheet("color: #0369a1; font-size: 11px; font-weight: 600; letter-spacing: 0.5px;")
        self.date_fin = QLabel("18/11/2027")
        self.date_fin.setStyleSheet("color: #0284c7; font-size: 20px; font-weight: 700;")
        
        layout_fin.addWidget(lbl_fin_title)
        layout_fin.addWidget(self.date_fin)
        res_layout.addWidget(box_fin, 1)
        
        content_layout.addLayout(res_layout)

        # =====================================================================
        # CARTE 3 : TARIFICATION (Code Tarif, Libellé, Catégorie, Code Assuré)
        # =====================================================================
        card_tarif = QFrame()
        card_tarif.setStyleSheet("""
            QFrame {
                background: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
            }
            QLabel { border: none; background: transparent; }
        """)
        tarif_layout = QGridLayout(card_tarif)
        tarif_layout.setContentsMargins(20, 20, 20, 20)
        tarif_layout.setHorizontalSpacing(20)
        tarif_layout.setVerticalSpacing(12)
        
        field_style = """
            QComboBox, QLineEdit {
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 13px;
                background: #ffffff;
                color: #1e293b;
            }
        """
        
        # Ligne 0
        lbl_code_tarif = QLabel("📄 Code Tarif")
        lbl_code_tarif.setStyleSheet("color: #334155; font-size: 13px; font-weight: 600;")
        tarif_layout.addWidget(lbl_code_tarif, 0, 0)
        
        lbl_libele = QLabel("📝 Libellé Tarif")
        lbl_libele.setStyleSheet("color: #334155; font-size: 13px; font-weight: 600;")
        tarif_layout.addWidget(lbl_libele, 0, 1)
        
        # Ligne 1
        self.code_tarif = QComboBox()
        self.code_tarif.setStyleSheet(field_style)
        self.code_tarif.currentTextChanged.connect(self.on_code_tarif_changed)
        tarif_layout.addWidget(self.code_tarif, 1, 0)
        
        self.combo_fleet = QComboBox()
        self.combo_fleet.setStyleSheet(field_style)
        tarif_layout.addWidget(self.combo_fleet, 1, 1)
        
        # Ligne 2
        lbl_cat = QLabel("🏷️ Catégorie <span style='color:#ef4444;'>*</span>")
        lbl_cat.setStyleSheet("color: #334155; font-size: 13px; font-weight: 600;")
        tarif_layout.addWidget(lbl_cat, 2, 0)
        
        lbl_assure = QLabel("🔍 Code Assuré")
        lbl_assure.setStyleSheet("color: #334155; font-size: 13px; font-weight: 600;")
        tarif_layout.addWidget(lbl_assure, 2, 1)
        
        # Ligne 3
        self.combo_cat = QComboBox()
        self.combo_cat.setStyleSheet(field_style)
        self.combo_cat.addItem("", "")
        self.combo_cat.currentTextChanged.connect(self.on_category_changed)
        tarif_layout.addWidget(self.combo_cat, 3, 0)
        
        self.code_assure = QLineEdit()
        self.code_assure.setPlaceholderText("Code interne de l'assuré")
        self.code_assure.setStyleSheet(field_style)
        tarif_layout.addWidget(self.code_assure, 3, 1)
        
        content_layout.addWidget(card_tarif)

        # =====================================================================
        # CARTE 4 : TABLEAU DES GARANTIES
        # =====================================================================
        card_garanties = QFrame()
        card_garanties.setStyleSheet("""
            QFrame {
                background: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
            }
            QLabel { border: none; background: transparent; }
        """)
        garanties_layout = QVBoxLayout(card_garanties)
        garanties_layout.setContentsMargins(20, 20, 20, 20)
        garanties_layout.setSpacing(16)
        
        # Titre
        title_layout = QHBoxLayout()
        icon_shield = QLabel("🛡️")
        icon_shield.setStyleSheet("font-size: 18px; color: #1e293b;")
        lbl_title = QLabel("Garanties_Cotisations")
        lbl_title.setStyleSheet("color: #0f172a; font-size: 16px; font-weight: 700;")
        title_layout.addWidget(icon_shield)
        title_layout.addWidget(lbl_title)
        title_layout.addStretch()
        garanties_layout.addLayout(title_layout)
        
        # En-têtes
        header_layout = QGridLayout()
        header_layout.setContentsMargins(10, 0, 10, 10)
        header_layout.setHorizontalSpacing(10)
        
        headers = [
            ("GARANTIE", 0, 1), ("CODE", 1, 1), ("MONTANT BRUT", 2, 1),
            ("TAUX %", 3, 1), ("RÉDUCTION", 4, 1), ("MONTANT NET", 5, 1)
        ]
        
        for text, col, stretch in headers:
            lbl = QLabel(text)
            lbl.setStyleSheet("color: #64748b; font-size: 11px; font-weight: 700; letter-spacing: 0.5px;")
            if col >= 2:
                lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            else:
                lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            header_layout.addWidget(lbl, 0, col)
            header_layout.setColumnStretch(col, stretch)
            
        garanties_layout.addLayout(header_layout)
        
        # Séparateur
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background: #e2e8f0;")
        garanties_layout.addWidget(sep)

        # Lignes des garanties
        self.garanties_widgets = {}
        garanties_def = [
            ('rc', 'Responsabilité Civile', 'RC'),
            ('dr', 'Défense Recours', 'DR'),
            ('vol', 'Vol/Vol partie', 'VOL'),
            ('vb', 'Vol/Braquage', 'VB'),
            ('in', 'Incendie', 'INC'),
            ('bris', 'Bris de Glace', 'BG'),
            ('ar', 'Assistance Réparation', 'AR'),
            ('dta', 'Dommages', 'DTA'),
            ('ipt', 'Indiv. Personnes Transportées', 'IPT'),
        ]

        for idx, (key, nom, code) in enumerate(garanties_def):
            row_frame = QFrame()
            # Style zébré subtil
            bg_color = "#ffffff" if idx % 2 == 0 else "#f8fafc"
            row_frame.setStyleSheet(f"QFrame {{ background: {bg_color}; border: none; border-bottom: 1px solid #f1f5f9; }}")
            
            row_layout = QGridLayout(row_frame)
            row_layout.setContentsMargins(10, 8, 10, 8)
            row_layout.setHorizontalSpacing(10)
            
            # 0: Checkbox
            chk = QCheckBox()
            chk.setChecked(False)
            chk.setStyleSheet("""
                QCheckBox::indicator {
                    width: 20px; height: 20px;
                    border-radius: 4px;
                    border: 1px solid #cbd5e1;
                    background: #ffffff;
                }
                QCheckBox::indicator:checked {
                    background: #2563eb;
                    border: 1px solid #2563eb;
                    image: url(data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIzIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwb2x5bGluZSBwb2ludHM9IjIwIDYgOSAxNyA0IDEyIj48L3BvbHlsaW5lPjwvc3ZnPg==);
                }
            """)
            chk.stateChanged.connect(lambda state, k=key: self.update_garantie_price(k, state))
            row_layout.addWidget(chk, 0, 0)
            
            # 1: Nom
            lbl_nom = QLabel(nom)
            lbl_nom.setStyleSheet("color: #1e293b; font-size: 13px;")
            row_layout.addWidget(lbl_nom, 0, 1)
            
            # 2: Code
            lbl_code = QLabel(code)
            lbl_code.setStyleSheet("color: #475569; font-size: 13px;")
            row_layout.addWidget(lbl_code, 0, 2)
            
            # 3: Montant Brut
            if key == 'ipt':
                montant_brut_widget = QLineEdit()
                montant_brut_widget.setPlaceholderText("0")
                montant_brut_widget.setStyleSheet("""
                    QLineEdit {
                        border: 1px solid #cbd5e1; border-radius: 4px;
                        padding: 4px 8px; font-size: 13px; color: #16a34a;
                    }
                """)
                montant_brut_label = QLabel("")
                row_layout.addWidget(montant_brut_widget, 0, 3)
            else:
                montant_brut_label = QLabel("-")
                montant_brut_label.setStyleSheet("color: #16a34a; font-size: 13px; font-weight: 600;")
                montant_brut_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                montant_brut_widget = None
                row_layout.addWidget(montant_brut_label, 0, 3)
            
            # 4: Taux
            taux_input = QLineEdit("0")
            taux_input.setAlignment(Qt.AlignCenter)
            taux_input.setFixedWidth(60)
            taux_input.setStyleSheet("""
                QLineEdit {
                    border: 1px solid #cbd5e1; border-radius: 6px;
                    padding: 4px; font-size: 13px; background: #ffffff;
                }
            """)
            taux_input.textChanged.connect(lambda text, k=key: self.update_net_amount(k))
            row_layout.addWidget(taux_input, 0, 4)
            
            # 5: Réduction
            lbl_reduction = QLabel("-")
            lbl_reduction.setStyleSheet("color: #d97706; font-size: 13px; font-weight: 600;")
            lbl_reduction.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            row_layout.addWidget(lbl_reduction, 0, 5)
            
            # 6: Net
            lbl_net = QLabel("-")
            lbl_net.setStyleSheet("color: #1d4ed8; font-size: 13px; font-weight: 600;")
            lbl_net.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            row_layout.addWidget(lbl_net, 0, 6)
            
            # Stretch
            row_layout.setColumnStretch(1, 3) # Nom
            row_layout.setColumnStretch(2, 1) # Code
            row_layout.setColumnStretch(3, 2) # Brut
            row_layout.setColumnStretch(4, 1) # Taux
            row_layout.setColumnStretch(5, 2) # Réduction
            row_layout.setColumnStretch(6, 2) # Net
            
            garanties_layout.addWidget(row_frame)
            
            self.garanties_widgets[key] = {
                'checkbox': chk,
                'montant_brut_label': montant_brut_label,
                'montant_brut_input': montant_brut_widget,
                'taux': taux_input,
                'montant_taux': lbl_reduction,
                'montant_net': lbl_net,
            }

        content_layout.addWidget(card_garanties)
        content_layout.addStretch()
        
        scroll.setWidget(content_widget)
        layout.addWidget(scroll)
        
        return tab

    def get_int_value(self, widget):
        """Récupère une valeur int d'un widget"""
        try:
            if not widget or not widget.text():
                return 0
            return int(widget.text())
        except:
            return 0
    
    def get_float_value(self, widget):
        """Récupère une valeur float d'un widget"""
        try:
            if not widget or not widget.text():
                return 0.0
            txt = widget.text().strip().replace(" ", "").replace(",", ".")
            return float(txt) if txt else 0.0
        except:
            return 0.0

    def _on_garantie_dates_changed(self, date_debut: QDate,
                                date_fin: QDate, nb_jours: int):
        """
        Slot appelé à chaque recalcul des dates dans GarantieDateSection.
        Source de vérité : self.garantie_date_section.
        """
        # 1) Stockage interne (attributs, PAS self.get_form_data qui est une méthode)
        self._garantie_date_debut = date_debut
        self._garantie_date_fin   = date_fin
        self._garantie_nb_jours   = nb_jours
        self._garantie_nb_mois    = self.garantie_date_section.get_nb_mois()

        # 2) Synchronisation des anciens widgets (sans re-déclencher leurs signaux)
        if hasattr(self, 'date_debut'):
            self.date_debut.blockSignals(True)
            self.date_debut.setDate(date_debut)
            self.date_debut.blockSignals(False)

        if hasattr(self, 'date_fin'):
            self.date_fin.blockSignals(True)
            self.date_fin.setDate(date_fin)
            self.date_fin.blockSignals(False)

        if hasattr(self, 'nbr_jour'):
            self.nbr_jour.setText(str(nb_jours))

        # 3) Recalculs (une seule fois)
        self.calculate_prorata()
        self.refresh_all_garanties()

        # 4) Marquer la section complétée
        if nb_jours > 0 and hasattr(self, 'section_index_garanties'):
            self.slide_menu.mark_section_completed(
                self.section_index_garanties, True
            )

    def calculate_rc_brut(self):
        """Calcule le montant brut de la RC"""
        try:
            if not self.selected_cie_id:
                return 0
                
            # Récupérer les paramètres
            code_tarif = self.code_tarif.currentText().strip() if hasattr(self.code_tarif, 'currentText') else ""
            categorie = self.combo_cat.currentText().strip()
            avec_remorque = self.check_remorque.isChecked()
            zone = self.combo_zone.currentText()
            energie = self.combo_energie.currentText()
            cv = self.get_int_value(self.usage_input)
            
            # Appeler la méthode du contrôleur
            res_rc = self.controller.vehicles.get_rc_premium_from_matrix(
                cie_id=self.selected_cie_id,
                zone_saisie=zone,
                categorie=categorie,
                energie=energie,
                cv_saisi=cv,
                avec_remorque=avec_remorque,
                code_tarif=code_tarif if code_tarif else None
            )
            
            # Récupérer le montant
            montant_rc = res_rc.get('rc', 0.0)
            
            # Mettre à jour le libellé et la catégorie si nécessaire
            libelle = res_rc.get('libelle', '')
            categorie_retournee = res_rc.get('categorie', '')
            
            if libelle and self.combo_fleet.currentText() != libelle:
                self.combo_fleet.setCurrentText(libelle)
            
            if categorie_retournee and self.combo_cat.currentText() != categorie_retournee:
                self.combo_cat.setCurrentText(categorie_retournee)
            
            return montant_rc
            
        except Exception as e:
            print(f"Erreur lors du calcul RC : {e}")
            return 0

    def _cv_to_intervalle(self, cv: int) -> str:
        """Convertit une puissance fiscale en intervalle de clé de table."""
        if cv <= 2:
            return "1-2"
        if cv <= 4:
            return "3-4"
        if cv <= 6:
            return "5-6"
        if cv <= 8:
            return "7-8"
        if cv <= 10:
            return "9-10"
        if cv <= 16:
            return "11-16"
        return "17+"

    def _cylindree_to_intervalle(self, cc: int) -> str:
        """Convertit une cylindrée en intervalle de clé pour les 2/3 roues."""
        if cc < 50:
            return "<50"
        if cc <= 125:
            return "51-125"
        if cc <= 175:
            return "126-175"
        if cc <= 250:
            return "176-250"
        if cc <= 350:
            return "251-350"
        if cc <= 500:
            return "351-500"
        if cc <= 625:
            return "501-625"
        return ">625"
   
    def _create_financial_tab(self):
        """Crée l'onglet financier avec ScrollArea"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # ScrollArea pour tout le contenu
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                border: none;
                background: #f1f2f6;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #cbd5e0;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #3498db;
            }
        """)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(20)
        content_layout.setContentsMargins(25, 25, 25, 25)
        
        group_style = """
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                border: 2px solid #e2e8f0;
                border-radius: 16px;
                margin-top: 12px;
                padding-top: 12px;
                background: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 20px;
                padding: 0 12px 0 12px;
                color: #2c3e50;
            }
        """
        
        field_style = """
            QLineEdit, QComboBox {
                border: 2px solid #e2e8f0;
                border-radius: 12px;
                padding: 10px 14px;
                background-color: white;
                font-size: 13px;
                color: #2d3748;
                font-family: 'Segoe UI';
            }
            QLineEdit:focus, QComboBox:focus {
                border-color: #3498db;
                background-color: #f0f9ff;
            }
            QLabel {
                color: #4a5568;
                font-weight: 600;
                font-size: 12px;
                margin-bottom: 4px;
            }
        """
        
        # Styles spécifiques
        style_primary = """
            QLineEdit {
                background-color: #eff6ff;
                color: #1e40af;
                font-weight: bold;
                border: 2px solid #bfdbfe;
                border-radius: 12px;
                padding: 12px;
                font-size: 16px;
            }
        """
        
        style_success = """
            QLineEdit {
                background-color: #f0fdf4;
                color: #166534;
                font-weight: bold;
                border: 2px solid #bbf7d0;
                border-radius: 12px;
                padding: 12px;
                font-size: 18px;
            }
        """
        
        style_warning = """
            QLineEdit {
                background-color: #fffbeb;
                color: #b45309;
                font-weight: bold;
                border: 2px solid #fde68a;
                border-radius: 12px;
                padding: 12px;
                font-size: 14px;
            }
        """
        
        # Groupe: Récapitulatif
        group_recap = QGroupBox("🧮 Récapitulatif financier")
        group_recap.setStyleSheet(group_style)
        
        recap_layout = QGridLayout(group_recap)
        recap_layout.setSpacing(15)
        recap_layout.setContentsMargins(25, 25, 25, 25)
        
        # Prime brute
        recap_layout.addWidget(self._create_label("📊", "Prime brute (FCFA)"), 0, 0)
        self.prime_brute = QLineEdit("0")
        self.prime_brute.setReadOnly(True)
        self.prime_brute.setStyleSheet(style_primary)
        self.prime_brute.setAlignment(Qt.AlignRight)
        recap_layout.addWidget(self.prime_brute, 1, 0)
        
        # Réduction
        recap_layout.addWidget(self._create_label("📉", "Réduction (FCFA)"), 0, 1)
        self.reduction = QLineEdit("0")
        self.reduction.setReadOnly(True)
        self.reduction.setStyleSheet(style_warning)
        self.reduction.setAlignment(Qt.AlignRight)
        recap_layout.addWidget(self.reduction, 1, 1)
        
        # Prime nette
        recap_layout.addWidget(self._create_label("✅", "Prime nette (FCFA)"), 0, 2)
        self.prime_nette = QLineEdit("0")
        self.prime_nette.setReadOnly(True)
        self.prime_nette.setStyleSheet(style_success)
        self.prime_nette.setAlignment(Qt.AlignRight)
        recap_layout.addWidget(self.prime_nette, 1, 2)
        
        # Séparateur
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("background: #e2e8f0; margin: 10px 0;")
        recap_layout.addWidget(sep, 2, 0, 1, 3)
        
        # Taxe et accessoires
        recap_layout.addWidget(self._create_label("📋", "Accessoires (FCFA)"), 3, 0)
        self.accessoire = QLineEdit("0")
        self.accessoire.setStyleSheet(field_style)
        self.accessoire.setAlignment(Qt.AlignRight)
        self.accessoire.textChanged.connect(self.calculate_tva)
        self.accessoire.textChanged.connect(self.calculate_pttc)
        recap_layout.addWidget(self.accessoire, 4, 0)
        
        recap_layout.addWidget(self._create_label("📋", "Fichier ASAC (FCFA)"), 3, 1)
        self.asac = QLineEdit("0")
        self.asac.setStyleSheet(field_style)
        self.asac.setAlignment(Qt.AlignRight)
        self.asac.textChanged.connect(self.calculate_tva)
        self.asac.textChanged.connect(self.calculate_pttc)
        recap_layout.addWidget(self.asac, 4, 1)
        
        recap_layout.addWidget(self._create_label("📋", "TVA (19.25%)"), 3, 2)
        self.tva = QLineEdit("0")
        self.tva.setReadOnly(True)
        self.tva.setStyleSheet(field_style)
        self.tva.setAlignment(Qt.AlignRight)
        recap_layout.addWidget(self.tva, 4, 2)
        
        # Séparateur
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.HLine)
        sep2.setStyleSheet("background: #e2e8f0; margin: 10px 0;")
        recap_layout.addWidget(sep2, 5, 0, 1, 3)
        
        # ============================================================
        # NOUVEAU : Exonéré de DTA
        # ============================================================
        recap_layout.addWidget(self._create_label("🛡️", "Appliquer la DTA"), 6, 0)
        self.check_exonere_dta = QCheckBox("Appliquer la DTA")
        self.check_exonere_dta.setStyleSheet("""
            QCheckBox {
                font-size: 13px;
                font-weight: 600;
                color: #4a5568;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #cbd5e0;
            }
            QCheckBox::indicator:checked {
                background-color: #3498db;
                border-color: #3498db;
            }
        """)
        self.check_exonere_dta.stateChanged.connect(self.on_exonere_dta_changed)
        recap_layout.addWidget(self.check_exonere_dta, 7, 0)
        
        # Vignette (ComboBox)
        recap_layout.addWidget(self._create_label("🏷️", "Vignette"), 6, 1)
        self.vignette = QComboBox()
        self.vignette.setStyleSheet(field_style)
        self.vignette.setEditable(False)
        self.vignette.addItems(["0", "30000", "50000", "75000", "200000"])
        self.vignette.setCurrentIndex(0)
        self.vignette.setVisible(False)  # Caché par défaut
        self.vignette.currentTextChanged.connect(self.calculate_pttc)
        recap_layout.addWidget(self.vignette, 7, 1)
        
        # Carte Rose
        recap_layout.addWidget(self._create_label("📋", "Carte Rose (FCFA)"), 6, 2)
        self.carte_rose = QLineEdit("0")
        self.carte_rose.setStyleSheet(field_style)
        self.carte_rose.setAlignment(Qt.AlignRight)
        self.carte_rose.textChanged.connect(self.calculate_pttc)
        recap_layout.addWidget(self.carte_rose, 7, 2)
        
        # Séparateur
        sep3 = QFrame()
        sep3.setFrameShape(QFrame.HLine)
        sep3.setStyleSheet("background: #e2e8f0; margin: 10px 0;")
        recap_layout.addWidget(sep3, 8, 0, 1, 3)
        
        # PTTC
        recap_layout.addWidget(self._create_label("💰", "PTTC (FCFA)"), 9, 0)
        self.pttc = QLineEdit("0")
        self.pttc.setReadOnly(True)
        self.pttc.setStyleSheet("""
            QLineEdit {
                background-color: #fef3c7;
                color: #b45309;
                font-weight: bold;
                border: 2px solid #fde68a;
                border-radius: 12px;
                padding: 12px;
                font-size: 18px;
            }
        """)
        self.pttc.setAlignment(Qt.AlignRight)
        recap_layout.addWidget(self.pttc, 10, 0, 1, 3)
        
        # # Séparateur
        # sep4 = QFrame()
        # sep4.setFrameShape(QFrame.HLine)
        # sep4.setStyleSheet("background: #e2e8f0; margin: 10px 0;")
        # recap_layout.addWidget(sep4, 11, 0, 1, 3)
        
        # # Dates
        # recap_layout.addWidget(self._create_label("📅", "Date début"), 12, 0)
        # self.date_debut = QDateEdit()
        # self.date_debut.setDisplayFormat("dd/MM/yyyy")
        # self.date_debut.setCalendarPopup(True)
        # self.date_debut.setDate(QDate.currentDate())
        # self.date_debut.setStyleSheet(field_style)
        # self.date_debut.dateChanged.connect(self.on_date_changed)
        # recap_layout.addWidget(self.date_debut, 13, 0)
        
        # recap_layout.addWidget(self._create_label("📅", "Date fin"), 12, 1)
        # self.date_fin = QDateEdit()
        # self.date_fin.setDisplayFormat("dd/MM/yyyy")
        # self.date_fin.setCalendarPopup(True)
        # self.date_fin.setDate(QDate.currentDate().addYears(1))
        # self.date_fin.setStyleSheet(field_style)
        # self.date_fin.dateChanged.connect(self.on_date_changed)
        # recap_layout.addWidget(self.date_fin, 13, 1)
        
        # recap_layout.addWidget(self._create_label("📊", "Jours"), 12, 2)
        # self.nbr_jour = QLineEdit("0")
        # self.nbr_jour.setReadOnly(True)
        # self.nbr_jour.setStyleSheet(field_style)
        # self.nbr_jour.setAlignment(Qt.AlignRight)
        # recap_layout.addWidget(self.nbr_jour, 13, 2)
        
        content_layout.addWidget(group_recap)
        content_layout.addStretch()
        
        scroll.setWidget(content_widget)
        layout.addWidget(scroll)
        
        return tab

    def on_exonere_dta_changed(self, state):
        """
        Gère l'activation/désactivation de l'exonération DTA
        Affiche ou cache la combo box vignette et met à jour sa valeur
        """
        is_checked = state == 2  # Qt.Checked
        
        # Afficher ou cacher la combo box vignette
        self.vignette.setVisible(is_checked)
        
        if is_checked:
            # Calculer la vignette en fonction de la puissance fiscale
            cv_val = self.get_int_value(self.usage_input)
            
            if 2 <= cv_val <= 7:
                vignette_value = "30000"
            elif 8 <= cv_val <= 13:
                vignette_value = "50000"
            elif 14 <= cv_val <= 20:
                vignette_value = "75000"
            elif cv_val > 20:
                vignette_value = "200000"
            else:
                vignette_value = "0"
            
            # Définir la valeur dans la combo box
            index = self.vignette.findText(vignette_value)
            if index >= 0:
                self.vignette.setCurrentIndex(index)
            else:
                self.vignette.setCurrentText(vignette_value)
        else:
            # Réinitialiser la vignette à 0
            self.vignette.setCurrentIndex(0)
        
        # Recalculer le PTTC
        self.calculate_pttc()

    def _on_tarif_categories_loaded(self, categories):
        get_global_loader().hide_loading()
        self._populate_category_combobox(categories, keep_current=False)

        if categories:
            first_category = str(categories[0]).strip()
            if first_category:
                self.combo_cat.setCurrentText(first_category)

    def _populate_category_combobox(self, categories, keep_current=False):
        current_value = self.combo_cat.currentText() if keep_current else None
        self.combo_cat.clear()
        self.combo_cat.addItem("", "")

        unique_categories = sorted({str(c).strip() for c in categories if c})
        for categorie in unique_categories:
            self.combo_cat.addItem(categorie)

        if current_value:
            self.combo_cat.setCurrentText(current_value)

    def display_fleet_details(self, row):
        """ Afficher les informations sur la flotte """
        if row < 0:
            return
        
        item = self.fleet_list.currentItem()
        if not item or not item.data(Qt.UserRole):
            return

        fleet = item.data(Qt.UserRole)
        self.fleet_selcted_id = fleet.id

        name = f"{fleet.nom_flotte} {fleet.code_flotte}"
        self.lbl_fleet_name.setText(name)

        info = f""" Type: {fleet.assureur}
            Compagnie: {fleet.compagnie or 'N/A'}
            prime_totale : {fleet.total_pttc or 'N/A'}
            date_debut : {fleet.date_debut}
            date_fin : {fleet.date_fin}"""
        self.lbl_fleet_info.setText(info)

        # initials = f"{fleet.nom_flotte[0]}{fleet.code_flotte[0] if fleet.code_flotte else ''}".upper()
        # self.fleet_photo.setText(initials)
        # self.fleet_photo.setStyleSheet(f"""
        #     font-size: 24px;
        #     color: {Colors.WHITE};
        #     background: transparent;
        # """)

    def filter_fleets(self, text):
            """Filtre les flottes selon la recherche"""
            self.fleet_list.clear()
            if len(text) < 2:
                item = QListWidgetItem("🔍 Saisissez au moins 2 caractères")
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                self.fleet_list.addItem(item)
                return
            
            try:
                fleets = self.controller.fleets.search_fleets(text)
                if not fleets:
                    item = QListWidgetItem("Aucune flotte trouvée")
                    item.setFlags(Qt.ItemFlag.NoItemFlags)
                    self.fleet_list.addItem(item)
                    return
                
                for fleet in fleets:
                    display = f"{fleet.nom_flotte} {fleet.code_flotte or ''} - {fleet.total_pttc or ''}"
                    item = QListWidgetItem(display)
                    item.setData(Qt.UserRole, fleet)
                    self.fleet_list.addItem(item)
            except Exception as e:
                print(f"Erreur filtrage flottes: {e}")
                item = QListWidgetItem(f"Erreur: {str(e)}")
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                self.fleet_list.addItem(item)

    def _open_new_fleet_dialog(self):
            """Ouvre le dialogue de création d'une nouvelle flotte"""
            try:
                from addons.Automobiles.views.flotte_form_view import FleetForm
                
                dialog = FleetForm(self.controller, current_user=self.current_user)
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    if hasattr(self, 'search_customer'):
                        self.filter_customers(self.search_customer.text())
                    if hasattr(self, 'search_insured'):
                        self.filter_insured(self.search_insured.text())
                    QMessageBox.information(self, "Succès", "Flotte créée avec succès")
            except ImportError:
                QMessageBox.information(self, "Nouvelle flotte", 
                    "Veuillez créer la flotte depuis l'onglet 'Flottes'")
            except Exception as e:
                QMessageBox.warning(self, "Erreur", f"Erreur lors de la création: {str(e)}")
    
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, 
    QDateEdit, QSpinBox, QComboBox, QFrame, QGroupBox
)
from PySide6.QtCore import QDate, Qt, Signal
from calendar import monthrange
from datetime import date, timedelta


class GarantieDateSection(QWidget):
    """
    Section de saisie des dates de garantie.
    L'utilisateur choisit :
      - la date de début
      - le nombre de mois (ou utilise un preset)
    Le système calcule automatiquement :
      - le nombre de jours
      - la date de fin
    """

    dates_changed = Signal(QDate, QDate, int)  # (date_debut, date_fin, nb_jours)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._connect_signals()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(12)

        # ---- Groupe "Date de début" ----
        group_debut = QGroupBox("Date de début de garantie")
        group_debut.setStyleSheet("""
            QGroupBox {
                color: #1e293b;
                font-weight: 600;
                font-size: 13px;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 12px;
                background: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px;
                color: #3b82f6;
            }
        """)
        layout_debut = QHBoxLayout(group_debut)
        layout_debut.setContentsMargins(12, 8, 12, 12)

        self.date_debut_edit = QDateEdit()
        self.date_debut_edit.setCalendarPopup(True)
        self.date_debut_edit.setDisplayFormat("dd/MM/yyyy")
        self.date_debut_edit.setDate(QDate.currentDate())
        self.date_debut_edit.setMinimumDate(QDate(1900, 1, 1))
        self.date_debut_edit.setMaximumDate(QDate(2100, 12, 31))
        self.date_debut_edit.setFixedHeight(36)
        self.date_debut_edit.setStyleSheet("""
            QDateEdit {
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 13px;
                background: #ffffff;
            }
            QDateEdit:focus { border-color: #3b82f6; }
        """)
        layout_debut.addWidget(self.date_debut_edit)
        layout_debut.addStretch()

        main_layout.addWidget(group_debut)

        # ---- Groupe "Durée" ----
        group_duree = QGroupBox("Durée de la garantie")
        group_duree.setStyleSheet(group_debut.styleSheet())
        layout_duree = QGridLayout(group_duree)
        layout_duree.setContentsMargins(12, 8, 12, 12)
        layout_duree.setHorizontalSpacing(12)
        layout_duree.setVerticalSpacing(8)

        # Presets
        lbl_preset = QLabel("Preset :")
        lbl_preset.setStyleSheet("color:#475569; font-size:12px;")
        layout_duree.addWidget(lbl_preset, 0, 0)

        self.preset_combo = QComboBox()
        self.preset_combo.addItems([
            "Personnalisé", "3 mois", "6 mois", "12 mois",
            "24 mois", "36 mois", "48 mois", "60 mois"
        ])
        self.preset_combo.setFixedHeight(34)
        self.preset_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 13px;
                background: #ffffff;
            }
            QComboBox:focus { border-color: #3b82f6; }
        """)
        layout_duree.addWidget(self.preset_combo, 0, 1, 1, 2)

        # Nombre de mois (SpinBox)
        lbl_mois = QLabel("Nombre de mois :")
        lbl_mois.setStyleSheet("color:#475569; font-size:12px;")
        layout_duree.addWidget(lbl_mois, 1, 0)

        self.mois_spin = QSpinBox()
        self.mois_spin.setRange(1, 120)
        self.mois_spin.setValue(12)
        self.mois_spin.setFixedHeight(34)
        self.mois_spin.setSuffix(" mois")
        self.mois_spin.setStyleSheet("""
            QSpinBox {
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 13px;
                background: #ffffff;
            }
            QSpinBox:focus { border-color: #3b82f6; }
        """)
        layout_duree.addWidget(self.mois_spin, 1, 1, 1, 2)

        main_layout.addWidget(group_duree)

        # ---- Résumé calculé ----
        summary = QFrame()
        summary.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #eff6ff, stop:1 #f5f3ff);
                border: 1px solid #bfdbfe;
                border-radius: 8px;
            }
        """)
        summary_layout = QGridLayout(summary)
        summary_layout.setContentsMargins(14, 12, 14, 12)
        summary_layout.setHorizontalSpacing(16)
        summary_layout.setVerticalSpacing(6)

        # Nb jours
        lbl_jours_title = QLabel("Nombre de jours")
        lbl_jours_title.setStyleSheet(
            "color:#64748b; font-size:11px; font-weight:600; text-transform:uppercase;")
        summary_layout.addWidget(lbl_jours_title, 0, 0)

        self.jours_label = QLabel("0 jours")
        self.jours_label.setStyleSheet(
            "color:#1d4ed8; font-size:18px; font-weight:700;")
        summary_layout.addWidget(self.jours_label, 1, 0)

        # Date de fin
        lbl_fin_title = QLabel("Date de fin")
        lbl_fin_title.setStyleSheet(
            "color:#64748b; font-size:11px; font-weight:600; text-transform:uppercase;")
        summary_layout.addWidget(lbl_fin_title, 0, 1)

        self.date_fin_label = QLabel("--/--/----")
        self.date_fin_label.setStyleSheet(
            "color:#1d4ed8; font-size:18px; font-weight:700;")
        summary_layout.addWidget(self.date_fin_label, 1, 1)

        summary_layout.setColumnStretch(0, 1)
        summary_layout.setColumnStretch(1, 1)

        main_layout.addWidget(summary)

        # Champ caché (accessible) pour la date de fin au format QDate
        self._date_fin = QDate.currentDate()

    def _connect_signals(self):
        self.date_debut_edit.dateChanged.connect(self._on_date_debut_changed)
        self.mois_spin.valueChanged.connect(self._on_mois_changed)
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)

    # ------------------------------------------------------------------
    # Handlers
    # ------------------------------------------------------------------
    def _on_date_debut_changed(self, _date):
        self._recalculate()

    def _on_mois_changed(self, value):
        # Si l'utilisateur modifie manuellement, on repasse en "Personnalisé"
        if self.preset_combo.currentIndex() != 0:
            months_map = {1: 3, 2: 6, 3: 12, 4: 24, 5: 36, 6: 48, 7: 60}
            expected = months_map.get(self.preset_combo.currentIndex())
            if expected != value:
                self.preset_combo.blockSignals(True)
                self.preset_combo.setCurrentIndex(0)
                self.preset_combo.blockSignals(False)
        self._recalculate()

    def _on_preset_changed(self, index):
        months_map = {1: 3, 2: 6, 3: 12, 4: 24, 5: 36, 6: 48, 7: 60}
        if index in months_map:
            self.mois_spin.blockSignals(True)
            self.mois_spin.setValue(months_map[index])
            self.mois_spin.blockSignals(False)
            self._recalculate()

    # ------------------------------------------------------------------
    # Calcul
    # ------------------------------------------------------------------
    def _recalculate(self):
        """Calcule le nombre de jours et la date de fin."""
        debut = self.date_debut_edit.date()
        mois = self.mois_spin.value()

        # Conversion QDate -> datetime.date
        d_debut = date(debut.year(), debut.month(), debut.day())

        # Ajout des mois (gestion des fins de mois via monthrange)
        total_months = d_debut.month - 1 + mois
        year = d_debut.year + total_months // 12
        month = total_months % 12 + 1
        day = min(d_debut.day, monthrange(year, month)[1])
        d_fin = date(year, month, day)

        nb_jours = (d_fin - d_debut).days

        # Mise à jour UI
        self.jours_label.setText(f"{nb_jours} jours")
        self.date_fin_label.setText(d_fin.strftime("%d/%m/%Y"))
        self._date_fin = QDate(d_fin.year, d_fin.month, d_fin.day)

        # Émission du signal
        self.dates_changed.emit(debut, self._date_fin, nb_jours)

    # ------------------------------------------------------------------
    # API publique
    # ------------------------------------------------------------------
    def get_date_debut(self) -> QDate:
        return self.date_debut_edit.date()

    def get_date_fin(self) -> QDate:
        return self._date_fin

    def get_nb_mois(self) -> int:
        return self.mois_spin.value()

    def get_nb_jours(self) -> int:
        return (self.get_date_fin().toPython() - self.get_date_debut().toPython()).days

    def set_date_debut(self, qdate: QDate):
        self.date_debut_edit.setDate(qdate)

    def set_nb_mois(self, mois: int):
        self.mois_spin.setValue(mois)

    def reset(self):
        self.date_debut_edit.setDate(QDate.currentDate())
        self.mois_spin.setValue(12)
        self.preset_combo.setCurrentIndex(0)
        self._recalculate()
    