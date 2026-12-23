import re

from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()

ICONES = {
    'search': '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
    'cart': '<path d="M3 4h2l2.4 11h10.2L20 7.5H6"/><circle cx="9" cy="19.5" r="1.4"/><circle cx="16.5" cy="19.5" r="1.4"/>',
    'user': '<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5c1-4 4-5.5 7.5-5.500s6.5 1.5 7.5 5.5"/>',
    'box': '<path d="M4 8v9l8 4 8-4V8l-8-4z"/><path d="m4 8 8 4 8-4M12 12v9"/>',
    'swap': '<path d="M4 9h13l-3.5-3.500M20 15H7l3.5 3.5"/>',
    'wrench': '<path d="M14.5 6.500a4.5 4.5 0 0 1 5.3-1.200l-2.8 2.8 1.9 1.9 2.8-2.800a4.5 4.5 0 0 1-6 5.600l-7 7a2.1 2.1 0 0 1-3-3l7-7a4.5 4.5 0 0 1 1.8-3.300z"/>',
    'home': '<path d="m4 11 8-7 8 7v9h-5.500v-5.500h-5V20H4z"/>',
    'grid': '<rect x="4" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.5"/>',
    'menu': '<path d="M4 7h16M4 12h16M4 17h10"/>',
    'close': '<path d="m6 6 12 12M18 6 6 18"/>',
    'chevron': '<path d="m9 6 6 6-6 6"/>',
    'down': '<path d="m6 9 6 6 6-6"/>',
    'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>',
    'filter': '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    'shield': '<path d="M12 3.5 5 6v5.500c0 4.5 3 7.5 7 9 4-1.5 7-4.5 7-9V6z"/><path d="m9 12 2.2 2.200L15.2 10"/>',
    'truck': '<path d="M3 6.500h11v10H3zM14 10h4l3 3.200v3.300h-7"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/>',
    'store': '<path d="M4 10v10h16V10M3 10l2-6h14l2 6c0 3-4.5 3-4.5 0 0 3-4.5 3-4.5 0 0 3-4.5 3-4.5 0C7.5 13 3 13 3 10zM10 20v-5h4v5"/>',
    'chat': '<path d="M4 5h16v11H10l-4 4v-4H4z"/>',
    'card': '<rect x="3" y="6" width="18" height="12.5" rx="2"/><path d="M3 10.500h18"/>',
    'moon': '<path d="M20 14.500A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.500z"/>',
    'phone': '<rect x="7" y="3" width="10" height="18" rx="2.2"/><path d="M11 18h2"/>',
    'laptop': '<rect x="5" y="5" width="14" height="10" rx="1.5"/><path d="M2.5 19h19"/>',
    'headset': '<path d="M5 15v-3a7 7 0 0 1 14 0v3"/><rect x="3.5" y="14" width="4" height="6" rx="1.5"/><rect x="16.5" y="14" width="4" height="6" rx="1.5"/>',
}


@register.simple_tag
def icone(nom, taille=22):
    corps = ICONES.get(nom, ICONES['grid'])
    return format_html(
        '<svg width="{0}" height="{0}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{1}</svg>',
        taille, mark_safe(corps))


@register.filter
def icone_categorie(categorie):
    """Icône probable d'après le nom de la catégorie."""
    nom = str(categorie or '').lower()
    if re.search(r'ordinateur|laptop|pc|mac|portable', nom) and 't\u00e9l\u00e9phone' not in nom:
        return 'laptop'
    if re.search(r'accessoire|audio|casque|\u00e9couteur|ecouteur', nom):
        return 'headset'
    if re.search(r't\u00e9l\u00e9phone|telephone|smartphone|tablette|iphone|android', nom):
        return 'phone'
    return 'grid'


@register.filter
def fcfa(valeur):
    """250000.00 -> 250 000 FCFA"""
    if valeur in (None, ''):
        return ''
    return f"{round(float(valeur)):,}".replace(',', '\u202f') + '\u00a0FCFA'


@register.simple_tag(takes_context=True)
def url_avec(context, **modifs):
    """Reconstruit l'URL courante en changeant certains filtres (None = retirer)."""
    params = context['request'].GET.copy()
    if 'page' not in modifs:
        params.pop('page', None)
    for cle, val in modifs.items():
        if val in (None, ''):
            params.pop(cle, None)
        else:
            params[cle] = val
    q = params.urlencode()
    return f"?{q}" if q else "?"


@register.simple_tag
def tableau_de_bord():
    """Chiffres à traiter, affichés sur l'accueil de l'administration."""
    from django.urls import reverse
    from catalogue.models import OffreProduit
    from core.models import DemandeReprise
    from orders.models import Commande
    from repairs.models import Reparation

    def lien(nom, filtre):
        return f"{reverse(f'admin:{nom}_changelist')}?{filtre}"

    return [
        ('Commandes à encaisser', Commande.objects.filter(statut='EN_ATTENTE_PAIEMENT').count(),
         lien('orders_commande', 'statut__exact=EN_ATTENTE_PAIEMENT')),
        ('Réparations reçues', Reparation.objects.filter(statut='RECUE').count(),
         lien('repairs_reparation', 'statut__exact=RECUE')),
        ('Reprises à chiffrer', DemandeReprise.objects.filter(statut='NOUVELLE').count(),
         lien('core_demandereprise', 'statut__exact=NOUVELLE')),
        ('Offres neuves épuisées',
         OffreProduit.objects.filter(actif=True, type_offre='NEUF', quantite_disponible=0).count(),
         lien('catalogue_offreproduit', 'type_offre__exact=NEUF&quantite_disponible__exact=0')),
    ]
