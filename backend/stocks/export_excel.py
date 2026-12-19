from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .valorisation import calculer_valorisation

FORMAT_MONTANT = '#,##0.00'
FORMAT_ENTIER = '#,##0'

COULEUR_ENTETE = PatternFill("solid", fgColor="2E7D32")
COULEUR_TOTAL = PatternFill("solid", fgColor="E8F5E9")
POLICE_ENTETE = Font(bold=True, color="FFFFFF")
POLICE_GRAS = Font(bold=True)
FINE = Side(style="thin", color="BFBFBF")
BORDURE = Border(left=FINE, right=FINE, top=FINE, bottom=FINE)


def _style_entetes(ws, ligne, nb_colonnes):
    for col in range(1, nb_colonnes + 1):
        cell = ws.cell(row=ligne, column=col)
        cell.font = POLICE_ENTETE
        cell.fill = COULEUR_ENTETE
        cell.border = BORDURE
        cell.alignment = Alignment(horizontal="center", vertical="center")


def _ajuster_colonnes(ws, minimum=12, maximum=45):
    for colonne in ws.columns:
        longueur = max(
            (len(str(c.value)) for c in colonne if c.value is not None),
            default=0,
        )
        lettre = get_column_letter(colonne[0].column)
        ws.column_dimensions[lettre].width = min(max(longueur + 3, minimum), maximum)


def generer_classeur(entrepot_id=None, categorie_id=None):
    data = calculer_valorisation(entrepot_id=entrepot_id, categorie_id=categorie_id)

    wb = Workbook()

    # Feuille 1 : Synthèse
    ws = wb.active
    ws.title = "Synthèse"
    ws.sheet_view.showGridLines = False

    ws.merge_cells("A1:B1")
    ws["A1"] = "Valorisation du stock"
    ws["A1"].font = Font(bold=True, size=16, color="2E7D32")
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    ws.append([])
    ws.append(["Entrepôt", "Valeur (MAD)"])
    _style_entetes(ws, 3, 2)

    for ligne in data["par_entrepot"]:
        ws.append([ligne["entrepot"], ligne["valeur"]])
        r = ws.max_row
        ws.cell(row=r, column=2).number_format = FORMAT_MONTANT
        for col in (1, 2):
            ws.cell(row=r, column=col).border = BORDURE

    ws.append(["TOTAL", data["total"]])
    r = ws.max_row
    ws.cell(row=r, column=2).number_format = FORMAT_MONTANT
    for col in (1, 2):
        cell = ws.cell(row=r, column=col)
        cell.font = POLICE_GRAS
        cell.fill = COULEUR_TOTAL
        cell.border = BORDURE

    _ajuster_colonnes(ws, minimum=22)

    # Feuille 2 : Détail
    wd = wb.create_sheet("Détail")
    entetes = ["Produit", "Référence", "Entrepôt", "Quantité",
               "Prix unitaire (MAD)", "Valeur (MAD)"]
    wd.append(entetes)
    _style_entetes(wd, 1, len(entetes))
    wd.row_dimensions[1].height = 22

    for l in data["detail"]:
        wd.append([
            l["produit"], l["reference"], l["entrepot"],
            l["quantite"], l["prix_unitaire"], l["valeur"],
        ])
        r = wd.max_row
        wd.cell(row=r, column=4).number_format = FORMAT_ENTIER
        wd.cell(row=r, column=5).number_format = FORMAT_MONTANT
        wd.cell(row=r, column=6).number_format = FORMAT_MONTANT
        for col in range(1, 7):
            wd.cell(row=r, column=col).border = BORDURE

    fin_donnees = wd.max_row
    wd.append(["TOTAL", "", "", "", "", data["total"]])
    r = wd.max_row
    wd.cell(row=r, column=6).number_format = FORMAT_MONTANT
    for col in range(1, 7):
        cell = wd.cell(row=r, column=col)
        cell.font = POLICE_GRAS
        cell.fill = COULEUR_TOTAL
        cell.border = BORDURE

    wd.freeze_panes = "A2"
    wd.auto_filter.ref = f"A1:F{fin_donnees}"
    _ajuster_colonnes(wd)

    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()