from io import BytesIO
from datetime import datetime

from django.core.files.base import ContentFile
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas


def format_fcfa(value):
    try:
        return f"{float(value):,.0f}".replace(",", " ") + " FCFA"
    except Exception:
        return f"{value} FCFA"


def generer_pdf_pret(pret, role='source'):
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    y = height - 50

    pdf.setFont("Helvetica-Bold", 16)
    pdf.setFillColor(colors.darkblue)
    pdf.drawString(50, y, "JUSTIFICATIF DE PRÊT INTER-AGENCES")

    y -= 30

    pdf.setFont("Helvetica", 10)
    pdf.setFillColor(colors.black)
    pdf.drawString(50, y, "Document officiel généré automatiquement")
    y -= 25

    pdf.line(50, y, width - 50, y)
    y -= 25

    lignes = [
        ("Référence", pret.reference or "Non définie"),
        ("Agence source", pret.agence_source.nom if pret.agence_source else "Non renseignée"),
        ("Agence destination", pret.agence_destination.nom if pret.agence_destination else "Non renseignée"),
        ("Opérateur", pret.operateur),
        ("Montant", format_fcfa(pret.montant)),
        ("Statut", pret.get_statut_display() if hasattr(pret, 'get_statut_display') else pret.statut),
        ("Date création", pret.date_creation.strftime('%d/%m/%Y %H:%M') if pret.date_creation else "Non renseignée"),
        ("Date validation", pret.date_validation.strftime('%d/%m/%Y %H:%M') if pret.date_validation else "Non validé"),
        ("Motif", pret.motif or "Aucun motif"),
        ("Émetteur", pret.utilisateur_source.username if pret.utilisateur_source else "Non renseigné"),
        ("Récepteur", pret.utilisateur_destination.username if pret.utilisateur_destination else "Non renseigné"),
        ("Version document", "Agence source" if role == 'source' else "Agence destination"),
    ]

    for label, valeur in lignes:
        if y < 60:
            pdf.showPage()
            pdf.setFont("Helvetica", 11)
            y = height - 50

        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(50, y, f"{label} :")
        pdf.setFont("Helvetica", 11)
        pdf.drawString(200, y, str(valeur))
        y -= 22

    y -= 10
    pdf.line(50, y, width - 50, y)
    y -= 20

    pdf.setFont("Helvetica-Oblique", 10)
    pdf.drawString(50, y, "Document généré automatiquement par le système.")
    y -= 15
    pdf.drawString(50, y, "Aucune signature n'est requise.")

    y -= 15
    pdf.drawString(50, y, f"Généré le : {datetime.now().strftime('%d/%m/%Y %H:%M')}")

    pdf.showPage()
    pdf.save()

    pdf_file = buffer.getvalue()
    buffer.close()

    reference = pret.reference or "pret"
    return ContentFile(pdf_file, name=f"{reference}_{role}.pdf")


def generer_pdf_point_journalier(point):
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    margin_left = 45
    margin_right = width - 45
    y = height - 45

    # En-tête
    pdf.setFillColor(colors.HexColor("#0D47A1"))
    pdf.rect(0, height - 90, width, 90, fill=1, stroke=0)

    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(margin_left, height - 38, "ANDY COMMUNICATION")

    pdf.setFont("Helvetica", 10)
    pdf.drawString(margin_left, height - 58, "Document officiel de contrôle journalier")

    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawRightString(margin_right, height - 38, "POINT JOURNALIER")

    y = height - 120

    # Infos générales
    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(margin_left, y, "Informations générales")
    y -= 18

    infos = [
        ("Agence", point.agence.nom if point.agence else "Non renseignée"),
        ("Utilisateur", point.utilisateur.username if point.utilisateur else "Non renseigné"),
        ("Date du point", point.date_point.strftime('%d/%m/%Y') if point.date_point else "Non renseignée"),
        ("Date génération", datetime.now().strftime('%d/%m/%Y %H:%M')),
    ]

    for label, value in infos:
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(margin_left, y, f"{label} :")
        pdf.setFont("Helvetica", 10)
        pdf.drawString(155, y, str(value))
        y -= 16

    y -= 15

    # Tableau montants
    table_x = margin_left
    table_width = margin_right - margin_left
    row_h = 24
    col1_w = 250
    col2_w = table_width - col1_w

    rows = [
        ("MTN", point.mtn),
        ("Orange", point.orange),
        ("Moov", point.moov),
        ("Wave", point.wave),
        ("Espèces", point.especes),
        ("Fonds total", point.fonds_total),
        ("Prêts envoyés", point.prets_envoyes),
        ("Prêts reçus", point.prets_recus),
        ("Ajouts de fonds", getattr(point, 'ajouts_fonds', 0)),
        ("Fonds corrigé", point.fonds_corrige),
        ("Fonds veille", point.fonds_veille),
        ("Écart", point.ecart),
    ]

    pdf.setFillColor(colors.HexColor("#E3F2FD"))
    pdf.rect(table_x, y - row_h, table_width, row_h, fill=1, stroke=0)

    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(table_x + 8, y - 16, "Élément")
    pdf.drawString(table_x + col1_w + 8, y - 16, "Montant")
    y -= row_h

    for index, (label, value) in enumerate(rows):
        if y < 120:
            pdf.showPage()
            y = height - 60

        if label in ["Fonds total", "Fonds corrigé", "Écart"]:
            pdf.setFillColor(colors.HexColor("#F5F5F5"))
            pdf.rect(table_x, y - row_h, table_width, row_h, fill=1, stroke=0)

        pdf.setStrokeColor(colors.HexColor("#BDBDBD"))
        pdf.rect(table_x, y - row_h, table_width, row_h, fill=0, stroke=1)
        pdf.line(table_x + col1_w, y, table_x + col1_w, y - row_h)

        pdf.setFillColor(colors.black)
        pdf.setFont("Helvetica-Bold" if label in ["Fonds total", "Fonds corrigé", "Écart"] else "Helvetica", 10)
        pdf.drawString(table_x + 8, y - 16, label)

        pdf.setFont("Helvetica-Bold" if label in ["Fonds total", "Fonds corrigé", "Écart"] else "Helvetica", 10)
        pdf.drawRightString(table_x + table_width - 8, y - 16, format_fcfa(value))

        y -= row_h

    y -= 25

    # Statut
    statut = point.get_statut_display() if hasattr(point, 'get_statut_display') else point.statut
    statut_key = point.statut

    if statut_key == "juste":
        statut_color = colors.HexColor("#2E7D32")
    elif statut_key == "surplus":
        statut_color = colors.HexColor("#EF6C00")
    else:
        statut_color = colors.HexColor("#C62828")

    pdf.setFillColor(statut_color)
    pdf.roundRect(margin_left, y - 28, 180, 28, 8, fill=1, stroke=0)

    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(margin_left + 12, y - 18, f"STATUT : {str(statut).upper()}")

    y -= 55

    # Commentaire
    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(margin_left, y, "Commentaire :")
    y -= 18

    pdf.setFont("Helvetica", 10)
    commentaire = point.commentaire or "Aucun commentaire"
    pdf.drawString(margin_left, y, str(commentaire)[:100])
    y -= 40

    # Signatures
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(margin_left, y, "Signature Agent")
    pdf.drawString(340, y, "Signature Responsable")

    y -= 45
    pdf.line(margin_left, y, 220, y)
    pdf.line(340, y, margin_right, y)

    # Pied de page
    pdf.setFont("Helvetica-Oblique", 8)
    pdf.setFillColor(colors.grey)
    pdf.drawString(margin_left, 35, "Document généré automatiquement par la plateforme.")
    pdf.drawRightString(margin_right, 35, f"Page {pdf.getPageNumber()}")

    pdf.showPage()
    pdf.save()

    pdf_file = buffer.getvalue()
    buffer.close()

    return pdf_file