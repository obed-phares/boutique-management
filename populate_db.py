import os
import django
import random
from faker import Faker

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from boutique.models import Categorie, Produit, Client, Fournisseur
from django.contrib.auth.models import User

fake = Faker('fr_FR')

def create_categories():
    categories = [
        {'nom': 'Électronique', 'description': 'Appareils électroniques'},
        {'nom': 'Vêtements', 'description': 'Vêtements pour hommes, femmes et enfants'},
        {'nom': 'Alimentation', 'description': 'Produits alimentaires'},
        {'nom': 'Maison', 'description': 'Articles pour la maison'},
        {'nom': 'Sport', 'description': 'Équipements sportifs'},
    ]
    
    for cat_data in categories:
        Categorie.objects.get_or_create(**cat_data)
    
    print(f'{len(categories)} catégories créées')

def create_products():
    categories = list(Categorie.objects.all())
    
    for i in range(50):
        produit = Produit(
            nom=fake.word().capitalize() + ' ' + fake.word(),
            categorie=random.choice(categories),
            description=fake.text(),
            prix=round(random.uniform(5, 1000), 2),
            quantite_stock=random.randint(0, 100),
            seuil_alerte=random.randint(5, 20),
            code_barre=fake.ean13()
        )
        produit.save()
    
    print('50 produits créés')

def create_clients():
    for i in range(20):
        client = Client(
            nom=fake.last_name(),
            prenom=fake.first_name(),
            email=fake.email(),
            telephone=fake.phone_number(),
            adresse=fake.address()
        )
        client.save()
    
    print('20 clients créés')

def create_superuser():
    if not User.objects.filter(username='admin').exists():
        User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
        print('Superutilisateur créé: admin/admin123')
    else:
        print('Superutilisateur existe déjà')

if __name__ == '__main__':
    print("Création des données de test...")
    create_categories()
    create_products()
    create_clients()
    create_superuser()
    print("Données de test créées avec succès!")