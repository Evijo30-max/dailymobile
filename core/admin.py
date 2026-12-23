from django import forms
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html

from .models import Annonce, Banniere, DemandeReprise, Engagement, ParametresSite

admin.site.site_header = "Administration Daily Mobile"
admin.site.site_title = "Daily Mobile"
admin.site.index_title = "Tableau de bord"

COULEUR = forms.TextInput(attrs={'type': 'color', 'style': 'width:64px;height:38px;padding:2px'})
PLANNING = ('Affichage', {'fields': ('actif', 'ordre', ('debut', 'fin'))})


class CouleurMixin:
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name.startswith('couleur_'):
            kwargs['widget'] = COULEUR
        return super().formfield_for_dbfield(db_field, request, **kwargs)


@admin.register(ParametresSite)
class ParametresSiteAdmin(CouleurMixin, admin.ModelAdmin):
    fieldsets = (
        ('Identité', {'fields': ('nom', 'slogan', 'logo', ('couleur_principale', 'couleur_accent'))}),
        ('Contact', {'fields': ('telephone', 'whatsapp', 'email', 'adresse', 'horaires')}),
        ('Réseaux sociaux', {'fields': ('facebook', 'instagram', 'tiktok')}),
        ('Promesses affichées sur les fiches produit', {'fields': ('garantie', 'info_livraison', 'info_retour')}),
        ('Pages', {'fields': ('afficher_reparation', 'afficher_reprise')}),
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        ParametresSite.charger()
        return redirect(reverse('admin:core_parametressite_change', args=[1]))


@admin.register(Annonce)
class AnnonceAdmin(admin.ModelAdmin):
    list_display = ('texte', 'texte_fort', 'lien', 'ordre', 'actif')
    list_editable = ('texte_fort', 'lien', 'ordre', 'actif')
    fieldsets = ((None, {'fields': ('texte', 'texte_fort', 'lien')}), PLANNING)


@admin.register(Banniere)
class BanniereAdmin(CouleurMixin, admin.ModelAdmin):
    list_display = ('apercu', 'titre', 'emplacement', 'ordre', 'actif')
    list_display_links = ('apercu', 'titre')
    list_editable = ('ordre', 'actif')
    list_filter = ('emplacement', 'actif')
    fieldsets = (
        (None, {'fields': ('emplacement', 'titre', 'texte', 'bouton', 'lien')}),
        ('Visuel', {'fields': ('image', 'couleur_fond', 'texte_clair')}),
        PLANNING,
    )

    @admin.display(description='Aperçu')
    def apercu(self, obj):
        img = format_html('<img src="{}" style="height:44px">', obj.image.url) if obj.image else ''
        return format_html(
            '<span style="display:inline-flex;width:84px;height:48px;border-radius:8px;'
            'align-items:center;justify-content:center;background:{}">{}</span>', obj.couleur_fond, img)


@admin.register(Engagement)
class EngagementAdmin(admin.ModelAdmin):
    list_display = ('titre', 'texte', 'icone', 'ordre', 'actif')
    list_editable = ('texte', 'icone', 'ordre', 'actif')
    fieldsets = ((None, {'fields': ('icone', 'titre', 'texte')}), PLANNING)


@admin.register(DemandeReprise)
class DemandeRepriseAdmin(admin.ModelAdmin):
    list_display = ('reference', 'marque', 'modele', 'etat', 'nom_client', 'telephone',
                    'prix_propose', 'statut', 'date_creation')
    list_editable = ('prix_propose', 'statut')
    list_filter = ('statut', 'etat')
    search_fields = ('reference', 'nom_client', 'telephone', 'modele')
    readonly_fields = ('reference', 'date_creation')
