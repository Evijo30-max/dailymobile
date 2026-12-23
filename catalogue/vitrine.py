"""Lecture du catalogue pour les pages publiques (prix, états, filtres)."""
from django.db.models import Count, Min, Prefetch, Q

from .models import OffreProduit, Produit, Variante

# Une offre est achetable si elle est active et réellement en stock.
VENDABLE = Q(actif=True) & (
    Q(type_offre='NEUF', quantite_disponible__gt=0)
    | Q(type_offre='OCCASION', id_unite_produit__statut='EN_STOCK')
)


# Même condition, vue depuis Produit.
DISPO = Q(variantes__actif=True, variantes__offres__actif=True) & (
    Q(variantes__offres__type_offre='NEUF', variantes__offres__quantite_disponible__gt=0)
    | Q(variantes__offres__type_offre='OCCASION',
        variantes__offres__id_unite_produit__statut='EN_STOCK')
)


def produits_vitrine():
    return (
        Produit.objects.filter(actif=True, id_marque__actif=True)
        .select_related('id_marque')
        .prefetch_related('categories', Prefetch(
            'variantes',
            queryset=Variante.objects.filter(actif=True).prefetch_related(
                Prefetch('offres', queryset=OffreProduit.objects.filter(VENDABLE)
                         .select_related('id_unite_produit__id_etat_produit').order_by('prix_vente'),
                         to_attr='en_vente')),
            to_attr='variantes_actives'))
        .annotate(
            prix_min=Min('variantes__offres__prix_vente', filter=DISPO),
            nb_offres=Count('variantes__offres', filter=DISPO, distinct=True),
        )
    )


def decorer(produits):
    """Ajoute à chaque produit de quoi remplir sa carte."""
    for p in produits:
        offres = [o for v in p.variantes_actives for o in v.en_vente]
        offres.sort(key=lambda o: o.prix_vente)
        p.meilleure = offres[0] if offres else None
        p.neuf = any(o.type_offre == 'NEUF' for o in offres)
        p.occasion = any(o.type_offre == 'OCCASION' for o in offres)
        p.economie = 0
        if p.meilleure and p.meilleure.prix_compare:
            p.economie = p.meilleure.prix_compare - p.meilleure.prix_vente
        cats = list(p.categories.all())
        p.categorie_nom = cats[0].nom if cats else ''
    return produits


def _cle(nom):
    n = nom.lower()
    if 'stockage' in n or 'capacit' in n:
        return 'Stockage'
    if 'couleur' in n or 'coloris' in n:
        return 'Couleur'
    return None


def choix_fiche(produit):
    """
    Transforme variantes + offres en choix simples pour la fiche :
    axes = [{nom, valeurs}], offres = [{id, prix, attrs…}].
    """
    offres, axes = [], {}
    variantes = produit.variantes.filter(actif=True).prefetch_related(
        Prefetch('offres', queryset=OffreProduit.objects.filter(VENDABLE)
                 .select_related('id_unite_produit__id_etat_produit').order_by('prix_vente'),
                 to_attr='en_vente'),
        'caracteristiques__id_caracteristique')
    fiches = []
    for v in variantes:
        carac = {}
        for c in v.caracteristiques.all():
            unite = c.id_caracteristique.unite or ''
            valeur = c.valeur if not unite or unite.lower() in c.valeur.lower() else f"{c.valeur} {unite}"
            carac[_cle(c.id_caracteristique.nom) or c.id_caracteristique.nom] = valeur
        fiches.append((v, carac))

    a_axes = {k for _, c in fiches for k in ('Stockage', 'Couleur') if c.get(k)}
    # Les variantes restent distinguables : sinon on propose leur nom comme choix.
    signatures = [tuple(c.get(k) for k in sorted(a_axes)) for _, c in fiches]
    par_nom = len(set(signatures)) < len(signatures)

    for v, carac in fiches:
        for o in v.en_vente:
            etat = 'Neuf'
            if o.type_offre == 'OCCASION':
                e = o.id_unite_produit.id_etat_produit
                etat = e.nom if e else 'Occasion'
            attrs = {'État': etat}
            if par_nom:
                attrs['Version'] = v.nom
            else:
                for k in ('Stockage', 'Couleur'):
                    if k in a_axes:
                        attrs[k] = carac.get(k) or 'Non précisé'
            offres.append({
                'id': o.id_offre, 'prix': int(o.prix_vente),
                'compare': int(o.prix_compare) if o.prix_compare else None,
                'type': o.type_offre, 'stock': o.quantite_disponible if o.type_offre == 'NEUF' else 1,
                'attrs': attrs, 'carac': carac, 'variante': v.nom,
            })
    offres.sort(key=lambda o: o['prix'])
    for nom in ('État', 'Stockage', 'Version', 'Couleur'):
        valeurs = []
        for o in offres:
            val = o['attrs'].get(nom)
            if val and val not in valeurs:
                valeurs.append(val)
        if valeurs:
            axes[nom] = valeurs
    return [{'nom': n, 'valeurs': v} for n, v in axes.items()], offres
