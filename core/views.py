from django.contrib import messages
from django.db.models import Count, F, Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views import View

from catalogue.models import Marque
from catalogue.vitrine import decorer, produits_vitrine

from .forms import RepriseForm
from .models import Banniere, Engagement


class AccueilView(View):
    def get(self, request):
        # Anciennes adresses : /?categorie=… menait au catalogue
        if request.GET.get('categorie') or request.GET.get('marque'):
            return redirect(f"{reverse('web-catalogue')}?{request.GET.urlencode()}")

        dispo = produits_vitrine().filter(nb_offres__gt=0)
        promos = dispo.filter(
            variantes__offres__actif=True,
            variantes__offres__prix_compare__gt=F('variantes__offres__prix_vente'))
        onglets = [
            ('Nouveautés', 'tri=recents', decorer(list(dispo.order_by('-date_creation')[:10]))),
            ('Bonnes affaires', 'promo=1', decorer(list(promos.order_by('prix_min')[:10]))),
            ('Petits prix', 'tri=prix', decorer(list(dispo.order_by('prix_min')[:10]))),
        ]
        bannieres = Banniere.visibles()
        return render(request, 'core/accueil.html', {
            'principales': bannieres.filter(emplacement='PRINCIPALE'),
            'secondaires': bannieres.filter(emplacement='SECONDAIRE'),
            'engagements': Engagement.visibles(),
            'onglets': [o for o in onglets if o[2]],
            'marques': Marque.objects.filter(actif=True).annotate(
                n=Count('produits', filter=Q(produits__actif=True))).filter(n__gt=0).order_by('-n', 'nom')[:12],
        })


class RepriseView(View):
    def get(self, request):
        initial = {}
        if hasattr(request.user, 'prenom'):
            initial = {'nom_client': f"{request.user.prenom} {request.user.nom}",
                       'telephone': request.user.telephone}
        return render(request, 'core/reprise.html', {'form': RepriseForm(initial=initial)})

    def post(self, request):
        form = RepriseForm(request.POST)
        if not form.is_valid():
            return render(request, 'core/reprise.html', {'form': form})
        demande = form.save()
        messages.success(
            request, f"Demande {demande.reference} envoyée. Nous vous appelons avec une offre.")
        return redirect('web-reprise')
