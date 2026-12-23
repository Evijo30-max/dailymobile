from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalogue.forms import AjoutRapideForm
from catalogue.models import Categorie, EtatProduit, Produit, Variante

MARQUE_DEMO = 'DEMO-'  # préfixe des SKU : permet de retrouver la démo

# Prix fictifs. (stockage, couleur, prix, prix barré, état ou None si neuf, quantité)
PRODUITS = [
    ('iPhone 13', 'Apple', 'telephones', [
        ('128 Go', 'Bleu', 265000, 420000, 'COMME_NEUF', 1),
        ('128 Go', 'Noir', 235000, 420000, 'BON_ETAT', 1),
        ('256 Go', 'Noir', 310000, None, 'COMME_NEUF', 1),
        ('128 Go', 'Bleu', 420000, None, None, 2)]),
    ('Galaxy A55', 'Samsung', 'android', [('128 Go', 'Noir', 215000, 240000, None, 5)]),
    ('Spark 20', 'Tecno', 'android', [('128 Go', 'Or', 85000, None, None, 5)]),
    ('Redmi Note 13', 'Xiaomi', 'android', [('256 Go', 'Vert', 120000, 135000, None, 5)]),
    ('EliteBook 840 G6', 'HP', 'portables', [('256 Go', '', 190000, None, 'BON_ETAT', 1)]),
    ('MacBook Air M1', 'Apple', 'portables', [('256 Go', 'Gris', 430000, 650000, 'COMME_NEUF', 1)]),
    ('Chargeur USB-C 25 W', 'Samsung', 'accessoires', [('', '', 9000, None, None, 5)]),
]
RAYONS = [
    ('telephones', 'Téléphones', None), ('ordinateurs', 'Ordinateurs', None),
    ('accessoires', 'Accessoires', None), ('android', 'Android', 'telephones'),
    ('portables', 'Portables', 'ordinateurs'), ('fixes', 'Fixes', 'ordinateurs'),
]


class Command(BaseCommand):
    help = "Ajoute des produits de démonstration (ou les masque avec --masquer)."

    def add_arguments(self, parser):
        parser.add_argument('--masquer', action='store_true', help="Masque les produits de démonstration.")

    def handle(self, *args, **options):
        if options['masquer']:
            return self.visibilite(False)
        if not settings.DEBUG:
            raise CommandError("Commande réservée au développement (DEBUG=True).")
        if Variante.objects.filter(sku__startswith=MARQUE_DEMO).exists():
            return self.visibilite(True)
        self.charger()

    @transaction.atomic
    def charger(self):
        rayons = {}
        for slug, nom, parent in RAYONS:
            rayons[slug] = (
                Categorie.objects.filter(slug=slug).first()
                or Categorie.objects.filter(nom__iexact=nom).first()
                or Categorie.objects.create(slug=slug, nom=nom, id_categorie_parent=rayons.get(parent)))
        etats = {
            code: EtatProduit.objects.get_or_create(code=code, defaults={'nom': nom})[0]
            for code, nom in (('COMME_NEUF', 'Comme neuf'), ('BON_ETAT', 'Bon état'))}

        numero = 0
        for nom, marque, rayon, versions in PRODUITS:
            produit = None
            for stockage, couleur, prix, barre, etat, quantite in versions:
                form = AjoutRapideForm({
                    'produit': produit.pk if produit else '', 'nom': nom, 'marque': marque,
                    'categorie': rayons[rayon].pk, 'stockage': stockage, 'couleur': couleur,
                    'type_offre': 'OCCASION' if etat else 'NEUF',
                    'etat': etats[etat].pk if etat else '',
                    'prix': prix, 'prix_compare': barre or '', 'quantite': quantite})
                # Un rayon ou un état désactivé par l'administrateur reste utilisable ici
                form.fields['categorie'].queryset = Categorie.objects.all()
                form.fields['etat'].queryset = EtatProduit.objects.all()
                if not form.is_valid():
                    raise CommandError(f"{nom} : {form.errors.as_text()}")
                produit = form.enregistrer()
            for variante in produit.variantes.all():
                numero += 1
                variante.sku = f"{MARQUE_DEMO}{numero:03d}"
                variante.save()
        self.stdout.write(self.style.SUCCESS(f"{len(PRODUITS)} produits de démonstration ajoutés."))

    def visibilite(self, actif):
        """La base interdit de supprimer un produit : la démo est masquée, pas effacée."""
        ids = Variante.objects.filter(sku__startswith=MARQUE_DEMO).values('id_produit')
        n = Produit.objects.filter(pk__in=ids).update(actif=actif)
        self.stdout.write(self.style.SUCCESS(
            f"{n} produits de démonstration {'affichés' if actif else 'masqués'}."))
