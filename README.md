# Salesforce Integration - Pipeline d'Intégration des Données de Facturation

## Contexte Métier

Ce projet implémente un pipeline automatisé d'intégration des données de facturation depuis un Data Warehouse (SQL Server) vers Salesforce. Le système extrait les données de ventes consolidées, effectue des transformations et mappings complexes, puis synchronise les enregistrements dans l'objet personnalisé `Facturation__c` de Salesforce via l'API Bulk.

**Objectifs principaux :**
- Synchronisation automatique des données de facturation entre le DWH et Salesforce
- Enrichissement des données via des mappings multiples (entités, clients, matricules, utilisateurs)
- Validation et transformation des données avant insertion
- Gestion des suppressions et insertions en masse (Bulk API)
- Reporting automatique des anomalies et erreurs par email

## Architecture / Stack

### Technologies
- **Langage**: Python 3.x, SQL
- **Base de données**: SQL Server (DWH)
- **CRM**: Salesforce (API REST v49.0)
- **Configuration**: PyHocon (fichiers .conf)
- **Orchestration**: Pipeline ETL avec classes Python
- **Logging**: Module logging Python natif
- **Authentification**: OAuth 2.0 (Salesforce)

### Bibliothèques principales
- `pandas==2.0.3` - Manipulation des données
- `pyhocon==0.3.61` - Gestion de la configuration
- `pymssql==2.3.0` - Connexion SQL Server
- `sqlalchemy==2.0.36` - ORM et gestion des connexions
- `requests==2.31.0` - Appels API Salesforce
- `cryptography==44.0.0` - Sécurisation des credentials
- `python-dotenv==1.0.1` - Variables d'environnement

### Architecture du Pipeline
```
DWH (SQL Server) → Extraction → Transformation & Mapping → Validation → Salesforce (Bulk API)
                                                              ↓
                                                         Logging & Reporting
```

## Structure du Projet

```
SALESFORCE/
├── main.py                          # Point d'entrée principal
├── requirements.txt                 # Dépendances Python
├── launcher.sh                      # Script de lancement
├── .gitignore                       # Fichiers ignorés
├── src/
│   ├── __init__.py
│   ├── config.conf                  # Configuration (credentials, mappings)
│   ├── setup.py                     # Configuration du logging
│   ├── utils.py                     # Fonctions utilitaires
│   ├── main_function_delete.py      # Processus de suppression bulk
│   ├── main_function_insert.py      # Processus d'insertion bulk
│   └── main_function_insert_budget.py # Processus budget (optionnel)
├── sql/
│   ├── getDataSales.sql             # Requête principale d'extraction
│   ├── query_customer.sql           # Mapping clients
│   ├── query_entity.sql             # Mapping entités
│   ├── query_matricule.sql          # Mapping matricules
│   ├── query_serviceoffer.sql       # Mapping offres de service
│   └── query_user.sql               # Mapping utilisateurs
├── decorators/                      # Décorateurs (décryptage)
└── tests/                           # Tests unitaires
```

## Travail Technique Détaillé

### 1. Extraction des Données (SQL)
- **Requête complexe multi-tables** : Jointures entre `MasterGLSales`, `DimSalesperson`, `DimCustomer`, `DimDate`, `MappODS`
- **Filtrage métier** : Documents de type facture/avoir, comptes GL 70%, période fiscale configurable
- **Agrégation** : Calcul des montants par entité, client, vendeur, ligne de produit
- **Transformation des dates** : Conversion en périodes fiscales avec décalage d'exercice

### 2. Mappings et Enrichissement
Le système effectue plusieurs mappings via l'API Salesforce :
- **Entity Mapping** : Correspondance codes entités DWH ↔ Salesforce
- **Matricule Mapping** : Association matricules employés ↔ utilisateurs Salesforce
- **Customer Mapping** : Récupération des IDs clients Salesforce
- **ODS Mapping** : Mapping des offres de service et business lines
- **User Mapping** : Correspondance utilisateurs pour attribution

### 3. Validation et Transformation
- **Validation des champs obligatoires** : Vérification de la présence des données critiques
- **Transformation des valeurs** : Normalisation, gestion des valeurs nulles
- **Règles métier** : Application de règles de transformation configurables
- **Détection d'anomalies** : Identification des enregistrements incomplets ou invalides

### 4. Synchronisation Salesforce
- **Authentification OAuth 2.0** : Récupération sécurisée du token d'accès
- **Bulk Delete** : Suppression des enregistrements existants pour la période
- **Bulk Insert** : Insertion massive via l'API Bulk Salesforce
- **Gestion des erreurs** : Retry logic et logging détaillé des échecs

### 5. Logging et Monitoring
- **Logs structurés** : Enregistrement de chaque étape du pipeline
- **Tracking d'exécution** : Insertion des statuts dans une table SQL de monitoring
- **Calcul de durée** : Mesure des performances de chaque processus
- **Alerting** : Notification par email en cas d'erreur ou d'anomalie

### 6. Reporting
- **Rapports d'anomalies** : Export Excel des enregistrements problématiques
- **Emails automatiques** : Envoi aux destinataires configurés par entité
- **Statistiques d'exécution** : Nombre d'enregistrements traités, taux de succès

## Résultat / Livrable

### Fonctionnalités Implémentées
✅ **Pipeline ETL complet** : Extraction → Transformation → Chargement automatisé  
✅ **Synchronisation bidirectionnelle** : Suppression puis insertion des données  
✅ **Mappings dynamiques** : Récupération automatique des correspondances depuis Salesforce  
✅ **Validation robuste** : Contrôles de qualité multi-niveaux  
✅ **Gestion d'erreurs avancée** : Logging détaillé et retry logic  
✅ **Reporting automatique** : Exports Excel et notifications email  
✅ **Monitoring d'exécution** : Tracking des jobs dans une table SQL  
✅ **Sécurité** : Chiffrement des credentials et gestion des tokens OAuth  

### Métriques de Performance
- Traitement de plusieurs milliers d'enregistrements par exécution
- Support de 11 entités différentes
- Calcul automatique des périodes fiscales
- Gestion des données historiques depuis juillet 2024

### Documentation Technique
- Configuration centralisée via fichiers `.conf`
- Scripts SQL modulaires et réutilisables
- Code Python orienté objet avec classes dédiées
- Logs détaillés pour le debugging et l'audit

## Installation et Configuration

### Prérequis
- Python 3.x
- Accès SQL Server (DWH)
- Compte Salesforce avec API activée
- Credentials OAuth 2.0 Salesforce

### Installation
```bash
pip install -r requirements.txt
```

### Configuration
1. Créer le fichier `src/config.conf` avec les paramètres :
   - Connexion SQL Server (DWH)
   - Credentials Salesforce (OAuth)
   - Chemins des requêtes SQL
   - Configuration email
   - Règles de validation et transformation

2. Configurer les variables d'environnement dans `.env`

### Exécution
```bash
# Exécution manuelle
python main.py

# Ou via le launcher
bash launcher.sh
```

## Maintenance et Évolution

### Points d'attention
- Vérifier régulièrement les mappings Salesforce
- Surveiller les logs d'exécution
- Valider les données après chaque synchronisation
- Mettre à jour les règles de transformation selon les besoins métier

### Évolutions possibles
- Ajout de nouveaux mappings
- Extension à d'autres objets Salesforce
- Optimisation des performances (parallélisation)
- Ajout de tests unitaires et d'intégration

---

**Auteur** : Data Engineering Team  
**Dernière mise à jour** : Janvier 2025  
**Version** : 1.0
