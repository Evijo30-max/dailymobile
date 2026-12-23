# Dailymobile

Plateforme de vente et réparation d'appareils électroniques (Douala).

## Stack

- Python 3.12
- Django 6.1
- PostgreSQL 18
- Django REST Framework

## Prérequis

- Python 3.12+
- PostgreSQL avec la base `dailymobile_test` et le rôle `dailymobile_app`
- Schéma SQL chargé (`schema_v1_3.sql`)

## Installation

```bash
python -m venv venv
# Windows
.\venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Créer un fichier `.env` à la racine : `SECRET_KEY`, `DEBUG`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`.

```bash
python manage.py migrate          # crée les tables du contenu du site (bandeau, bannières, réglages, reprises)
python manage.py createsuperuser  # premier accès à /admin/
python manage.py runserver
```

En production : `python manage.py collectstatic`, puis servir `staticfiles/` et `media/`.

## Données de démonstration

```bash
python manage.py charger_demo              # ajoute 7 produits fictifs
python manage.py charger_demo --masquer    # les masque du site
```
