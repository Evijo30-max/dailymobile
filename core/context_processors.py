from django.db.models import Prefetch, Sum

from catalogue.models import Categorie
from orders.models import LignePanier
from users.models import Utilisateur

from .models import Annonce, ParametresSite


def site(request):
    """Données communes à toutes les pages publiques."""
    if request.path.startswith(('/admin/', '/api/')):
        return {}
    sous = Categorie.objects.filter(actif=True).order_by('nom')
    menu = (
        Categorie.objects
        .filter(actif=True, id_categorie_parent__isnull=True)
        .prefetch_related(Prefetch('sous_categories', queryset=sous, to_attr='enfants'))
        .order_by('nom')
    )
    nb = 0
    if isinstance(getattr(request, 'user', None), Utilisateur):
        nb = LignePanier.objects.filter(
            id_panier__id_utilisateur=request.user, id_panier__statut='ACTIF',
        ).aggregate(n=Sum('quantite'))['n'] or 0
    return {
        'boutique': ParametresSite.charger(),
        'annonces': Annonce.visibles(),
        'menu_categories': menu,
        'panier_nb': nb,
        'est_client': isinstance(getattr(request, 'user', None), Utilisateur),
    }
