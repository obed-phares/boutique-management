from io import BytesIO
from django.conf import settings
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import os


def generer_facture_pdf(vente):
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # Informations entreprise
    entreprise_nom = "ANDY COMMUNICATION"
    entreprise_telephone = "À compléter"
    entreprise_adresse = "Abidjan, Côte d'Ivoire"

    # Logo optionnel
    logo_path = os.path.join(settings.BASE_DIR, "media", "logo.png")

    y = height - 50

    # En-tête
    if os.path.exists(logo_path):
        try:
            logo = ImageReader(logo_path)
            pdf.drawImage(
                logo,
                40,
                y - 40,
                width=60,
                height=60,
                preserveAspectRatio=True,
                mask='auto'
            )
        except Exception:
            pass

    pdf.setFont("Helvetica-Bold", 18)
    pdf.setFillColor(colors.HexColor("#1a237e"))
    pdf.drawString(120, y, entreprise_nom)

    pdf.setFont("Helvetica", 10)
    pdf.setFillColor(colors.black)
    pdf.drawString(120, y - 18, f"Tél : {entreprise_telephone}")
    pdf.drawString(120, y - 33, entreprise_adresse)

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawRightString(width - 40, y, "FACTURE")

    y -= 80

    # Ligne séparation
    pdf.setStrokeColor(colors.HexColor("#d0d7de"))
    pdf.line(40, y, width - 40, y)
    y -= 25

    # Infos facture
    if vente.client:
        nom = vente.client.nom or ""
        prenom = vente.client.prenom or ""
        client_nom = f"{nom} {prenom}".strip() or "Client non renseigné"
        client_tel = vente.client.telephone or "-"
    else:
        client_nom = "Client non renseigné"
        client_tel = "-"

    pdf.setFont("Helvetica", 11)
    pdf.drawString(40, y, f"Facture N° : {vente.id}")
    pdf.drawRightString(width - 40, y, f"Date : {vente.date_vente.strftime('%d/%m/%Y %H:%M')}")
    y -= 20

    pdf.drawString(40, y, f"Client : {client_nom}")
    pdf.drawRightString(width - 40, y, f"Téléphone : {client_tel}")
    y -= 30

    # En-tête tableau
    pdf.setFillColor(colors.HexColor("#e3f2fd"))
    pdf.rect(40, y - 5, width - 80, 22, fill=1, stroke=0)

    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(45, y + 2, "Produit")
    pdf.drawString(280, y + 2, "Prix U.")
    pdf.drawString(360, y + 2, "Qté")
    pdf.drawString(420, y + 2, "Total")

    y -= 25

    # Lignes produits
    pdf.setFont("Helvetica", 10)

    for ligne in vente.lignes.all():
        if y < 100:
            pdf.showPage()
            y = height - 60

        produit_nom = (ligne.produit.nom or "")[:38]
        prix_u = f"{ligne.prix_unitaire:.2f}"
        quantite = str(ligne.quantite)
        total_ligne_val = ligne.quantite * ligne.prix_unitaire
        total_ligne = f"{total_ligne_val:.2f}"

        pdf.drawString(45, y, produit_nom)
        pdf.drawString(280, y, prix_u)
        pdf.drawString(365, y, quantite)
        pdf.drawString(420, y, total_ligne)

        y -= 20

    y -= 10

    # Ligne séparation
    pdf.line(280, y, width - 40, y)
    y -= 20

    # Totaux
    sous_total = sum((ligne.quantite * ligne.prix_unitaire) for ligne in vente.lignes.all())
    remise = vente.remise or 0
    total = vente.total or 0
    montant_recu = getattr(vente, 'montant_recu', 0) or 0
    monnaie_rendue = getattr(vente, 'monnaie_rendue', 0) or 0

    pdf.setFont("Helvetica", 11)
    pdf.drawString(300, y, f"Sous-total : {sous_total:.2f} FCFA")
    y -= 18
    pdf.drawString(300, y, f"Remise : {remise:.2f} FCFA")
    y -= 18
    pdf.drawString(300, y, f"Montant reçu : {montant_recu:.2f} FCFA")
    y -= 18
    pdf.drawString(300, y, f"Monnaie rendue : {monnaie_rendue:.2f} FCFA")
    y -= 22

    pdf.setFont("Helvetica-Bold", 13)
    pdf.setFillColor(colors.HexColor("#1a237e"))
    pdf.drawString(300, y, f"TOTAL : {total:.2f} FCFA")

    y -= 40

    # Pied de page
    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(40, y, "Merci pour votre confiance.")
    y -= 15
    pdf.drawString(40, y, "Document généré automatiquement par ANDY COMMUNICATION.")

    pdf.showPage()
    pdf.save()

    pdf_file = buffer.getvalue()
    buffer.close()
    return pdf_file


def generer_rapport_pdf(
    ventes,
    total,
    nombre,
    paiements,
    produits,
    top_produits,
    date_debut,
    date_fin
):
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    y = height - 50

    # Titre
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, y, "RAPPORT DES VENTES")
    y -= 25

    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, y, f"Période : du {date_debut} au {date_fin}")
    y -= 30

    # Statistiques générales
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, y, "STATISTIQUES GÉNÉRALES")
    y -= 20

    pdf.setFont("Helvetica", 11)
    pdf.drawString(60, y, f"Nombre de ventes : {nombre}")
    y -= 15
    pdf.drawString(60, y, f"Total des ventes : {total} FCFA")
    y -= 25

    # Paiements
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, y, "RÉPARTITION DES PAIEMENTS")
    y -= 20

    pdf.setFont("Helvetica", 10)
    if paiements:
        for p in paiements:
            if y < 80:
                pdf.showPage()
                y = height - 50

            mode = p.get('mode_paiement', 'Non défini')
            total_mode = p.get('total', 0) or 0
            count_mode = p.get('count', 0) or 0

            pdf.drawString(
                60,
                y,
                f"{mode} : {total_mode} FCFA ({count_mode} vente(s))"
            )
            y -= 14
    else:
        pdf.drawString(60, y, "Aucun paiement sur cette période")
        y -= 14

    y -= 15

    # Top produits
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, y, "TOP PRODUITS")
    y -= 20

    pdf.setFont("Helvetica", 10)
    if top_produits:
        for p in top_produits:
            if y < 80:
                pdf.showPage()
                y = height - 50

            nom_produit = p.get('produit__nom', 'Produit inconnu')
            total_qte = p.get('total_qte', 0) or 0
            pdf.drawString(60, y, f"{nom_produit} : {total_qte} unité(s)")
            y -= 14
    else:
        pdf.drawString(60, y, "Aucun produit vendu")
        y -= 14

    y -= 15

    # Tous les produits vendus
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, y, "PRODUITS VENDUS")
    y -= 20

    pdf.setFont("Helvetica", 10)
    if produits:
        for p in produits:
            if y < 80:
                pdf.showPage()
                y = height - 50

            nom_produit = p.get('produit__nom', 'Produit inconnu')
            total_qte = p.get('total_qte', 0) or 0
            pdf.drawString(60, y, f"{nom_produit} : {total_qte} unité(s)")
            y -= 12
    else:
        pdf.drawString(60, y, "Aucun produit vendu")
        y -= 12

    y -= 20

    # Détails des ventes
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, y, "DÉTAILS DES VENTES")
    y -= 20

    pdf.setFont("Helvetica", 9)

    if ventes:
        for vente in ventes:
            if y < 100:
                pdf.showPage()
                y = height - 50

            if vente.client:
                nom = vente.client.nom or ""
                prenom = vente.client.prenom or ""
                client_nom = f"{nom} {prenom}".strip() or "Client non renseigné"
            else:
                client_nom = "Client non renseigné"

            pdf.setFont("Helvetica-Bold", 9)
            pdf.drawString(
                50,
                y,
                f"Vente #{vente.id} | Client : {client_nom} | {vente.total} FCFA | {vente.date_vente.strftime('%d/%m/%Y %H:%M')}"
            )
            y -= 14

            pdf.setFont("Helvetica", 9)
            for ligne in vente.lignes.all():
                if y < 80:
                    pdf.showPage()
                    y = height - 50

                total_ligne = ligne.quantite * ligne.prix_unitaire
                pdf.drawString(
                    70,
                    y,
                    f"- {ligne.produit.nom} | Qté : {ligne.quantite} | PU : {ligne.prix_unitaire} | Total : {total_ligne}"
                )
                y -= 12

            y -= 8
    else:
        pdf.drawString(60, y, "Aucune vente sur cette période")

    pdf.save()
    pdf_data = buffer.getvalue()
    buffer.close()
    return pdf_data