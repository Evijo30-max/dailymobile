import re

from django.core.paginator import Paginator
from django.db.models import F, Q
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.urls import reverse
from django.views import View
from rest_framework import generics
from rest_framework.permissions import AllowAny

from core.templatetags.boutique import fcfa
from .models import Categorie, Marque, OffreProduit, Produit, Variante
from .vitrine import VENDABLE, choix_fiche, decorer, produits_vitrine
from .serializers import ProduitListSerializer, ProduitDetailSerializer


# =========================
# API
# =========================

class ProduitListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ProduitListSerializer

    def get_queryset(self):
        return (
            Produit.objects
            .filter(actif=True)
            .select_related('id_marque')
            .order_by('nom')
        )


class ProduitDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = ProduitDetailSerializer
    lookup_field = 'slug'

    def get_queryset(self):
        return (
            Produit.objects
            .filter(actif=True)
            .select_related('id_marque')
            .prefetch_related(
                'categories',
                'variantes__offres',
                'variantes__caracteristiques__id_caracteristique',
            )
        )


# =========================
# Pages web
# =========================

TRIS = {
    'recents': ('Nouveautés', ['-date_creation']),
    'prix': ('Prix croissant', [F('prix_min').asc(nulls_last=True), 'nom']),
    '-prix': ('Prix décroissant', [F('prix_min').desc(nulls_last=True), 'nom']),
    'nom': ('Nom A–Z', ['nom']),
}


def entier(valeur):
    chiffres = re.sub(r'\D', '', valeur or '')
    return int(chiffres[:12]) if chiffres else None


class CatalogueListWebView(View):
    def get(self, request):
        g = request.GET
        produits = produits_vitrine()

        # Rayon
        categorie = None
        if g.get('categorie'):
            categorie = get_object_or_404(
                Categorie.objects.select_related('id_categorie_parent'),
                slug=g['categorie'], actif=True)
            ids = [categorie.pk, *categorie.sous_categories.filter(actif=True).values_list('pk', flat=True)]
            produits = produits.filter(pk__in=Produit.objects.filter(categories__in=ids).values('pk'))
        base = categorie.id_categorie_parent or categorie if categorie else None
        sous_categories = base.sous_categories.filter(actif=True) if base else []

        # Recherche : chaque mot doit être trouvé quelque part
        q = g.get('q', '').strip()[:80]
        for mot in q.split():
            produits = produits.filter(
                Q(nom__icontains=mot) | Q(id_marque__nom__icontains=mot)
                | Q(pk__in=Variante.objects.filter(nom__icontains=mot).values('id_produit')))

        marques = Marque.objects.filter(
            actif=True, pk__in=produits.order_by().values('id_marque')).order_by('nom')

        marque = None
        if entier(g.get('marque')):
            marque = get_object_or_404(Marque, pk=entier(g['marque']), actif=True)
            produits = produits.filter(id_marque=marque)

        # Filtres portant sur les offres en vente
        offres = OffreProduit.objects.filter(VENDABLE, id_variante__actif=True)
        filtre_offre = False
        type_offre = g.get('type') if g.get('type') in ('NEUF', 'OCCASION') else ''
        pmin, pmax, promo = entier(g.get('min')), entier(g.get('max')), g.get('promo') == '1'
        if type_offre:
            offres, filtre_offre = offres.filter(type_offre=type_offre), True
        if pmin:
            offres, filtre_offre = offres.filter(prix_vente__gte=pmin), True
        if pmax:
            offres, filtre_offre = offres.filter(prix_vente__lte=pmax), True
        if promo:
            offres, filtre_offre = offres.filter(prix_compare__gt=F('prix_vente')), True
        if filtre_offre:
            produits = produits.filter(pk__in=offres.values('id_variante__id_produit'))

        tri = g.get('tri') if g.get('tri') in TRIS else 'recents'
        page = Paginator(produits.order_by(*TRIS[tri][1]), 24).get_page(g.get('page'))
        decorer(page.object_list)

        return render(request, 'catalogue/liste.html', {
            'page': page, 'q': q, 'tri': tri, 'tris': [(k, v[0]) for k, v in TRIS.items()],
            'categorie': categorie, 'rayon': base, 'sous_categories': sous_categories,
            'marques': marques, 'marque': marque,
            'type_offre': type_offre, 'pmin': pmin, 'pmax': pmax, 'promo': promo,
            'filtres_actifs': any([marque, type_offre, pmin, pmax, promo]),
        })


class CatalogueDetailWebView(View):
    def get(self, request, slug):
        produit = get_object_or_404(
            Produit.objects.filter(actif=True).select_related('id_marque')
            .prefetch_related('categories'), slug=slug)
        axes, offres = choix_fiche(produit)
        categories = list(produit.categories.all())
        similaires = decorer(list(
            produits_vitrine().filter(
                pk__in=Produit.objects.filter(categories__in=categories).values('pk'),
                nb_offres__gt=0)
            .exclude(pk=produit.pk).order_by('-date_creation')[:8]))
        return render(request, 'catalogue/detail.html', {
            'produit': produit, 'axes': axes, 'offres': offres,
            'depart': offres[0] if offres else None,
            'categorie': categories[0] if categories else None,
            'similaires': similaires,
        })


class SuggestionsView(View):
    """Résultats affichés sous la barre de recherche pendant la saisie."""
    def get(self, request):
        q = request.GET.get('q', '').strip()[:60]
        if len(q) < 2:
            return JsonResponse({'produits': [], 'rayons': []})
        produits = produits_vitrine()
        for mot in q.split():
            produits = produits.filter(Q(nom__icontains=mot) | Q(id_marque__nom__icontains=mot))
        rayons = Categorie.objects.filter(actif=True, nom__icontains=q)[:4]
        return JsonResponse({
            'produits': [{
                'nom': p.nom, 'marque': p.id_marque.nom, 'image': p.image_display_url,
                'prix': fcfa(p.prix_min) if p.prix_min is not None else '',
                'url': reverse('web-produit-detail', args=[p.slug]),
            } for p in produits.order_by('nom')[:6]],
            'rayons': [{'nom': c.nom, 'url': f"{reverse('web-catalogue')}?categorie={c.slug}"} for c in rayons],
        })
