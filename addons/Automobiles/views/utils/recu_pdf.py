# addons/Automobiles/utils/recu_pdf.py
"""
Génération PDF professionnelle des reçus de paiement.

Design aligné sur avenant_pdf.py :
  - En-tête cabinet
  - Bandeau reçu (N° reçu, date, montant)
  - Détails du paiement (contrat, avenant, mode, statut)
  - Montant en toutes lettres (français)
  - Zone signature caissier
  - Pied de page mentions légales
"""

import os
from datetime import datetime
from num2words import num2words

from reportlab.lib import colors
from reportlab.lib.pagesizes import A5
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY


class RecuColors:
    PRIMARY = colors.HexColor("#2563eb")       # bleu (reçu)
    PRIMARY_BG = colors.HexColor("#eff6ff")
    DARK = colors.HexColor("#0f172a")
    GRAY = colors.HexColor("#64748b")
    GRAY_LIGHT = colors.HexColor("#f8fafc")
    BORDER = colors.HexColor("#e2e8f0")
    SUCCESS = colors.HexColor("#16a34a")
    DANGER = colors.HexColor("#dc2626")
    WHITE = colors.white


def generate_recu_pdf(paiement_detail: dict, output_path: str,
                      cabinet_info: dict = None) -> str:
    """
    Génère le PDF du reçu de paiement.

    Args:
        paiement_detail: dict avec au minimum
            numero_recu, montant, mode_paiement, date_paiement,
            caissier_name, contrat_numero_police, avenant_numero,
            statut, notes
        output_path: chemin du fichier PDF
        cabinet_info: {nom, adresse, telephone, email, logo_path}

    Returns:
        str: chemin du fichier généré
    """
    cabinet_info = cabinet_info or {}

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A5,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.2 * cm,
        bottomMargin=1.8 * cm,
        title=f"Reçu {paiement_detail.get('numero_recu', '')}",
        author=cabinet_info.get('nom', 'AMS Assurances'),
        subject="Reçu de paiement",
    )

    styles = _build_styles()
    story = []

    story.extend(_build_header(cabinet_info, styles, paiement_detail))
    story.extend(_build_recu_banner(paiement_detail, styles))
    story.extend(_build_details_section(paiement_detail, styles))
    story.extend(_build_amount_section(paiement_detail, styles))
    story.extend(_build_signature_section(paiement_detail, styles))
    story.extend(_build_footer(cabinet_info, styles))

    doc.build(story, onFirstPage=_page_footer, onLaterPages=_page_footer)
    return output_path


def _build_styles():
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name='CabinetName',
        fontSize=14, fontName='Helvetica-Bold',
        textColor=RecuColors.PRIMARY, spaceAfter=2,
    ))
    styles.add(ParagraphStyle(
        name='CabinetInfo',
        fontSize=7.5, fontName='Helvetica',
        textColor=RecuColors.GRAY, leading=10,
    ))
    styles.add(ParagraphStyle(
        name='RecuTitle',
        fontSize=16, fontName='Helvetica-Bold',
        textColor=RecuColors.WHITE, alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        name='RecuSubtitle',
        fontSize=8, fontName='Helvetica',
        textColor=colors.HexColor("#dbeafe"), alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        name='SectionTitle',
        fontSize=9.5, fontName='Helvetica-Bold',
        textColor=RecuColors.PRIMARY, spaceBefore=8, spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name='Label',
        fontSize=7.5, fontName='Helvetica',
        textColor=RecuColors.GRAY,
    ))
    styles.add(ParagraphStyle(
        name='Value',
        fontSize=8.5, fontName='Helvetica-Bold',
        textColor=RecuColors.DARK,
    ))
    styles.add(ParagraphStyle(
        name='Amount',
        fontSize=20, fontName='Helvetica-Bold',
        textColor=RecuColors.PRIMARY, alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        name='AmountWords',
        fontSize=8, fontName='Helvetica-Oblique',
        textColor=RecuColors.GRAY, alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        name='Small',
        fontSize=7, fontName='Helvetica',
        textColor=RecuColors.GRAY, leading=9,
    ))

    normal_style = styles['Normal']
    normal_style.fontSize = 8
    normal_style.fontName = 'Helvetica'
    normal_style.textColor = RecuColors.DARK
    normal_style.leading = 10

    return styles


def _build_header(cabinet_info, styles, detail):
    elements = []

    logo_cell = ""
    logo_path = cabinet_info.get('logo_path')
    if logo_path and os.path.exists(logo_path):
        try:
            from reportlab.platypus import Image
            logo_cell = Image(logo_path, width=1.6*cm, height=1.6*cm)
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

    cabinet_block = Paragraph(
        f'<font name="Helvetica-Bold" size="11" color="#2563eb">{cabinet_name}</font><br/>'
        + "<br/>".join(cabinet_lines),
        styles['CabinetInfo'],
    )

    ref_block = Paragraph(
        f'<para align="right"><font size="7" color="#64748b">Reçu N°</font><br/>'
        f'<font name="Helvetica-Bold" size="9" color="#0f172a">'
        f'{detail.get("numero_recu", "—")}</font></para>',
        styles['CabinetInfo'],
    )

    header_table = Table(
        [[logo_cell, cabinet_block, ref_block]],
        colWidths=[1.8*cm, 7*cm, 3.7*cm],
    )
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 5))
    elements.append(HRFlowable(
        width="100%", thickness=1.5, color=RecuColors.PRIMARY,
        spaceBefore=0, spaceAfter=8,
    ))

    title_table = Table(
        [[Paragraph("REÇU DE PAIEMENT", styles['RecuTitle'])]],
        colWidths=[12.5*cm],
    )
    title_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), RecuColors.PRIMARY),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))
    elements.append(title_table)
    elements.append(Spacer(1, 10))
    return elements


def _build_recu_banner(detail, styles):
    date_p = detail.get('date_paiement', '—')
    statut = detail.get('statut', '—')
    statut_color = (
        RecuColors.SUCCESS if statut == 'COMPLETED'
        else RecuColors.DANGER if statut in ('CANCELLED', 'REFUNDED')
        else RecuColors.GRAY
    )

    data = [
        [
            Paragraph('<font size="7" color="#64748b">DATE</font>', styles['Normal']),
            Paragraph('<font size="7" color="#64748b">STATUT</font>', styles['Normal']),
            Paragraph('<font size="7" color="#64748b">MODE</font>', styles['Normal']),
        ],
        [
            Paragraph(f'<b>{date_p}</b>', styles['Value']),
            Paragraph(
                f'<font color="{statut_color.hexval()}"><b>{statut}</b></font>',
                styles['Value'],
            ),
            Paragraph(f'<b>{detail.get("mode_paiement", "—")}</b>', styles['Value']),
        ],
    ]
    table = Table(data, colWidths=[4.5*cm, 4*cm, 4*cm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), RecuColors.PRIMARY_BG),
        ('BOX', (0, 0), (-1, -1), 0.5, RecuColors.BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, RecuColors.BORDER),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    return [table, Spacer(1, 10)]


def _build_details_section(detail, styles):
    elements = [
        Paragraph("DÉTAILS DU PAIEMENT", styles['SectionTitle']),
    ]

    rows = [
        ("N° police",      detail.get('contrat_numero_police', '—')),
        ("N° avenant",     detail.get('avenant_numero', '—')),
        ("Souscripteur",   detail.get('owner_name', '—')),
        ("Caissier",       detail.get('caissier_name', '—')),
        ("Référence",      detail.get('reference_externe', '—')),
        ("Notes",          detail.get('notes') or '—'),
    ]
    data = [[Paragraph(f'<b>{k}</b>', styles['Normal']),
             Paragraph(str(v), styles['Normal'])] for k, v in rows]
    table = Table(data, colWidths=[3.5*cm, 9*cm])
    table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, RecuColors.BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, RecuColors.BORDER),
        ('BACKGROUND', (0, 0), (0, -1), RecuColors.GRAY_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 10))
    return elements


def _build_amount_section(detail, styles):
    montant = float(detail.get('montant', 0) or 0)
    montant_str = f"{montant:,.0f} FCFA".replace(",", " ")

    # Montant en toutes lettres
    try:
        montant_lettres = num2words(int(montant), lang='fr')
        montant_lettres = montant_lettres.capitalize() + " francs CFA"
    except Exception:
        montant_lettres = ""

    elements = [
        Paragraph("MONTANT", styles['SectionTitle']),
        Table(
            [[Paragraph(montant_str, styles['Amount'])]],
            colWidths=[12.5*cm],
        ),
    ]
    if montant_lettres:
        elements.append(Spacer(1, 3))
        elements.append(Paragraph(
            f'<i>{montant_lettres}</i>', styles['AmountWords']
        ))
    elements.append(Spacer(1, 12))
    return elements


def _build_signature_section(detail, styles):
    elements = [
        Spacer(1, 6),
        Paragraph("SIGNATURE DU CAISSIER", styles['SectionTitle']),
    ]

    data = [
        [Paragraph(f'<b>{detail.get("caissier_name", "—")}</b>', styles['Normal'])],
        [Paragraph(
            '<br/><br/><br/>'
            '<font size="7" color="#64748b">Signature et cachet</font>',
            styles['Normal'],
        )],
    ]
    table = Table(data, colWidths=[6*cm])
    table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, RecuColors.BORDER),
        ('BACKGROUND', (0, 0), (-1, 0), RecuColors.GRAY_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(table)
    return elements


def _build_footer(cabinet_info, styles):
    return [
        Spacer(1, 10),
        HRFlowable(width="100%", thickness=0.5, color=RecuColors.BORDER),
        Spacer(1, 3),
        Paragraph(
            f'<para align="center">'
            f'<font size="6.5" color="#94a3b8">'
            f'Reçu généré le {datetime.now().strftime("%d/%m/%Y à %H:%M")}<br/>'
            f'Ce reçu est une preuve de paiement. Conservez-le précieusement.<br/>'
            f'{cabinet_info.get("nom", "AMS Assurances")} — '
            f'{cabinet_info.get("adresse", "")}'
            f'</font></para>',
            styles['Small'],
        ),
    ]


def _page_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont('Helvetica', 6.5)
    canvas.setFillColor(RecuColors.GRAY)
    canvas.setStrokeColor(RecuColors.BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(1.5*cm, 1.2*cm, 13.5*cm, 1.2*cm)
    canvas.drawString(1.5*cm, 0.9*cm, "AMS Assurances — Reçu de paiement")
    canvas.drawRightString(13.5*cm, 0.9*cm, f"Page {doc.page}")
    canvas.restoreState()