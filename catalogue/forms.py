from django import forms
from django.db import transaction
from django.utils.text import slugify

from .models import (
    Caracteristique, Categorie, EtatProduit, Marque, OffreProduit, Produit,
    ProduitCategorie, UniteProduit, Variante, VarianteCaracteristique,
)


def ranger(produit, categories):
    """Remplace les rayons du produit par ceux choisis."""
    ProduitCategorie.objects.filter(id_produit=produit).delete()
    ProduitCategorie.objects.bulk_create(
        ProduitCategorie(id_produit=produit, id_categorie=c) for c in categories)


def slug_unique(modele, nom):
    base = slugify(nom)[:150] or 'article'
    slug, n = base, 2
    while modele.objects.filter(slug=slug).exists():
        slug, n = f"{base}-{n}", n + 1
    return slug


class ProduitForm(forms.ModelForm):
    rayons = forms.ModelMultipleChoiceField(
        Categorie.objects.all(), required=False, label="Catégories",
        widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = Produit
        exclude = ['categories']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields['rayons'].initial = self.instance.categories.all()


class AjoutRapideForm(forms.Form):
    """Un seul écran pour créer le produit, sa version et son offre."""
    produit = forms.ModelChoiceField(
        Produit.objects.order_by('nom'), required=False, label="Produit déjà au catalogue",
        empty_label="— Nouveau produit —",
        help_text="Choisissez-le pour lui ajouter une version ou un appareil d'occasion.")
    nom = forms.CharField(max_length=255, required=False, label="Nom", help_text="Ex. iPhone 13")
    marque = forms.CharField(max_length=100, required=False, help_text="Créée automatiquement si elle n'existe pas.")
    categorie = forms.ModelChoiceField(
        Categorie.objects.filter(actif=True), required=False, label="Catégorie")
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))
    photo = forms.ImageField(required=False)

    type_offre = forms.ChoiceField(
        choices=OffreProduit.TypeOffre.choices, widget=forms.RadioSelect,
        initial='NEUF', label="Neuf ou occasion")
    stockage = forms.CharField(max_length=60, required=False, help_text="Ex. 128 Go")
    couleur = forms.CharField(max_length=60, required=False)
    prix = forms.DecimalField(min_value=0, max_digits=12, decimal_places=0, label="Prix de vente (FCFA)")
    prix_compare = forms.DecimalField(
        min_value=0, max_digits=12, decimal_places=0, required=False,
        label="Prix barré (FCFA)", help_text="Facultatif : prix du neuf ou ancien prix, s'il est réel.")
    quantite = forms.IntegerField(min_value=1, initial=1, required=False, label="Quantité en stock")
    etat = forms.ModelChoiceField(EtatProduit.objects.filter(actif=True), required=False, label="État")
    imei = forms.CharField(max_length=50, required=False, label="IMEI ou n° de série")

    def clean(self):
        d = super().clean()
        if not d.get('produit'):
            for champ in ('nom', 'marque', 'categorie'):
                if not d.get(champ) and champ not in self.errors:
                    self.add_error(champ, "Obligatoire pour un nouveau produit.")
        if d.get('type_offre') == 'OCCASION':
            if not d.get('etat'):
                self.add_error('etat', "Indiquez l'état de l'appareil.")
            if d.get('imei') and UniteProduit.objects.filter(imei=d['imei']).exists():
                self.add_error('imei', "Cet appareil est déjà enregistré.")
        elif not d.get('quantite') and 'quantite' not in self.errors:
            self.add_error('quantite', "Indiquez la quantité.")
        if d.get('prix_compare') and d.get('prix') is not None and d['prix_compare'] < d['prix']:
            self.add_error('prix_compare', "Le prix barré doit être supérieur au prix de vente.")
        return d

    @transaction.atomic
    def enregistrer(self):
        d = self.cleaned_data
        produit = d['produit']
        if not produit:
            marque = Marque.objects.filter(nom__iexact=d['marque'].strip()).first() \
                or Marque.objects.create(nom=d['marque'].strip())
            produit = Produit.objects.create(
                nom=d['nom'], id_marque=marque, description=d['description'] or None,
                slug=slug_unique(Produit, d['nom']), image_file=d['photo'] or None)
            ranger(produit, [d['categorie']])
        elif d['photo']:
            produit.image_file = d['photo']
            produit.save()

        nom_version = ' '.join(x for x in (d['stockage'], d['couleur']) if x) or 'Standard'
        variante = Variante.objects.filter(id_produit=produit, nom__iexact=nom_version).first()
        if not variante:
            variante = Variante.objects.create(id_produit=produit, nom=nom_version)
            for nom, valeur in (('Stockage', d['stockage']), ('Couleur', d['couleur'])):
                if valeur:
                    carac, _ = Caracteristique.objects.get_or_create(nom=nom)
                    VarianteCaracteristique.objects.create(
                        id_variante=variante, id_caracteristique=carac, valeur=valeur)

        unite, quantite = None, d['quantite']
        if d['type_offre'] == 'OCCASION':
            unite = UniteProduit.objects.create(
                id_variante=variante, id_etat_produit=d['etat'], imei=d['imei'] or None)
            quantite = 1
        OffreProduit.objects.create(
            id_variante=variante, id_unite_produit=unite, type_offre=d['type_offre'],
            prix_vente=d['prix'], prix_compare=d['prix_compare'], quantite_disponible=quantite)
        return produit
