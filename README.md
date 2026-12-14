# Fin de vie des équipements, avec effacement certifié des données

Module **Odoo 18 Community** développé pour **TechMaroc**, une entreprise fictive de gestion d'équipements informatiques.

Quand un client remplace ses ordinateurs, les anciens disques contiennent encore ses données. Ce module suit chaque disque confié à TechMaroc, de sa réception jusqu'à la remise d'un **certificat PDF** qui indique comment il a été effacé ou détruit.

| | |
|---|---|
| **Nom technique** | `effacement_certifie` |
| **Version** | 18.0.1.0.0 |
| **Projet** | Module ERP et processus métiers, ENSA Khouribga |
| **Groupe** | OUACHCHAM Hiba et AMROUCH Aicha |

## Sommaire

1. [Le besoin](#1-le-besoin)
2. [Ce que fait le module](#2-ce-que-fait-le-module)
3. [Le workflow](#3-le-workflow)
4. [Les utilisateurs et leurs droits](#4-les-utilisateurs-et-leurs-droits)
5. [Les règles de gestion](#5-les-règles-de-gestion)
6. [Les modules Odoo liés](#6-les-modules-odoo-liés)
7. [Les données](#7-les-données)
8. [Les écrans](#8-les-écrans)
9. [Les cas démontrés](#9-les-cas-démontrés)
10. [Installation](#10-installation)
11. [Contenu du dépôt](#11-contenu-du-dépôt)
12. [Tests automatiques](#12-tests-automatiques)
13. [Limites](#13-limites)

## 1. Le besoin

Une clinique confie deux ordinateurs portables à TechMaroc. Elle veut être sûre que les dossiers de ses patients ne pourront pas être récupérés, et elle veut en garder une preuve.

Sans outil adapté, l'entreprise ne peut pas répondre facilement à ces questions :

- Quels disques avons-nous reçus, et de quel client ?
- Lesquels ont été effacés ? Lesquels ont échoué ?
- Qui a fait le travail, et qui l'a contrôlé ?
- Quelle preuve donner au client, et combien lui facturer ?

Le module répond à ces questions dans Odoo.

> **À noter :** le module n'efface pas lui-même les disques. Le technicien utilise un logiciel d'effacement ou détruit le disque. Le module enregistre son travail, le fait contrôler et produit le certificat.

## 2. Ce que fait le module

- Il enregistre une **demande** par client, avec la liste de ses disques : numéro de série, équipement, type, capacité.
- Il note la méthode et le résultat pour **chaque disque**.
- Il calcule automatiquement la **progression** et le **montant total**.
- Il bloque la demande tant qu'un disque n'est ni effacé ni détruit.
- Il sépare les rôles : le technicien fait le travail, le **responsable** le contrôle et le certifie.
- Il crée et confirme la **commande de vente** au moment de la certification.
- Il imprime le **certificat d'effacement** en PDF.
- Il verrouille la demande certifiée, pour que le certificat reste fiable.

## 3. Le workflow

```mermaid
stateDiagram-v2
    state "Reçu" as recu
    state "En cours" as en_cours
    state "À vérifier" as a_verifier
    state "Certifié" as certifie
    [*] --> recu
    recu --> en_cours : Démarrer
    en_cours --> a_verifier : Envoyer en vérification
    a_verifier --> en_cours : Renvoyer
    a_verifier --> certifie : Certifier
    certifie --> [*]
```

| Étape | Qui | Ce qui se passe | Condition pour continuer |
|---|---|---|---|
| **Reçu** | Technicien | Il crée la demande et saisit les disques | Au moins un disque |
| **En cours** | Technicien | Il traite chaque disque et note le résultat | Tous les disques sont effacés ou détruits |
| **À vérifier** | Responsable | Il contrôle le travail. Les disques sont verrouillés | Il certifie, ou il renvoie la demande au technicien |
| **Certifié** | Responsable | La commande de vente est créée et le certificat peut être imprimé | Fin : la demande n'est plus modifiable |

### Le parcours d'un disque

```mermaid
flowchart LR
    A[À traiter] --> B{Effacement logiciel}
    B -->|Réussi| C[Effacé : 100 DH]
    B -->|Raté| D[Échec]
    D --> E[Destruction physique]
    E --> F[Détruit : 150 DH]
```

Un disque en **échec** contient peut-être encore des données. Il doit donc être effacé ou détruit avant que la demande puisse avancer.

## 4. Les utilisateurs et leurs droits

| Action | Technicien | Responsable |
|---|:---:|:---:|
| Créer et modifier une demande | ✅ | ✅ |
| Démarrer, envoyer en vérification | ✅ | ✅ |
| Renvoyer au technicien | ❌ | ✅ |
| Certifier | ❌ | ✅ |
| Imprimer le certificat | ❌ | ✅ |
| Supprimer une demande non certifiée | ❌ | ✅ |

- Les autres utilisateurs d'Odoo ne voient pas le module.
- L'administrateur est Responsable par défaut.
- Les rôles se donnent dans **Paramètres → Utilisateurs**, rubrique « Fin de vie des équipements ».
- Les contrôles sont faits sur le serveur. Cacher un bouton ne serait pas suffisant.

## 5. Les règles de gestion

| N° | Règle |
|---|---|
| R1 | Chaque demande reçoit un numéro automatique : `EFF/2026/0001`, `EFF/2026/0002`… |
| R2 | Progression = disques effacés ou détruits ÷ nombre total de disques |
| R3 | Montant total = somme des prix des disques |
| R4 | Un numéro de série ne peut pas apparaître deux fois dans la même demande |
| R5 | Le prix ne peut pas être négatif et la capacité doit être supérieure à 0 |
| R6 | La date prévue ne peut pas précéder la date de réception |
| R7 | Une demande ne part en vérification que si tous ses disques sont effacés ou détruits |
| R8 | Une demande certifiée et ses disques ne sont plus modifiables |
| R9 | La certification crée et confirme une commande de vente, avec une ligne par disque |
| R10 | Le certificat s'imprime uniquement pour une demande certifiée |

La méthode doit aussi correspondre au résultat : un disque « Détruit » a forcément la méthode « Destruction physique ».

## 6. Les modules Odoo liés

```mermaid
flowchart LR
    C[Contacts] -->|client| M[Fin de vie des équipements]
    P[Produits] -->|services et prix| M
    U[Utilisateurs] -->|technicien et responsable| M
    M -->|commande confirmée| V[Ventes]
    M -->|historique| D[Discussion]
```

| Module Odoo | Utilisation |
|---|---|
| **Contacts** (`contacts`) | Le client de la demande est un contact Odoo |
| **Ventes** (`sale_management`) | La commande est créée et confirmée à la certification. On peut ensuite la facturer normalement |
| **Produits** (installé avec Ventes) | Deux services sont créés : « Effacement sécurisé d'un disque » (100) et « Destruction physique d'un disque » (150). Leur prix est modifiable |
| **Discussion** (installé avec Ventes) | Chaque changement d'état est inscrit dans l'historique de la demande, avec l'auteur et la date |

Odoo installe ces modules automatiquement.

## 7. Les données

Le module ajoute deux modèles liés entre eux : une demande contient plusieurs disques.

```mermaid
erDiagram
    CLIENT ||--o{ DEMANDE : confie
    DEMANDE ||--o{ DISQUE : contient
    DEMANDE |o--o| COMMANDE : genere
    SERVICE ||--o{ DISQUE : facture
```

**Demande** (`effacement.demande`)

| Champ | Rôle |
|---|---|
| Référence | Numéro automatique |
| Client, Technicien | Qui confie les disques, qui les traite |
| Date de réception, Date prévue | Suivi des délais (7 jours par défaut) |
| Nombre de disques, Progression, Montant total | Calculés automatiquement |
| État | Reçu, En cours, À vérifier, Certifié |
| Certifié par, Date de certification, Commande de vente | Remplis à la certification |

**Disque** (`effacement.support`)

| Champ | Rôle |
|---|---|
| N° de série, Équipement | Identifient le disque et l'ordinateur d'origine |
| Type, Capacité | HDD, SSD ou USB, en Go |
| Méthode | Effacement logiciel ou Destruction physique |
| Résultat | À traiter, Effacé, Échec ou Détruit |
| Date de traitement | Remplie quand le résultat est saisi |
| Service facturé, Prix | Choisis selon la méthode |

## 8. Les écrans

L'application **Fin de vie** contient deux menus.

- **Demandes** : liste, kanban par état, calendrier des dates prévues et formulaire. La recherche trouve aussi une demande à partir du numéro de série d'un disque. Des filtres affichent mes demandes, les demandes à vérifier et celles en retard.
- **Disques** : tous les disques de tous les clients, en lecture seule, avec des filtres « À traiter », « En échec » et « Traités ».

## 9. Les cas démontrés

Ces cas ont été réalisés dans la base `TechMaroc`. Les clients et les demandes sont des exemples de TP.

### Cas 1 : parcours complet avec un échec

Clinique Atlas confie deux disques. `SN-101` est effacé. L'effacement de `SN-102` échoue : la progression reste à **50 %** et la demande ne peut pas partir en vérification.

![Demande en cours avec un disque en échec](docs/images/1_disque_en_echec.png)

Le technicien détruit alors `SN-102`. La méthode et le prix changent automatiquement, la progression passe à 100 % et le total à **250 DH** (100 + 150). La demande est vérifiée puis certifiée, et le certificat est imprimé.

![Certificat d'effacement en PDF](docs/images/4_certificat.png)

### Cas 2 : le technicien ne peut pas certifier son propre travail

Le technicien traite les deux disques d'Atlas Distribution et les envoie en vérification. Il n'a **aucun bouton** pour certifier, et les disques sont verrouillés.

![Demande à vérifier, vue par le technicien](docs/images/2_vue_technicien.png)

### Cas 3 : le responsable contrôle

Sur la même demande, le responsable voit les boutons **Certifier** et **Renvoyer**.

![Demande à vérifier, vue par le responsable](docs/images/3_vue_responsable.png)

### Cas 4 : suivre plusieurs demandes

| Demande | Disques | État | Progression | Montant |
|---|:---:|---|:---:|---:|
| Clinique | 2 | Certifié | 100 % | 250 DH |
| Société de télécommunication | 1 | Reçu | 0 % | 100 DH |
| Entreprise de transport | 3 (1 effacé, 1 échec, 1 à traiter) | En cours | 33 % | 300 DH |
| Société de distribution | 2 | À vérifier | 100 % | 200 DH |

L'échec ne compte pas dans la progression : un seul disque sur trois est traité pour l'entreprise de transport, donc 33 %.

## 10. Installation

**Prérequis :** Odoo 18 Community et PostgreSQL.

1. Télécharger ce dépôt : bouton **Code → Download ZIP**, puis extraire l'archive.
2. Copier le dossier `effacement_certifie` dans le dossier `addons` d'Odoo. Sous Windows :
   `C:\Program Files\Odoo 18.0.xxxxxxxx\server\odoo\addons`
3. Vérifier que le fichier `addons\effacement_certifie\__manifest__.py` existe. S'il y a deux dossiers `effacement_certifie` l'un dans l'autre, Odoo ne trouve pas le module.
4. Redémarrer le service Odoo.
5. Ouvrir `http://localhost:8069/odoo/apps?debug=1` et cliquer sur **Mettre à jour la liste des Apps**.
6. Chercher `effacement_certifie`, puis cliquer sur **Activer**.
7. Donner le rôle Technicien ou Responsable aux utilisateurs.

**Données de démonstration :** trois demandes d'exemple sont chargées si la base a été créée avec l'option « Demo data ».

**Devise et logo :** les montants utilisent la devise de la société. Le certificat reprend son nom, son adresse et son logo. Ils se règlent dans **Paramètres → Sociétés**.

<details>
<summary>PostgreSQL 18 sous Windows : erreur à la création d'une base</summary>

Si la création échoue avec une erreur de collationnement, remplacer dans `odoo.conf` `db_template = template0` par `db_template = template1`, puis redémarrer Odoo.

</details>

## 11. Contenu du dépôt

```
README.md                    cette présentation
docs/images/                 captures d'écran
effacement_certifie/         le module Odoo
├── __manifest__.py          nom, version, modules nécessaires, fichiers à charger
├── models/
│   ├── demande.py           demande, calculs, workflow, commande de vente
│   └── support.py           disque, prix, contrôles, verrouillage
├── views/                   listes, formulaires, kanban, calendrier, menus
├── security/                groupes et droits d'accès
├── data/data.xml            numérotation et deux services facturés
├── report/                  certificat PDF (QWeb)
├── demo/demo.xml            trois demandes d'exemple
├── static/description/      icône du module
└── tests/                   tests automatiques
```

## 12. Tests automatiques

Le module contient **11 tests** : calculs, parcours complet, renvoi, blocages, droits, verrouillage, contraintes et certificat. Ils réussissent tous sur une base vierge.

```
python odoo-bin -c odoo.conf -d base_test -i effacement_certifie --test-tags /effacement_certifie --stop-after-init
```

## 13. Limites

- Le résultat de l'effacement est saisi par le technicien. Il n'est pas lu automatiquement depuis un logiciel d'effacement.
- Le certificat est signé à la main, sans signature électronique.
- Il n'y a pas de gestion du stock des équipements ni de leur recyclage.
