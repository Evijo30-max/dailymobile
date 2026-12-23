import uuid

from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

couleur_hex = RegexValidator(r'^#[0-9a-fA-F]{6}$', "Couleur attendue au format #RRGGBB.")


class ParametresSite(models.Model):
    """Réglages généraux de la boutique. Une seule ligne, modifiable dans l'admin."""
    nom = models.CharField("Nom de la boutique", max_length=60, default="Daily Mobile")
    slogan = models.CharField(
        max_length=160, default="Téléphones et ordinateurs. Vente et réparation à Douala.")
    logo = models.ImageField(
        upload_to='site/', blank=True, null=True,
        help_text="Facultatif. Sans logo, le nom de la boutique est affiché.")

    couleur_principale = models.CharField(
        max_length=7, default="#161617", validators=[couleur_hex],
        help_text="Boutons, liens et bandeau. Choisissez une couleur assez foncée : le texte dessus est blanc.")
    couleur_accent = models.CharField(
        max_length=7, default="#e6e6e9", validators=[couleur_hex],
        help_text="Icônes et détails sur fond noir. Choisissez une couleur claire : le texte dessus est foncé.")

    telephone = models.CharField("Téléphone", max_length=30, blank=True)
    whatsapp = models.CharField(
        "Numéro WhatsApp", max_length=20, blank=True,
        help_text="Chiffres seulement avec l'indicatif, ex. 237677000000.")
    email = models.EmailField(blank=True)
    adresse = models.CharField(max_length=200, blank=True, default="Douala, Cameroun")
    horaires = models.CharField(max_length=200, blank=True, help_text="Ex. Lun–Sam, 8h30–18h30")
    facebook = models.URLField(blank=True)
    instagram = models.URLField(blank=True)
    tiktok = models.URLField(blank=True)

    garantie = models.CharField(
        max_length=120, blank=True,
        help_text="Ex. « Garantie 6 mois ». Affichée sur les fiches produit. Laissez vide si non applicable.")
    info_livraison = models.CharField(
        "Livraison", max_length=120, blank=True, default="Livraison à domicile ou retrait en boutique")
    info_retour = models.CharField(
        "Retours", max_length=120, blank=True,
        help_text="Ex. « Échange sous 7 jours ». Laissez vide si non applicable.")

    afficher_reprise = models.BooleanField("Activer la page « Revendre »", default=True)
    afficher_reparation = models.BooleanField("Activer la page « Réparer »", default=True)

    class Meta:
        verbose_name = "Réglages de la boutique"
        verbose_name_plural = "Réglages de la boutique"

    def __str__(self):
        return self.nom

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def charger(cls):
        return cls.objects.get_or_create(pk=1)[0]


class Planifiable(models.Model):
    """Élément affiché ou masqué, ordonné, avec dates facultatives."""
    actif = models.BooleanField("Affiché", default=True)
    ordre = models.PositiveIntegerField(default=0, help_text="Le plus petit passe en premier.")
    debut = models.DateTimeField("Afficher à partir du", null=True, blank=True)
    fin = models.DateTimeField("Masquer après le", null=True, blank=True)

    class Meta:
        abstract = True
        ordering = ['ordre', 'pk']

    @classmethod
    def visibles(cls):
        now = timezone.now()
        return cls.objects.filter(
            Q(debut__isnull=True) | Q(debut__lte=now),
            Q(fin__isnull=True) | Q(fin__gte=now),
            actif=True,
        )


class Annonce(Planifiable):
    texte = models.CharField(max_length=120, help_text="Ex. Livraison à Douala :")
    texte_fort = models.CharField(
        "Texte mis en valeur", max_length=60, blank=True, help_text="Ex. jusqu'à -50 000 FCFA")
    lien = models.CharField(max_length=300, blank=True, help_text="Ex. /catalogue/?promo=1")

    class Meta(Planifiable.Meta):
        verbose_name = "Annonce défilante"
        verbose_name_plural = "Annonces défilantes (haut du site)"

    def __str__(self):
        return f"{self.texte} {self.texte_fort}".strip()


class Banniere(Planifiable):
    class Emplacement(models.TextChoices):
        PRINCIPALE = 'PRINCIPALE', "Grande bannière (haut de l'accueil)"
        SECONDAIRE = 'SECONDAIRE', "Bannière secondaire (milieu de l'accueil)"

    emplacement = models.CharField(
        max_length=20, choices=Emplacement.choices, default=Emplacement.PRINCIPALE)
    titre = models.CharField(max_length=80)
    texte = models.CharField(max_length=200, blank=True)
    bouton = models.CharField("Texte du bouton", max_length=40, blank=True)
    lien = models.CharField(max_length=300, blank=True, help_text="Ex. /catalogue/?type=OCCASION")
    image = models.ImageField(
        upload_to='bannieres/', blank=True, null=True,
        help_text="Idéalement un PNG détouré, sur fond transparent, d'environ 900 × 700 px.")
    couleur_fond = models.CharField(max_length=7, default="#111112", validators=[couleur_hex])
    texte_clair = models.BooleanField(
        "Texte blanc", default=True, help_text="Décochez si la couleur de fond est claire.")

    class Meta(Planifiable.Meta):
        verbose_name = "Bannière"
        verbose_name_plural = "Bannières de l'accueil"

    def __str__(self):
        return self.titre


class Engagement(Planifiable):
    class Icone(models.TextChoices):
        BOUCLIER = 'shield', 'Bouclier (garantie)'
        CAMION = 'truck', 'Camion (livraison)'
        BOUTIQUE = 'store', 'Boutique'
        OUTIL = 'wrench', 'Outil (réparation)'
        REPRISE = 'swap', 'Flèches (reprise)'
        CHAT = 'chat', 'Bulle (contact)'
        PAIEMENT = 'card', 'Paiement'

    icone = models.CharField("Icône", max_length=20, choices=Icone.choices, default=Icone.BOUCLIER)
    titre = models.CharField(max_length=60)
    texte = models.CharField(max_length=140, blank=True)

    class Meta(Planifiable.Meta):
        verbose_name = "Engagement"
        verbose_name_plural = "Engagements (bandeau de confiance)"

    def __str__(self):
        return self.titre


class DemandeReprise(models.Model):
    """Demande d'un client qui veut revendre son appareil."""
    class Etat(models.TextChoices):
        PARFAIT = 'PARFAIT', "Comme neuf"
        BON = 'BON', "Bon état, légères traces"
        USE = 'USE', "Usé, rayures visibles"
        CASSE = 'CASSE', "Cassé ou en panne"

    class Statut(models.TextChoices):
        NOUVELLE = 'NOUVELLE', 'Nouvelle'
        OFFRE_ENVOYEE = 'OFFRE_ENVOYEE', 'Offre envoyée'
        ACCEPTEE = 'ACCEPTEE', 'Acceptée'
        REFUSEE = 'REFUSEE', 'Refusée'
        TERMINEE = 'TERMINEE', 'Appareil repris'

    reference = models.CharField("Référence", max_length=40, unique=True, editable=False)
    nom_client = models.CharField("Nom", max_length=200)
    telephone = models.CharField("Téléphone", max_length=30)
    marque = models.CharField(max_length=100)
    modele = models.CharField("Modèle", max_length=150)
    stockage = models.CharField(max_length=50, blank=True)
    etat = models.CharField("État", max_length=20, choices=Etat.choices)
    details = models.TextField("Détails", blank=True)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.NOUVELLE)
    prix_propose = models.DecimalField(
        "Prix proposé (FCFA)", max_digits=12, decimal_places=0, null=True, blank=True)
    note_interne = models.TextField(blank=True)
    date_creation = models.DateTimeField("Reçue le", auto_now_add=True)

    class Meta:
        verbose_name = "Demande de reprise"
        verbose_name_plural = "Demandes de reprise"
        ordering = ['-date_creation']

    def __str__(self):
        return f"{self.reference} – {self.marque} {self.modele}"

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = f"RPR-{timezone.now():%Y%m%d}-{uuid.uuid4().hex[:6].upper()}"
        super().save(*args, **kwargs)
