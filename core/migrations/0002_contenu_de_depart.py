from django.db import migrations


def remplir(apps, schema_editor):
    Param = apps.get_model('core', 'ParametresSite')
    Annonce = apps.get_model('core', 'Annonce')
    Banniere = apps.get_model('core', 'Banniere')
    Engagement = apps.get_model('core', 'Engagement')

    Param.objects.get_or_create(pk=1)
    for i, (t, f, l) in enumerate([
        ("Votre téléphone est cassé ?", "Demandez une réparation", "/reparation/"),
        ("Un appareil qui dort dans un tiroir ?", "Revendez-le", "/revendre/"),
        ("Neuf ou occasion :", "voir le catalogue", "/catalogue/"),
    ]):
        Annonce.objects.create(texte=t, texte_fort=f, lien=l, ordre=i)
    Banniere.objects.create(
        titre="Le bon téléphone, au bon prix",
        texte="Neufs et d'occasion, à retirer en boutique ou livrés chez vous.",
        bouton="Voir le catalogue", lien="/catalogue/", couleur_fond="#0f1f4d")
    Banniere.objects.create(
        titre="L'occasion, sans mauvaise surprise",
        texte="L'état de chaque appareil est indiqué avant l'achat.",
        bouton="Voir les occasions", lien="/catalogue/?type=OCCASION",
        couleur_fond="#ffb224", texte_clair=False, ordre=1)
    for i, (ic, t, x) in enumerate([
        ('store', "Boutique à Douala", "Venez voir l'appareil avant d'acheter."),
        ('truck', "Livraison ou retrait", "Vous choisissez au moment de commander."),
        ('wrench', "Atelier de réparation", "Un devis avant toute intervention."),
        ('swap', "Reprise d'appareils", "Décrivez-le, on vous fait une offre."),
    ]):
        Engagement.objects.create(icone=ic, titre=t, texte=x, ordre=i)


class Migration(migrations.Migration):
    dependencies = [('core', '0001_contenu_du_site')]
    operations = [
        # Colonnes utilisées par Produit mais absentes de schema_v1_3.sql
        migrations.RunSQL(
            "ALTER TABLE IF EXISTS produit ADD COLUMN IF NOT EXISTS image_file VARCHAR(255);"
            "ALTER TABLE IF EXISTS produit ADD COLUMN IF NOT EXISTS image_url VARCHAR(500);",
            migrations.RunSQL.noop),
        migrations.RunPython(remplir, migrations.RunPython.noop),
    ]
