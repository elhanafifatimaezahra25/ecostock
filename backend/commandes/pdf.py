"""Génération du bon de livraison PDF d'une commande réceptionnée (ECO-23)."""
from io import BytesIO

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

VERT = colors.HexColor("#2e7d32")
GRIS = colors.HexColor("#f0f4f0")


def numero_livraison(bon):
    """BC-2026-0003 → BL-2026-0003"""
    return bon.numero.replace("BC-", "BL-", 1)


def _date(d):
    return timezone.localtime(d).strftime("%d/%m/%Y %H:%M") if d else "-"


def _montant(valeur):
    return f"{valeur:,.2f} DH".replace(",", " ")


def generer_bon_livraison(bon):
    """Retourne le contenu (bytes) du PDF du bon de livraison."""
    tampon = BytesIO()
    doc = SimpleDocTemplate(tampon, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm,
                            title=f"Bon de livraison {numero_livraison(bon)}", author="EcoStock")
    styles = getSampleStyleSheet()
    titre = ParagraphStyle("titre", parent=styles["Title"], textColor=VERT, alignment=0, spaceAfter=4)
    petit = ParagraphStyle("petit", parent=styles["Normal"], fontSize=9, textColor=colors.grey)
    normal = styles["Normal"]
    gras = ParagraphStyle("gras", parent=normal, fontName="Helvetica-Bold")

    f, e = bon.fournisseur, bon.entrepot
    elements = [
        Paragraph("EcoStock", titre),
        Paragraph("Gestion des stocks &amp; Supply Chain", petit),
        Spacer(1, 0.6 * cm),
        Paragraph(f"BON DE LIVRAISON N° {numero_livraison(bon)}", styles["Heading2"]),
        Spacer(1, 0.3 * cm),
    ]

    # Bloc d'informations : fournisseur à gauche, réception à droite
    fournisseur = [Paragraph("Fournisseur", gras), Paragraph(f.nom, normal)]
    for ligne in (f.adresse, f.telephone, f.email):
        if ligne:
            fournisseur.append(Paragraph(ligne, normal))
    reception = [
        Paragraph("Réception", gras),
        Paragraph(f"Entrepôt : {e.code} - {e.nom}{' (' + e.ville + ')' if e.ville else ''}", normal),
        Paragraph(f"Bon de commande : {bon.numero}", normal),
        Paragraph(f"Commandé le : {_date(bon.date_creation)}", normal),
        Paragraph(f"Reçu le : {_date(bon.date_reception)}", normal),
        Paragraph(f"Réceptionné par : {bon.recu_par.username if bon.recu_par else '-'}", normal),
    ]
    infos = Table([[fournisseur, reception]], colWidths=[8.5 * cm, 8.5 * cm])
    infos.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("BOX", (0, 0), (0, 0), 0.5, colors.lightgrey),
                               ("BOX", (1, 0), (1, 0), 0.5, colors.lightgrey),
                               ("LEFTPADDING", (0, 0), (-1, -1), 8),
                               ("TOPPADDING", (0, 0), (-1, -1), 6),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    elements += [infos, Spacer(1, 0.8 * cm)]

    # Tableau des lignes livrées
    donnees = [["Référence", "Produit", "Qté reçue", "Prix unitaire", "Montant"]]
    for ligne in bon.lignes.select_related("produit"):
        donnees.append([ligne.produit.reference, Paragraph(ligne.produit.nom, normal), str(ligne.quantite),
                        _montant(ligne.prix_unitaire), _montant(ligne.montant)])
    donnees.append(["", "", "", "Total", _montant(bon.total)])
    lignes = Table(donnees, colWidths=[2.8 * cm, 6 * cm, 2.2 * cm, 3 * cm, 3 * cm], repeatRows=1)
    lignes.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), VERT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -2), 0.5, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, GRIS]),
        ("FONTNAME", (3, -1), (-1, -1), "Helvetica-Bold"),
        ("LINEABOVE", (3, -1), (-1, -1), 1, VERT),
    ]))
    elements += [lignes, Spacer(1, 1.5 * cm)]

    # Signatures
    signatures = Table([["Visa du magasinier", "Visa du livreur"], ["", ""]],
                       colWidths=[8.5 * cm, 8.5 * cm], rowHeights=[0.7 * cm, 2.2 * cm])
    signatures.setStyle(TableStyle([("BOX", (0, 0), (0, -1), 0.5, colors.grey),
                                    ("BOX", (1, 0), (1, -1), 0.5, colors.grey),
                                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]))
    elements += [signatures, Spacer(1, 0.8 * cm),
                 Paragraph(f"Document généré par EcoStock le {_date(timezone.now())}.", petit)]

    doc.build(elements)
    return tampon.getvalue()
