# Fin de vie des équipements (`effacement_certifie`)

Module Odoo 18 Community pour TechMaroc, entreprise fictive de gestion d'équipements informatiques.
Il suit l'effacement des disques confiés par un client et produit un certificat PDF.

Le module n'efface pas les disques : il enregistre, contrôle et certifie le travail du technicien.

Projet du module ERP et processus métiers, ENSA Khouribga.

Groupe : OUACHCHAM Hiba et AMROUCH Aicha

## Fonctionnalités

- Demandes d'effacement avec leurs disques (numéro de série, capacité, méthode, résultat)
- Workflow : Reçu → En cours → À vérifier → Certifié, avec renvoi au technicien
- Progression et montant total calculés
- Certification impossible si un disque n'est ni effacé ni détruit
- Commande de vente créée et confirmée à la certification
- Certificat PDF
- Vues liste, formulaire, kanban, calendrier et recherche

## Installation

Prérequis : Odoo 18 Community et PostgreSQL.

1. Copier le dossier `effacement_certifie` dans le dossier `addons` d'Odoo.
   Sous Windows : `C:\Program Files\Odoo 18.0.xxxxxxxx\server\odoo\addons`
2. Redémarrer le service Odoo.
3. Activer le mode développeur : `http://localhost:8069/odoo/apps?debug=1`
4. Cliquer sur « Mettre à jour la liste des Apps ».
5. Chercher `effacement_certifie`, puis cliquer sur « Activer ».

Odoo installe automatiquement les modules nécessaires : Contacts et Ventes.

### PostgreSQL 18 sous Windows

Si la création d'une base échoue avec une erreur de collationnement, remplacer dans `odoo.conf`
`db_template = template0` par `db_template = template1`, puis redémarrer Odoo.

## Utilisateurs

Les rôles se donnent dans Paramètres → Utilisateurs, rubrique « Fin de vie des équipements ».

| Rôle | Droits |
|---|---|
| Technicien | Créer et traiter les demandes |
| Responsable | Droits du technicien, plus certifier, renvoyer, imprimer le certificat et supprimer une demande non certifiée |

L'administrateur est Responsable par défaut.

## Données de démonstration

Trois demandes d'exemple sont chargées si la base a été créée avec l'option « Demo data ».

## Tests automatiques

```
python odoo-bin -c odoo.conf -d base_test -i effacement_certifie --test-tags /effacement_certifie --stop-after-init
```

## Structure

```
effacement_certifie/
├── models/     demande.py, support.py
├── security/   groupes et droits d'accès
├── data/       numérotation et services facturés
├── views/      vues et menus
├── report/     certificat PDF
├── demo/       données de démonstration
└── tests/      tests automatiques
```
