from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError
from django.shortcuts import redirect, render
from django.urls import path

from .forms import AjoutRapideForm, ProduitForm, ranger
from .models import (
    Marque, Categorie, Produit,
    Variante, Caracteristique,
    EtatProduit, EmplacementStock, OffreProduit, UniteProduit
)


class VarianteInline(admin.TabularInline):
    model = Variante
    extra = 1
    fields = ('nom', 'sku', 'actif')
    show_change_link = True


class OffreInline(admin.TabularInline):
    model = OffreProduit
    extra = 1
    fields = ('type_offre', 'prix_vente', 'prix_compare', 'quantite_disponible', 'actif')
    show_change_link = True


@admin.register(Marque)
class MarqueAdmin(admin.ModelAdmin):
    list_display = ('nom', 'actif', 'date_creation')
    list_filter = ('actif',)
    search_fields = ('nom',)
    list_editable = ('actif',)


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ('nom', 'slug', 'actif')
    list_filter = ('actif',)
    search_fields = ('nom', 'slug')
    prepopulated_fields = {'slug': ('nom',)}
    list_editable = ('actif',)


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    form = ProduitForm
    list_display = ('nom', 'id_marque', 'slug', 'actif', 'date_creation')
    list_filter = ('actif', 'id_marque')
    search_fields = ('nom', 'slug')
    prepopulated_fields = {'slug': ('nom',)}
    list_editable = ('actif',)
    inlines = [VarianteInline]
    autocomplete_fields = ['id_marque']

    def get_urls(self):
        return [
            path('ajout-rapide/', self.admin_site.admin_view(self.ajout_rapide),
                 name='catalogue_produit_ajout_rapide'),
            *super().get_urls(),
        ]

    def ajout_rapide(self, request):
        if not self.has_add_permission(request):
            raise PermissionDenied
        form = AjoutRapideForm(request.POST or None, request.FILES or None)
        if request.method == 'POST' and form.is_valid():
            try:
                produit = form.enregistrer()
            except IntegrityError:
                form.add_error(None, "Enregistrement refusé : cet IMEI existe déjà ou une valeur est incohérente.")
            else:
                self.message_user(request, f"« {produit.nom} » est en ligne.", messages.SUCCESS)
                if 'encore' in request.POST:
                    return redirect(f"{request.path}?produit={produit.pk}")
                return redirect('admin:catalogue_produit_changelist')
        elif request.method == 'GET' and request.GET.get('produit', '').isdigit():
            form = AjoutRapideForm(initial={'produit': request.GET['produit']})
        return render(request, 'admin/catalogue/ajout_rapide.html', {
            **self.admin_site.each_context(request), 'form': form,
            'title': 'Ajouter un produit', 'opts': self.model._meta,
        })

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        ranger(form.instance, form.cleaned_data['rayons'])

    fieldsets = (
        (None, {
            'fields': ('nom', 'id_marque', 'rayons', 'slug', 'description', 'actif')
        }),
        ('Image', {
            'fields': ('image_file', 'image_url'),
            'description': 'Uploadez un fichier OU collez une URL directe (jpg/png). Le fichier a la priorité.',
        }),
    )


@admin.register(Variante)
class VarianteAdmin(admin.ModelAdmin):
    list_display = ('nom', 'id_produit', 'sku', 'actif')
    list_filter = ('actif',)
    search_fields = ('nom', 'sku', 'id_produit__nom')
    list_editable = ('actif',)
    inlines = [OffreInline]
    autocomplete_fields = ['id_produit']


@admin.register(Caracteristique)
class CaracteristiqueAdmin(admin.ModelAdmin):
    list_display = ('nom', 'unite', 'actif')
    search_fields = ('nom',)
    list_editable = ('actif',)


@admin.register(EtatProduit)
class EtatProduitAdmin(admin.ModelAdmin):
    list_display = ('code', 'nom', 'actif')
    search_fields = ('code', 'nom')          # ← ajouté
    list_editable = ('actif',)


@admin.register(EmplacementStock)
class EmplacementStockAdmin(admin.ModelAdmin):
    list_display = ('nom', 'actif')
    search_fields = ('nom',)                 # ← ajouté
    list_editable = ('actif',)


@admin.register(OffreProduit)
class OffreProduitAdmin(admin.ModelAdmin):
    list_display = ('id_offre', 'id_variante', 'type_offre', 'prix_vente', 'quantite_disponible', 'actif')
    list_filter = ('type_offre', 'actif', ('quantite_disponible', admin.AllValuesFieldListFilter))
    search_fields = ('id_variante__nom', 'id_variante__sku')
    list_editable = ('prix_vente', 'quantite_disponible', 'actif')
    autocomplete_fields = ['id_variante', 'id_unite_produit']


@admin.register(UniteProduit)
class UniteProduitAdmin(admin.ModelAdmin):
    list_display = ('id_unite_produit', 'id_variante', 'imei', 'numero_serie', 'statut', 'id_etat_produit')
    list_filter = ('statut', 'id_etat_produit')
    search_fields = ('imei', 'numero_serie')
    autocomplete_fields = ['id_variante', 'id_etat_produit', 'id_emplacement_stock']
