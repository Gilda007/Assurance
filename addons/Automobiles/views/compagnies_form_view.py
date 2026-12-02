from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QFrame, QLineEdit, QGraphicsDropShadowEffect, QWidget, QGridLayout)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QDoubleValidator

class FormulaireCreationCompagnie(QDialog):
    def __init__(self, parent=None, controller=None, current_user=None, data=None):
        super().__init__(parent)
        self.controller = controller
        self.user = current_user
        
        # --- CONFIGURATION DU DIALOGUE ---
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(550)
        
        self.setup_ui()

        if data:
            self.set_data(data)
            self.setWindowTitle("Modifier la Compagnie")
            self.btn_save.setText("Enregistrer les modifications")

    def _add_glow_effect(self, widget):
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(50)
        shadow.setColor(QColor(0, 0, 0, 15))
        shadow.setOffset(0, 10)
        widget.setGraphicsEffect(shadow)

    def setup_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(30, 30, 30, 30)

        self.container = QFrame()
        self.container.setStyleSheet("background-color: white; border-radius: 20px; border: none;")
        self._add_glow_effect(self.container)
        
        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(40, 30, 40, 45)
        layout.setSpacing(12)

        # --- HEADER ---
        top_bar = QHBoxLayout()
        title = QLabel("Nouveau Partenaire")
        title.setStyleSheet("font-size: 22px; font-weight: 900; color: #0f172a; border: none;")
        
        self.btn_close = QPushButton("✕")
        self.btn_close.setCursor(Qt.PointingHandCursor)
        self.btn_close.setFixedSize(35, 35)
        self.btn_close.clicked.connect(self.reject)
        self.btn_close.setStyleSheet("""
            QPushButton {
                background-color: #f8fafc; color: #64748b; border-radius: 17px; 
                font-size: 14px; font-weight: bold; border: none;
            }
            QPushButton:hover { background-color: #fee2e2; color: #ef4444; }
        """)
        top_bar.addWidget(title)
        top_bar.addStretch()
        top_bar.addWidget(self.btn_close)
        layout.addLayout(top_bar)

        layout.addSpacing(10)

        # --- CHAMPS D'IDENTIFICATION ---
        layout.addWidget(self._create_field("code", "Code Compagnie", "ex: 1111", True))
        layout.addWidget(self._create_field("nom", "Nom de la compagnie", "ex: AREA YAOUNDE", True))
        
        # --- CHAMPS DE CONTACT ---
        layout.addWidget(self._create_field("email", "Email de contact", "contact@assurance.cm"))
        layout.addWidget(self._create_field("telephone", "Téléphone", "+237 6xx xxx xxx"))
        layout.addWidget(self._create_field("adresse", "Adresse physique", "Rue de l'indépendance"))

        # --- SECTION FLOTTE (AJOUTÉE) ---
        flotte_label = QLabel("PLAGE DE NUMÉROTATION FLOTTE")
        flotte_label.setStyleSheet("color: #3b82f6; font-size: 10px; font-weight: 900; margin-top: 10px;")
        layout.addWidget(flotte_label)

        flotte_layout = QHBoxLayout()
        self.num_debut = self._create_field("num_debut", "Num Début", "0001")
        self.num_fin = self._create_field("num_fin", "Num Fin", "9999")
        flotte_layout.addWidget(self.num_debut)
        flotte_layout.addWidget(self.num_fin)
        layout.addLayout(flotte_layout)

        layout.addSpacing(20)

        # --- SECTION TAUX DE RÉDUCTION GARANTIES (AJOUTÉE) ---
        reduction_label = QLabel("TAUX DE RÉDUCTION DES GARANTIES (%)")
        reduction_label.setStyleSheet(
            "color: #3b82f6; font-size: 10px; font-weight: 900; margin-top: 10px;"
        )
        layout.addWidget(reduction_label)

        # Grille 3x3 pour les 9 garanties
        reduction_grid = QGridLayout()
        reduction_grid.setSpacing(10)

        # Mapping clé -> libellé affiché
        garanties = [
            ("rc",   "RC"),
            ("dr",   "Défense & Recours"),
            ("vol",  "Vol"),
            ("vb",   "Vol Braquage"),
            ("in",   "Incendie"),
            ("bris", "Bris de Glace"),
            ("ar",   "Accidents de Revers"),
            ("dta",  "DTA"),
            ("ipt",  "IPT"),
        ]

        for index, (key, label) in enumerate(garanties):
            row, col = divmod(index, 3)
            field_widget = self._create_reduction_field(key, label)
            reduction_grid.addWidget(field_widget, row, col)

        layout.addLayout(reduction_grid)

        # --- BOUTON DE VALIDATION ---
        self.btn_save = QPushButton("ENREGISTRER LA COMPAGNIE")
        self.btn_save.setFixedHeight(55)
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.clicked.connect(self.accept)
        self.btn_save.setStyleSheet("""
            QPushButton {
                background-color: #0f172a; color: white; font-weight: 800;
                border-radius: 15px; font-size: 13px; border: none;
            }
            QPushButton:hover { background-color: #2563eb; }
        """)
        layout.addWidget(self.btn_save)

        self.main_layout.addWidget(self.container)

    def _create_field(self, attr_name, label, placeholder, required=False):
        """Méthode helper pour créer un champ et l'enregistrer comme attribut"""
        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(5)

        lbl = QLabel(f"{label} *" if required else label)
        lbl.setStyleSheet("color: #94a3b8; font-size: 10px; font-weight: 800; text-transform: uppercase;")
        
        edit = QLineEdit()
        edit.setPlaceholderText(placeholder)
        edit.setFixedHeight(40)
        edit.setStyleSheet("""
            QLineEdit {
                background-color: #f8fafc; border: none; border-bottom: 2px solid #f1f5f9; 
                border-radius: 6px; padding-left: 12px; color: #1e293b; font-size: 13px;
            }
            QLineEdit:focus { border-bottom: 2px solid #3b82f6; background-color: white; }
        """)
        
        lay.addWidget(lbl)
        lay.addWidget(edit)
        
        # On attache le QLineEdit à l'instance pour y accéder via get_data
        setattr(self, f"input_{attr_name}", edit)
        return container

    # def get_data(self):
    #     """Retourne les données nettoyées pour le contrôleur"""
    #     return {
    #         "code": self.input_code.text().strip(),
    #         "nom": self.input_nom.text().strip(),
    #         "email": self.input_email.text().strip(),
    #         "telephone": self.input_telephone.text().strip(),
    #         "adresse": self.input_adresse.text().strip(),
    #         "num_debut": self.input_num_debut.text().strip(),
    #         "num_fin": self.input_num_fin.text().strip()
    #     }

    def get_data(self):
        """Retourne les données nettoyées pour le contrôleur"""
        data = {
            "code": self.input_code.text().strip(),
            "nom": self.input_nom.text().strip(),
            "email": self.input_email.text().strip(),
            "telephone": self.input_telephone.text().strip(),
            "adresse": self.input_adresse.text().strip(),
            "num_debut": self.input_num_debut.text().strip(),
            "num_fin": self.input_num_fin.text().strip(),
        }

        # Ajout des 9 taux de réduction
        reduction_keys = ['rc', 'dr', 'vol', 'vb', 'in', 'bris', 'ar', 'dta', 'ipt']
        for key in reduction_keys:
            field = getattr(self, f"input_red_{key}", None)
            if field:
                txt = field.text().strip().replace(",", ".")
                try:
                    data[f"red_{key}"] = float(txt) if txt else 0.0
                except ValueError:
                    data[f"red_{key}"] = 0.0
            else:
                data[f"red_{key}"] = 0.0

        return data
    
    def accept(self):
        """Surcharge de la méthode accept pour ajouter un feedback visuel"""
        from PySide6.QtGui import QCursor
        from PySide6.QtCore import Qt
        
        # Changer le curseur pour indiquer un travail en cours
        self.setCursor(QCursor(Qt.WaitCursor))
        self.btn_save.setEnabled(False)
        self.btn_save.setText("COMMUNICATION AVEC LE SERVEUR...")
        
        # Appeler la méthode parente qui fermera le dialogue avec QDialog.Accepted
        super().accept()

    # def set_data(self, data):
    #     """Remplit les champs et adapte l'UI pour la modification."""
    #     mapping = {
    #         'nom': self.input_nom,
    #         'code': self.input_code,
    #         'email': self.input_email,
    #         'telephone': self.input_telephone,
    #         'adresse': self.input_adresse,
    #         'num_debut': self.input_num_debut,
    #         'num_fin': self.input_num_fin
    #     }

    #     for key, field in mapping.items():
    #         if key in data:
    #             field.setText(str(data[key]) if data[key] is not None else "")

    #     # Verrouillage du code en mode édition
    #     self.input_code.setReadOnly(True)
    #     self.input_code.setStyleSheet(
    #         self.input_code.styleSheet() + 
    #         "background-color: #f8fafc; color: #64748b; border: 1px dashed #cbd5e1;"
    #     )

    def set_data(self, data):
        """Remplit les champs et adapte l'UI pour la modification."""
        mapping = {
            'nom': self.input_nom,
            'code': self.input_code,
            'email': self.input_email,
            'telephone': self.input_telephone,
            'adresse': self.input_adresse,
            'num_debut': self.input_num_debut,
            'num_fin': self.input_num_fin,
        }

        for key, field in mapping.items():
            if key in data:
                field.setText(str(data[key]) if data[key] is not None else "")

        # Remplir les 9 taux de réduction
        reduction_keys = ['rc', 'dr', 'vol', 'vb', 'in', 'bris', 'ar', 'dta', 'ipt']
        for key in reduction_keys:
            field = getattr(self, f"input_red_{key}", None)
            if field and f"red_{key}" in data:
                val = data[f"red_{key}"]
                field.setText(str(val) if val not in (None, 0) else "")

        # Verrouillage du code en mode édition
        self.input_code.setReadOnly(True)
        self.input_code.setStyleSheet(
            self.input_code.styleSheet() +
            "background-color: #f8fafc; color: #64748b; border: 1px dashed #cbd5e1;"
        )

    def accept(self):
        """Vérifie les données avant de fermer le dialogue."""
        data = self.get_data()
        
        # --- VALIDATION DES CHAMPS OBLIGATOIRES ---
        errors = []
        if not data.get("code"):
            errors.append("- Le Code de la compagnie est requis.")
        if not data.get("nom"):
            errors.append("- Le Nom de la compagnie est requis.")
            
        if errors:
            # On affiche une petite alerte (vous pouvez utiliser votre AlertManager)
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Champs manquants", 
                                "Veuillez corriger les erreurs suivantes :\n" + "\n".join(errors))
            return # On annule la fermeture du dialogue

        # --- FEEDBACK VISUEL SI VALIDE ---
        from PySide6.QtGui import QCursor
        self.setCursor(QCursor(Qt.WaitCursor))
        self.btn_save.setEnabled(False)
        self.btn_save.setText("TRAITEMENT EN COURS...")
        
        # Tout est bon, on ferme avec le succès
        super().accept()

    def _create_reduction_field(self, attr_name, label):
        """Crée un champ de taux de réduction (%) avec suffixe %"""
        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        lbl = QLabel(label)
        lbl.setStyleSheet(
            "color: #94a3b8; font-size: 9px; font-weight: 800; "
            "text-transform: uppercase;"
        )

        edit = QLineEdit()
        edit.setPlaceholderText("0")
        edit.setFixedHeight(36)
        edit.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        edit.setValidator(QDoubleValidator(0.0, 100.0, 2, self))
        edit.setStyleSheet("""
            QLineEdit {
                background-color: #f8fafc;
                border: none;
                border-bottom: 2px solid #f1f5f9;
                border-radius: 6px;
                padding-left: 8px;
                padding-right: 24px;
                color: #1e293b;
                font-size: 12px;
            }
            QLineEdit:focus {
                border-bottom: 2px solid #3b82f6;
                background-color: white;
            }
        """)

        # Ajouter un suffixe "%" visuel via un label superposé
        suffix = QLabel("%", edit)
        suffix.setStyleSheet(
            "color: #94a3b8; font-size: 11px; font-weight: bold; "
            "background: transparent; border: none;"
        )
        suffix.setFixedWidth(20)
        suffix.move(edit.width() - 20, 10)

        lay.addWidget(lbl)
        lay.addWidget(edit)

        setattr(self, f"input_red_{attr_name}", edit)
        return container

    # def set_read_only(self, is_read_only=True):
    #     """Désactive tous les champs pour le mode consultation."""
    #     # Liste des suffixes utilisés dans _create_field
    #     attrs = ['code', 'nom', 'email', 'telephone', 'adresse', 'num_debut', 'num_fin']
        
    #     for attr in attrs:
    #         field = getattr(self, f"input_{attr}", None)
    #         if field:
    #             field.setReadOnly(is_read_only)
    #             if is_read_only:
    #                 # Style visuel "Lecture seule" : pas de bordure, fond gris très léger
    #                 field.setStyleSheet("background-color: #f8fafc; border: 1px solid #e2e8f0; color: #475569;")

    #     if is_read_only:
    #         self.btn_save.hide() # On cache le bouton enregistrer
    #         # On change le titre si vous avez un self.title_label
    #         if hasattr(self, 'title_label'):
    #             self.title_label.setText("DÉTAILS DE LA COMPAGNIE")

    def set_read_only(self, is_read_only=True):
        """Désactive tous les champs pour le mode consultation."""
        attrs = ['code', 'nom', 'email', 'telephone', 'adresse',
                'num_debut', 'num_fin']
        reduction_keys = ['rc', 'dr', 'vol', 'vb', 'in', 'bris', 'ar', 'dta', 'ipt']

        for attr in attrs:
            field = getattr(self, f"input_{attr}", None)
            if field:
                field.setReadOnly(is_read_only)
                if is_read_only:
                    field.setStyleSheet(
                        "background-color: #f8fafc; border: 1px solid #e2e8f0; "
                        "color: #475569;"
                    )

        for key in reduction_keys:
            field = getattr(self, f"input_red_{key}", None)
            if field:
                field.setReadOnly(is_read_only)
                if is_read_only:
                    field.setStyleSheet(
                        "background-color: #f8fafc; border: 1px solid #e2e8f0; "
                        "color: #475569;"
                    )

        if is_read_only:
            self.btn_save.hide()