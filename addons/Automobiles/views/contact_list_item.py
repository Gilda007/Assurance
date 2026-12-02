# # addons/Automobiles/views/contact_list_item.py
# class ContactListItem:
#     """Wrapper pour afficher des contacts et des chauffeurs dans la même liste"""
    
#     def __init__(self, source_type, data):
#         """
#         Args:
#             source_type: 'contact' ou 'driver'
#             data: Objet Contact ou Driver
#         """
#         self.source_type = source_type
#         self.data = data
        
#     @property
#     def id(self):
#         return getattr(self.data, 'id', None)
    
#     @property
#     def nom(self):
#         return getattr(self.data, 'nom', '')
    
#     @property
#     def prenom(self):
#         return getattr(self.data, 'prenom', '')
    
#     @property
#     def telephone(self):
#         return getattr(self.data, 'telephone', '')
    
#     @property
#     def email(self):
#         return getattr(self.data, 'email', '')
    
#     @property
#     def display_type(self):
#         return "Souscripteur" if self.source_type == 'contact' else "Chauffeur"
    
#     @property
#     def nature(self):
#         if self.source_type == 'contact':
#             return getattr(self.data, 'nature', '')
#         return ''
    
#     @property
#     def statut(self):
#         return getattr(self.data, 'statut', 'Actif')
    
#     @property
#     def code_client(self):
#         if self.source_type == 'contact':
#             return getattr(self.data, 'code_client', '')
#         return ''
    
#     @property
#     def code_chauffeur(self):
#         if self.source_type == 'driver':
#             return getattr(self.data, 'code_chauffeur', '')
#         return ''
    
#     @property
#     def specialite(self):
#         if self.source_type == 'driver':
#             return getattr(self.data, 'specialite', '')
#         return ''





# addons/Automobiles/views/contact_list_item.py
class ContactListItem:
    """Wrapper pour afficher contacts, assurés et chauffeurs dans une même liste."""

    def __init__(self, source_type, data):
        """
        Args:
            source_type: 'contact', 'assure' ou 'driver'
            data: Objet Contact, Assure ou Driver
        """
        self.source_type = source_type
        self.data = data

    @property
    def id(self):
        return getattr(self.data, 'id', None)

    @property
    def nom(self):
        return getattr(self.data, 'nom', '') or ''

    @property
    def prenom(self):
        return getattr(self.data, 'prenom', '') or ''

    @property
    def telephone(self):
        return getattr(self.data, 'telephone', '') or ''

    @property
    def email(self):
        return getattr(self.data, 'email', '') or ''

    @property
    def display_type(self):
        return {
            'contact': "Souscripteur",
            'assure': "Assuré",
            'driver': "Chauffeur",
        }.get(self.source_type, "Inconnu")

    @property
    def nature(self):
        if self.source_type in ('contact', 'assure'):
            return getattr(self.data, 'nature', '') or ''
        return ''

    @property
    def statut(self):
        return getattr(self.data, 'statut', 'Actif') or 'Actif'

    @property
    def code_client(self):
        if self.source_type == 'contact':
            return getattr(self.data, 'code_client', '') or ''
        return ''

    @property
    def code_assure(self):
        if self.source_type == 'assure':
            return getattr(self.data, 'code_assure', '') or ''
        return ''

    @property
    def code_chauffeur(self):
        if self.source_type == 'driver':
            return getattr(self.data, 'code_chauffeur', '') or ''
        return ''

    @property
    def specialite(self):
        if self.source_type == 'driver':
            return getattr(self.data, 'specialite', '') or ''
        return ''

    @property
    def num_contribuable(self):
        return getattr(self.data, 'num_contribuable', '') or ''

    @property
    def created_at(self):
        return getattr(self.data, 'created_at', None)