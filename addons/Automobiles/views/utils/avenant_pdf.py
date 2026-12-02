# addons/Automobiles/utils/avenant_pdf.py
"""
Génération PDF professionnelle des avenants automobile.

Design :
  - En-tête cabinet (logo + coordonnées + compagnie)
  - Bandeau identification (N° avenant, police, statut)
  - Sections structurées : assuré, véhicule, modifications, finances, pièces
  - Tableaux snapshot avant/après
  - Zone de signature + cachet
  - QR code de vérification (optionnel)
  - Pied de page avec mentions légales (Code CIMA)
"""

import os
import json
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, Image, HRFlowable
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


# ═══════════════════════════════════════════════════════════════════
# COULEURS CHARTE
# ═══════════════════════════════════════════════════════════════════

class PdfColors:
    PRIMARY = colors.HexColor("#6d28d9")       # violet foncé
    PRIMARY_LIGHT = colors.HexColor("#8b5cf6") # violet clair
    PRIMARY_BG = colors.HexColor("#f5f3ff")    # violet très clair
    DARK = colors.HexColor("#0f172a")
    GRAY = colors.HexColor("#64748b")
    GRAY_LIGHT = colors.HexColor("#f8fafc")
    BORDER = colors.HexColor("#e2e8f0")
    SUCCESS = colors.HexColor("#16a34a")
    DANGER = colors.HexColor("#dc2626")
    WHITE = colors.white


# ═══════════════════════════════════════════════════════════════════
# LIBELLÉS
# ═══════════════════════════════════════════════════════════════════

TYPE_LABELS = {
    "VEHICULE":      "Modification du véhicule",
    "ASSURE":        "Modification de l'assuré",
    "GARANTIES":     "Modification des garanties",
    "USAGE":         "Modification de l'usage",
    "PRIME":         "Modification de la prime",
    "DUREE":         "Durée (prorogation / suspension)",
    "RESILIATION":   "Résiliation / annulation",
    "RECTIFICATION": "Rectification",
}

STATUT_LABELS = {
    "BROUILLON": ("Brouillon", PdfColors.GRAY),
    "VALIDE":    ("Validé",    colors.HexColor("#2563eb")),
    "SIGNE":     ("Signé",     PdfColors.SUCCESS),
    "ANNULE":    ("Annulé",    PdfColors.DANGER),
}

PIECE_LABELS = {
    "CARTE_ROSE_NOUVEAU":  "Carte grise du nouveau véhicule",
    "CARTE_ROSE_ANCIEN":   "Ancienne carte rose (radiation)",
    "RELEVE_INFO":         "Relevé d'information",
    "FACTURE_ACHAT":       "Facture / acte de vente",
    "VISITE_TECHNIQUE":    "Carte de visite technique",
    "PIECE_IDENTITE":      "Pièce d'identité de l'assuré",
    "DEMANDE_ECRITE":      "Demande écrite signée",
    "JUSTIF_DOMICILE":     "Justificatif de domicile",
    "ACTE_VENTE":          "Acte de vente / transfert",
    "PERMIS_CONDUIRE":     "Permis de conduire",
    "JUSTIF_SECURITE":     "Justificatif dispositif antivol",
    "PHOTOS_VEHICULE":     "Photos / expertise du véhicule",
    "PREUVE_PAIEMENT":     "Preuve de paiement",
    "CARTE_PRO":           "Carte professionnelle",
    "LICENCE_TRANSPORT":   "Licence de transport",
    "REGISTRE_COMMERCE":   "Registre de commerce",
    "JUSTIF_IMMOBILISATION":"Facture réparation / constat",
    "JUSTIF_VENTE":        "Acte de vente",
    "MISE_EN_DEMEURE":     "Mise en demeure",
    "JUSTIF_SINISTRE":     "Constat / rapport de sinistre",
    "JUSTIF_ERREUR":       "Justificatif de l'erreur",
    "JUSTIF_PAIEMENT":     "Justificatif de paiement",
}


# ═══════════════════════════════════════════════════════════════════
# GÉNÉRATEUR
# ═══════════════════════════════════════════════════════════════════

def generate_avenant_pdf(avenant_detail: dict, output_path: str,
                         cabinet_info: dict = None) -> str:
    """
    Génère le PDF d'un avenant.

    Args:
        avenant_detail: dict retourné par AvenantController.get_avenant_detail()
        output_path: chemin du fichier PDF à générer
        cabinet_info: dict optionnel {nom, adresse, telephone, email, logo_path}

    Returns:
        str: chemin du fichier généré
    """
    cabinet_info = cabinet_info or {}

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.5 * cm,
        bottomMargin=2 * cm,
        title=f"Avenant {avenant_detail.get('numero_avenant', '')}",
        author=cabinet_info.get('nom', 'AMS Project'),
        subject="Avenant au contrat d'assurance automobile",
    )

    styles = _build_styles()
    story = []

    # 1. En-tête cabinet
    story.extend(_build_header(cabinet_info, styles, avenant_detail))

    # 2. Bandeau identification
    story.extend(_build_identification_banner(avenant_detail, styles))

    # 3. Assuré / Souscripteur
    story.extend(_build_assure_section(avenant_detail, styles))

    # 4. Contrat / Véhicule
    story.extend(_build_contrat_section(avenant_detail, styles))

    # 5. Modifications (avant / après)
    story.extend(_build_modifications_section(avenant_detail, styles))

    # 6. Impact financier
    story.extend(_build_finance_section(avenant_detail, styles))

    # 7. Pièces justificatives
    story.extend(_build_pieces_section(avenant_detail, styles))

    # 8. Paiements liés
    if avenant_detail.get('paiements'):
        story.extend(_build_paiements_section(avenant_detail, styles))

    # 9. Signatures
    story.extend(_build_signature_section(avenant_detail, styles))

    # 10. Pied de page
    story.extend(_build_footer(cabinet_info, styles, avenant_detail))

    doc.build(story, onFirstPage=_page_header_footer, onLaterPages=_page_header_footer)
    return output_path


# ═══════════════════════════════════════════════════════════════════
# STYLES
# ═══════════════════════════════════════════════════════════════════

# def _build_styles():
#     styles = getSampleStyleSheet()

#     styles.add(ParagraphStyle(
#         name='CabinetName',
#         fontSize=18, fontName='Helvetica-Bold',
#         textColor=PdfColors.PRIMARY, spaceAfter=2,
#     ))
#     styles.add(ParagraphStyle(
#         name='CabinetInfo',
#         fontSize=8, fontName='Helvetica',
#         textColor=PdfColors.GRAY, leading=11,
#     ))
#     styles.add(ParagraphStyle(
#         name='DocTitle',
#         fontSize=20, fontName='Helvetica-Bold',
#         textColor=PdfColors.WHITE, alignment=TA_CENTER,
#     ))
#     styles.add(ParagraphStyle(
#         name='DocSubtitle',
#         fontSize=9, fontName='Helvetica',
#         textColor=colors.HexColor("#e9d5ff"), alignment=TA_CENTER,
#     ))
#     styles.add(ParagraphStyle(
#         name='SectionTitle',
#         fontSize=11, fontName='Helvetica-Bold',
#         textColor=PdfColors.PRIMARY, spaceBefore=10, spaceAfter=6,
#     ))
#     styles.add(ParagraphStyle(
#         name='Label',
#         fontSize=8, fontName='Helvetica',
#         textColor=PdfColors.GRAY,
#     ))
#     styles.add(ParagraphStyle(
#         name='Value',
#         fontSize=9, fontName='Helvetica-Bold',
#         textColor=PdfColors.DARK,
#     ))
#     styles.add(ParagraphStyle(
#         name='Normal',
#         fontSize=9, fontName='Helvetica',
#         textColor=PdfColors.DARK, leading=12,
#     ))
#     styles.add(ParagraphStyle(
#         name='Small',
#         fontSize=7.5, fontName='Helvetica',
#         textColor=PdfColors.GRAY, leading=10,
#     ))
#     styles.add(ParagraphStyle(
#         name='Motif',
#         fontSize=9, fontName='Helvetica',
#         textColor=PdfColors.DARK, leading=13,
#         alignment=TA_JUSTIFY,
#     ))
#     normal_style = styles['Normal']
#     normal_style.fontSize = 9
#     normal_style.fontName = 'Helvetica'
#     normal_style.textColor = PdfColors.DARK
#     normal_style.leading = 12
#     return styles

def _build_styles():
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name='CabinetName',
        fontSize=18, fontName='Helvetica-Bold',
        textColor=PdfColors.PRIMARY, spaceAfter=2,
    ))
    styles.add(ParagraphStyle(
        name='CabinetInfo',
        fontSize=8, fontName='Helvetica',
        textColor=PdfColors.GRAY, leading=11,
    ))
    styles.add(ParagraphStyle(
        name='DocTitle',
        fontSize=20, fontName='Helvetica-Bold',
        textColor=PdfColors.WHITE, alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        name='DocSubtitle',
        fontSize=9, fontName='Helvetica',
        textColor=colors.HexColor("#e9d5ff"), alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        name='SectionTitle',
        fontSize=11, fontName='Helvetica-Bold',
        textColor=PdfColors.PRIMARY, spaceBefore=10, spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        name='Label',
        fontSize=8, fontName='Helvetica',
        textColor=PdfColors.GRAY,
    ))
    styles.add(ParagraphStyle(
        name='Value',
        fontSize=9, fontName='Helvetica-Bold',
        textColor=PdfColors.DARK,
    ))
    # ❌ SUPPRIMÉ : styles.add(ParagraphStyle(name='Normal', ...))
    styles.add(ParagraphStyle(
        name='Small',
        fontSize=7.5, fontName='Helvetica',
        textColor=PdfColors.GRAY, leading=10,
    ))
    styles.add(ParagraphStyle(
        name='Motif',
        fontSize=9, fontName='Helvetica',
        textColor=PdfColors.DARK, leading=13,
        alignment=TA_JUSTIFY,
    ))

    # ✅ Modifier le style 'Normal' existant au lieu de le redéfinir
    normal_style = styles['Normal']
    normal_style.fontSize = 9
    normal_style.fontName = 'Helvetica'
    normal_style.textColor = PdfColors.DARK
    normal_style.leading = 12

    return styles


# ═══════════════════════════════════════════════════════════════════
# SECTIONS
# ═══════════════════════════════════════════════════════════════════

def _build_header(cabinet_info, styles, detail):
    """En-tête cabinet + titre du document."""
    elements = []

    # Grille : logo | coordonnées | référence
    logo_cell = ""
    logo_path = cabinet_info.get('logo_path')
    if logo_path and os.path.exists(logo_path):
        try:
            logo_cell = Image(logo_path, width=2.2*cm, height=2.2*cm)
        except Exception:
            logo_cell = ""

    cabinet_name = cabinet_info.get('nom', 'AMS ASSURANCES')
    cabinet_lines = []
    if cabinet_info.get('adresse'):
        cabinet_lines.append(cabinet_info['adresse'])
    if cabinet_info.get('telephone'):
        cabinet_lines.append(f"Tél. : {cabinet_info['telephone']}")
    if cabinet_info.get('email'):
        cabinet_lines.append(f"Email : {cabinet_info['email']}")
    if cabinet_info.get('agrement'):
        cabinet_lines.append(f"Agrément : {cabinet_info['agrement']}")

    cabinet_block = Paragraph(
        f'<font name="Helvetica-Bold" size="14" color="#6d28d9">{cabinet_name}</font><br/>'
        + "<br/>".join(cabinet_lines),
        styles['CabinetInfo'],
    )

    ref_block = Paragraph(
        f'<font name="Helvetica-Bold" size="9" color="#0f172a">'
        f'{detail.get("numero_avenant", "—")}</font><br/>'
        f'<font size="7" color="#64748b">Émis le '
        f'{detail.get("created_at", "—")}</font>',
        styles['CabinetInfo'],
    )

    header_table = Table(
        [[logo_cell, cabinet_block, ref_block]],
        colWidths=[2.5*cm, 10*cm, 5*cm],
    )
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (2, 0), (2, 0), 'RIGHT'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 6))
    elements.append(HRFlowable(
        width="100%", thickness=2, color=PdfColors.PRIMARY,
        spaceBefore=0, spaceAfter=10,
    ))

    # Titre du document
    title = Paragraph("AVENANT AU CONTRAT D'ASSURANCE", styles['DocTitle'])
    title_table = Table([[title]], colWidths=[17.4*cm])
    title_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), PdfColors.PRIMARY),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))
    elements.append(title_table)
    elements.append(Spacer(1, 4))

    # Sous-titre
    sous_titre = Paragraph(
        f'<para align="center"><font size="9" color="#64748b">'
        f'<b>N° {detail.get("numero_avenant", "—")}</b>  ·  '
        f'Type : <b>{TYPE_LABELS.get(detail.get("type_avenant"), detail.get("type_avenant", "—"))}</b>'
        f'</font></para>',
        styles['Normal'],
    )
    elements.append(sous_titre)
    elements.append(Spacer(1, 14))
    return elements


def _build_identification_banner(detail, styles):
    """Bandeau d'identification : N°, police, statut, dates."""
    statut = detail.get('statut', 'BROUILLON')
    label_statut, color_statut = STATUT_LABELS.get(statut, (statut, PdfColors.GRAY))

    data = [
        [
            Paragraph('<font size="7" color="#64748b">N° AVENANT</font>', styles['Normal']),
            Paragraph('<font size="7" color="#64748b">N° POLICE</font>', styles['Normal']),
            Paragraph('<font size="7" color="#64748b">DATE D\'EFFET</font>', styles['Normal']),
            Paragraph('<font size="7" color="#64748b">STATUT</font>', styles['Normal']),
        ],
        [
            Paragraph(f'<b>{detail.get("numero_avenant", "—")}</b>', styles['Value']),
            Paragraph(f'<b>{detail.get("numero_police", "—")}</b>', styles['Value']),
            Paragraph(f'<b>{detail.get("date_effet", "—")}</b>', styles['Value']),
            Paragraph(
                f'<font color="{color_statut.hexval()}"><b>{label_statut.upper()}</b></font>',
                styles['Value'],
            ),
        ],
    ]
    table = Table(data, colWidths=[4.5*cm, 4.5*cm, 4.2*cm, 4.2*cm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), PdfColors.PRIMARY_BG),
        ('BOX', (0, 0), (-1, -1), 0.5, PdfColors.BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, PdfColors.BORDER),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    return [table, Spacer(1, 12)]


def _build_assure_section(detail, styles):
    """Section assuré / souscripteur."""
    elements = [
        Paragraph("1. ASSURÉ / SOUSCRIPTEUR", styles['SectionTitle']),
    ]

    data = [
        [Paragraph('<b>Nom</b>', styles['Normal']),
         Paragraph(str(detail.get('owner_name', '—')), styles['Normal'])],
        [Paragraph('<b>N° police</b>', styles['Normal']),
         Paragraph(str(detail.get('numero_police', '—')), styles['Normal'])],
    ]
    table = Table(data, colWidths=[4*cm, 13.4*cm])
    table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, PdfColors.BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, PdfColors.BORDER),
        ('BACKGROUND', (0, 0), (0, -1), PdfColors.GRAY_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 8))
    return elements


def _build_contrat_section(detail, styles):
    """Section contrat + véhicule."""
    elements = [
        Paragraph("2. CONTRAT ET VÉHICULE CONCERNÉS", styles['SectionTitle']),
    ]

    rows = [
        ("Véhicule",        detail.get('vehicle_immat', '—')),
        ("Flotte",          detail.get('fleet_code', '—')),
        ("Type d'avenant",  TYPE_LABELS.get(detail.get('type_avenant'), detail.get('type_avenant', '—'))),
        ("Sous-type",       detail.get('sous_type') or '—'),
    ]
    data = [[Paragraph(f'<b>{k}</b>', styles['Normal']),
             Paragraph(str(v), styles['Normal'])] for k, v in rows]
    table = Table(data, colWidths=[4*cm, 13.4*cm])
    table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, PdfColors.BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, PdfColors.BORDER),
        ('BACKGROUND', (0, 0), (0, -1), PdfColors.GRAY_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 8))
    return elements


def _build_modifications_section(detail, styles):
    """Section modifications : snapshot avant / après lisible."""
    elements = [
        Paragraph("3. MODIFICATIONS APPORTÉES", styles['SectionTitle']),
    ]

    avant = detail.get('donnees_avant') or {}
    apres = detail.get('donnees_apres') or {}
    champs = detail.get('champs_modifies') or []

    if not avant and not apres:
        elements.append(Paragraph(
            "<i>Aucune modification détaillée enregistrée.</i>",
            styles['Normal'],
        ))
        elements.append(Spacer(1, 8))
        return elements

    # Filtrer les champs utiles (ignorer les champs internes)
    IGNORE = {'prime_totale_ttc', 'statut', 'date_debut', 'date_fin', 'created_at'}
    champs_affiches = [k for k in champs if k not in IGNORE]
    if not champs_affiches:
        champs_affiches = sorted(
            k for k in apres
            if k not in IGNORE and avant.get(k) != apres.get(k)
        )

    if not champs_affiches:
        elements.append(Paragraph(
            "<i>Aucune différence significative détectée entre l'état actuel et l'état proposé.</i>",
            styles['Normal'],
        ))
        elements.append(Spacer(1, 8))
        return elements

    # Construire le tableau
    header = [
        Paragraph('<b>Champ</b>', styles['Normal']),
        Paragraph('<b>Avant</b>', styles['Normal']),
        Paragraph('<b>Après</b>', styles['Normal']),
    ]
    rows = [header]
    for champ in champs_affiches:
        old_val = _format_value(avant.get(champ))
        new_val = _format_value(apres.get(champ))
        rows.append([
            Paragraph(_format_field_name(champ), styles['Normal']),
            Paragraph(f'<font color="#64748b">{old_val}</font>', styles['Normal']),
            Paragraph(f'<font color="#0f172a"><b>{new_val}</b></font>', styles['Normal']),
        ])

    table = Table(rows, colWidths=[5*cm, 6.2*cm, 6.2*cm])
    table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, PdfColors.BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, PdfColors.BORDER),
        ('BACKGROUND', (0, 0), (-1, 0), PdfColors.PRIMARY_BG),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(table)

    # Motif
    if detail.get('motif'):
        elements.append(Spacer(1, 8))
        elements.append(Paragraph("<b>Motif de l'avenant</b>", styles['Normal']))
        elements.append(Spacer(1, 3))
        motif_table = Table(
            [[Paragraph(detail['motif'], styles['Motif'])]],
            colWidths=[17.4*cm],
        )
        motif_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), PdfColors.GRAY_LIGHT),
            ('BOX', (0, 0), (-1, -1), 0.5, PdfColors.BORDER),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(motif_table)

    elements.append(Spacer(1, 10))
    return elements


def _build_finance_section(detail, styles):
    """Impact financier : primes avant/après/delta."""
    elements = [
        Paragraph("4. IMPACT FINANCIER", styles['SectionTitle']),
    ]

    prime_av = float(detail.get('prime_avant', 0) or 0)
    prime_ap = float(detail.get('prime_apres', 0) or 0)
    delta = float(detail.get('delta_prime', 0) or 0)

    delta_color = PdfColors.DANGER if delta > 0 else (
        PdfColors.SUCCESS if delta < 0 else PdfColors.GRAY
    )
    signe = "+" if delta > 0 else ""

    data = [
        [
            Paragraph('<b>Prime avant</b>', styles['Normal']),
            Paragraph('<b>Prime après</b>', styles['Normal']),
            Paragraph('<b>Delta</b>', styles['Normal']),
        ],
        [
            Paragraph(f'{prime_av:,.0f} FCFA'.replace(",", " "), styles['Value']),
            Paragraph(f'{prime_ap:,.0f} FCFA'.replace(",", " "), styles['Value']),
            Paragraph(
                f'<font color="{delta_color.hexval()}">'
                f'{signe}{delta:,.0f} FCFA'.replace(",", " ")
                + '</font>',
                styles['Value'],
            ),
        ],
    ]
    table = Table(data, colWidths=[5.8*cm, 5.8*cm, 5.8*cm])
    table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, PdfColors.BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, PdfColors.BORDER),
        ('BACKGROUND', (0, 0), (-1, 0), PdfColors.GRAY_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 8))
    return elements


def _build_pieces_section(detail, styles):
    """Tableau des pièces justificatives."""
    elements = [
        Paragraph("5. PIÈCES JUSTIFICATIVES", styles['SectionTitle']),
    ]

    pieces = detail.get('pieces', [])
    if not pieces:
        elements.append(Paragraph(
            "<i>Aucune pièce n'est requise pour cet avenant.</i>",
            styles['Normal'],
        ))
        elements.append(Spacer(1, 8))
        return elements

    header = [
        Paragraph('<b>Pièce</b>', styles['Normal']),
        Paragraph('<b>Statut</b>', styles['Normal']),
        Paragraph('<b>Date de réception</b>', styles['Normal']),
    ]
    rows = [header]
    for p in pieces:
        code = p.get('code_piece', '')
        libelle = PIECE_LABELS.get(code, p.get('libelle') or code)
        fournie = p.get('fournie', False)
        statut = "✓ Fournie" if fournie else "✗ À fournir"
        color = PdfColors.SUCCESS if fournie else PdfColors.DANGER
        rows.append([
            Paragraph(libelle, styles['Normal']),
            Paragraph(
                f'<font color="{color.hexval()}"><b>{statut}</b></font>',
                styles['Normal'],
            ),
            Paragraph(p.get('date_reception') or '—', styles['Normal']),
        ])

    table = Table(rows, colWidths=[9.4*cm, 4*cm, 4*cm])
    table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, PdfColors.BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, PdfColors.BORDER),
        ('BACKGROUND', (0, 0), (-1, 0), PdfColors.GRAY_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 8))
    return elements


def _build_paiements_section(detail, styles):
    """Tableau des paiements liés."""
    elements = [
        Paragraph("6. PAIEMENTS LIÉS À L'AVENANT", styles['SectionTitle']),
    ]

    paiements = detail.get('paiements', [])
    header = [
        Paragraph('<b>N° reçu</b>', styles['Normal']),
        Paragraph('<b>Montant</b>', styles['Normal']),
        Paragraph('<b>Mode</b>', styles['Normal']),
        Paragraph('<b>Statut</b>', styles['Normal']),
    ]
    rows = [header]
    for p in paiements:
        montant = float(p.get('montant', 0) or 0)
        rows.append([
            Paragraph(p.get('numero_recu', '—'), styles['Normal']),
            Paragraph(f'{montant:,.0f} FCFA'.replace(",", " "), styles['Normal']),
            Paragraph(str(p.get('mode_paiement', '—')), styles['Normal']),
            Paragraph(str(p.get('statut', '—')), styles['Normal']),
        ])

    table = Table(rows, colWidths=[5*cm, 4*cm, 4.4*cm, 4*cm])
    table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, PdfColors.BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, PdfColors.BORDER),
        ('BACKGROUND', (0, 0), (-1, 0), PdfColors.GRAY_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 8))
    return elements


def _build_signature_section(detail, styles):
    """Zone de signatures."""
    elements = [
        Spacer(1, 20),
        Paragraph("7. SIGNATURES", styles['SectionTitle']),
    ]

    data = [
        [
            Paragraph('<b>Pour l\'assureur</b>', styles['Normal']),
            Paragraph('<b>Pour l\'assuré</b>', styles['Normal']),
        ],
        [
            Paragraph(
                f'<br/><br/><br/><br/>'
                f'<font size="7" color="#64748b">Date : '
                f'{detail.get("date_signature") or "____________"}</font>',
                styles['Normal'],
            ),
            Paragraph(
                f'<br/><br/><br/><br/>'
                f'<font size="7" color="#64748b">Date : ____________</font>',
                styles['Normal'],
            ),
        ],
    ]
    table = Table(data, colWidths=[8.7*cm, 8.7*cm])
    table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, PdfColors.BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, PdfColors.BORDER),
        ('BACKGROUND', (0, 0), (-1, 0), PdfColors.GRAY_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(table)
    return elements


def _build_footer(cabinet_info, styles, detail):
    """Mentions légales."""
    elements = [
        Spacer(1, 14),
        HRFlowable(width="100%", thickness=0.5, color=PdfColors.BORDER),
        Spacer(1, 4),
        Paragraph(
            f'<para align="center">'
            f'<font size="7" color="#94a3b8">'
            f'Document généré automatiquement le '
            f'{datetime.now().strftime("%d/%m/%Y à %H:%M")}<br/>'
            f'Conformément aux dispositions du Code CIMA (article 13), '
            f'cet avenant n\'est valable qu\'après signature des deux parties '
            f'et paiement de la prime additionnelle.<br/>'
            f'{cabinet_info.get("nom", "AMS Assurances")} — '
            f'{cabinet_info.get("adresse", "")}'
            f'</font></para>',
            styles['Small'],
        ),
    ]
    return elements


# ═══════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════

def _format_field_name(field: str) -> str:
    """Formate un nom de champ technique en libellé lisible."""
    labels = {
        'immatriculation': 'Immatriculation',
        'chassis': 'N° châssis',
        'marque': 'Marque',
        'modele': 'Modèle',
        'puissance_fiscale': 'Puissance fiscale',
        'places': 'Nombre de places',
        'valeur_neuf': 'Valeur à neuf',
        'valeur_venale': 'Valeur vénale',
        'categorie': 'Catégorie',
        'genre': 'Genre',
        'energie': 'Énergie',
        'usage': 'Usage',
        'zone': 'Zone',
        'prime_brute': 'Prime brute',
        'reduction': 'Réduction',
        'prime_nette': 'Prime nette',
        'accessoires': 'Accessoires',
        'tva': 'TVA',
        'vignette': 'Vignette',
        'carte_rose': 'Carte rose',
        'fichier_asac': 'Fichier ASAC',
        'pttc': 'PTTC',
        'nom': 'Nom',
        'adresse': 'Adresse',
        'profession': 'Profession',
        'conducteur_habituel': 'Conducteur habituel',
        'date_suspension': 'Date de suspension',
        'date_reprise': 'Date de reprise',
        'date_resiliation': 'Date de résiliation',
        'garanties': 'Garanties',
    }
    return labels.get(field, field.replace('_', ' ').title())


def _format_value(value) -> str:
    """Formate une valeur pour affichage PDF."""
    if value is None or value == '':
        return '—'
    if isinstance(value, bool):
        return 'Oui' if value else 'Non'
    if isinstance(value, (int, float)):
        if isinstance(value, float) and value == int(value):
            return f'{int(value):,}'.replace(",", " ")
        return str(value)
    if isinstance(value, dict):
        # Pour les garanties : "rc: 50 000, vol: 100 000"
        parts = [f'{k}: {_format_value(v)}' for k, v in value.items() if v]
        return ', '.join(parts) if parts else '—'
    if isinstance(value, list):
        return ', '.join(str(v) for v in value) if value else '—'
    return str(value)


# ═══════════════════════════════════════════════════════════════════
# EN-TÊTE / PIED DE PAGE
# ═══════════════════════════════════════════════════════════════════

def _page_header_footer(canvas, doc):
    """Dessine l'en-tête et le pied de page sur chaque page."""
    canvas.saveState()

    # Pied de page
    canvas.setFont('Helvetica', 7)
    canvas.setFillColor(PdfColors.GRAY)

    # Ligne
    canvas.setStrokeColor(PdfColors.BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(1.8*cm, 1.5*cm, 19.2*cm, 1.5*cm)

    # Texte pied
    canvas.drawString(1.8*cm, 1.1*cm, "AMS Assurances — Avenant au contrat d'assurance automobile")
    canvas.drawRightString(19.2*cm, 1.1*cm, f"Page {doc.page}")

    canvas.restoreState()