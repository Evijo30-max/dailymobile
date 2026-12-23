from django.shortcuts import render, redirect
from django.contrib import messages
from django.views import View
from django.utils import timezone
import re
import uuid

from users.models import Utilisateur
from .models import Reparation, AppareilReparation


class DemandeReparationWebView(View):
    def get(self, request):
        return render(request, 'repairs/demande.html')

    def post(self, request):
        nom = request.POST.get('nom_client', '').strip()
        telephone = request.POST.get('telephone_client', '').strip()
        email = request.POST.get('email_client', '').strip() or None
        marque = request.POST.get('marque', '').strip()
        modele = request.POST.get('modele', '').strip()
        motif = request.POST.get('motif_depot', '').strip()
        etat = request.POST.get('etat_physique_entree', '').strip() or "Non précisé"
        type_prise = request.POST.get('type_prise_en_charge', 'DEPOT')

        if not all([nom, telephone, marque, modele, motif]):
            messages.error(request, "Veuillez remplir tous les champs obligatoires.")
            return render(request, 'repairs/demande.html')

        reference = f"REP-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        reparation = Reparation.objects.create(
            id_utilisateur=request.user if isinstance(request.user, Utilisateur) else None,
            reference=reference,
            nom_client=nom,
            telephone_client=telephone,
            email_client=email,
            source_demande='SITE_WEB',
            type_prise_en_charge=type_prise,
            statut='RECUE',
        )

        AppareilReparation.objects.create(
            id_reparation=reparation,
            marque=marque,
            modele=modele,
            etat_physique_entree=etat,
            motif_depot=motif,
        )

        messages.success(
            request,
            f"Demande enregistrée. Référence : {reference}. "
            "Nous vous contacterons bientôt."
        )
        return redirect('web-suivi-reparation')


ETAPES = [
    ('Reçue', {'RECUE'}),
    ('Diagnostic', {'DIAGNOSTIC'}),
    ('Devis', {'DEVIS_EN_ATTENTE', 'DEVIS_ENVOYE', 'DEVIS_ACCEPTE', 'DEVIS_REFUSE'}),
    ('Réparation', {'EN_REPARATION', 'TEST'}),
    ('Prête', {'PRETE', 'EN_ATTENTE_RESTITUTION'}),
    ('Restituée', {'RESTITUEE'}),
]


class SuiviReparationWebView(View):
    """Suivi d'un dossier : il faut la référence ET le téléphone du client."""
    def get(self, request):
        return render(request, 'repairs/suivi.html')

    def post(self, request):
        reference = request.POST.get('reference', '').strip().upper()
        telephone = re.sub(r'\D', '', request.POST.get('telephone', ''))[-9:]
        dossier = Reparation.objects.filter(reference=reference).first()
        if dossier and len(telephone) == 9 and \
                re.sub(r'\D', '', dossier.telephone_client)[-9:] == telephone:
            rang = next((i for i, (_, st) in enumerate(ETAPES) if dossier.statut in st), -1)
            return render(request, 'repairs/suivi.html', {
                'dossier': dossier,
                'appareil': AppareilReparation.objects.filter(id_reparation=dossier).first(),
                'etapes': [(nom, 'fait' if i < rang else 'encours' if i == rang else '')
                           for i, (nom, _) in enumerate(ETAPES)] if rang >= 0 else [],
            })
        messages.error(request, "Aucun dossier ne correspond à cette référence et ce numéro.")
        return render(request, 'repairs/suivi.html', {'reference': reference})
