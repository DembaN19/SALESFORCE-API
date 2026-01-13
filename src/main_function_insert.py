import requests
import csv
import os
from datetime import datetime
import pandas as pd

from src.utils import *
from src.setup import *
import time

class BulkInsertProcess:
    def __init__(self, config_file):
        # Sauvegarder le chemin du fichier de configuration
        self.config_file = config_file
        # Charger la configuration et initialiser les paramètres
        self.config = ConfigFactory.parse_file(config_file)
        self.instance_url = self.config.get('sforce_access.instance_url')
        self.auth_url = self.config.get('sforce_access.auth_url')
        self.client_id = self.config.get('sforce_access.client_id')
        self.client_secret = self.config.get('sforce_access.client_secret')
        self.username = self.config.get('sforce_access.username')
        self.password = self.config.get('sforce_access.password')
        self.base_path = self.config.get('pathsfolders.archfiles')
        self.querySFsales = self.config.get('sql_path.sql_dwh_data')
        self.url_pricebook = self.config.get('sforce_access.url_pricebook')
        self.url_customer_id = self.config.get('sforce_access.url_customer_id')
        self.queryEntitypath = self.config.get('sql_path.sql_mapping_entity')
        self.queryMatriculepath = self.config.get('sql_path.sql_mapping_matricule')
        self.queryCustomerpath = self.config.get('sql_path.sql_mapping_customer')
        self.queryODSpath = self.config.get('sql_path.sql_mapping_ods')
        self.queryUserpath = self.config.get('sql_path.sql_mapping_user')
        self.url_base = self.config.get('sforce_access.url_base')
        self.query_entity = read_sql_file_without_var(self.queryEntitypath)
        self.query_matricule = read_sql_file_without_var(self.queryMatriculepath)
        self.query_customer = read_sql_file_without_var(self.queryCustomerpath)
        self.query_ods = read_sql_file_without_var(self.queryODSpath)
        self.query_user = read_sql_file_without_var(self.queryUserpath)
        self.querydf = read_sql_file_without_var(self.querySFsales)
        self.engineDWH = build_sql_sqlalchemy(
            self.config.get('db_dwh.server'),
            self.config.get('db_dwh.database'),
            self.config.get('db_dwh.username'),
            self.config.get('db_dwh.password')
        )
        
        self.recipient_list = self.config.get('email.recipient_list')
        
        self.access_token = get_token(self.auth_url, self.client_id, self.client_secret)
        self.object_name = "Facturation__c"  # Modifiez si besoin
        
        # Récupération des mappings nécessaires
        self.pricebook_id = get_pricebook_mapping(self.url_pricebook, self.access_token)
        self.get_customer_id = get_CustomerID(self.url_customer_id, self.access_token) 
        
        # Headers pour les apentity_name11ls Salesforce
        self.HEADERS = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Tyentity_name11": "application/json"
        }

        # Validation & transformation for reporting
        self.validation_header = self.config.get('validation.header')
        self.transformation_rules_ordered  = self.config.get('transformation.transformation_rules')

        # Recipient for each entity
        self.salesforce_recipient_mapping = self.config.get('email.salesforce_recipient_mapping')

        # Recipient bcc for each entity
        self.recipient_list_bcc = self.config.get('email.recipient_list_bcc')
        

    def get_salesforce_fields(self):
        """Récupère dynamiquement tous les champs d'un objet Salesforce"""
        describe_url = f"{self.instance_url}/services/data/v49.0/sobjects/{self.object_name}/describe"
        response = requests.get(describe_url, headers=self.HEADERS)

        if response.status_code == 200:
            fields = response.json()["fields"]
            field_names = [field["name"] for field in fields]
            logger.info(f"Champs récupérés avec succès : {field_names}")
            return field_names
        else:
            logger.error(f"Erreur lors de la récupération des champs : {response.text}")
            return None

    def get_records(self):
        ### Récupérer les données depuis la DWH
        df = pd.read_sql(self.querydf, self.engineDWH)
        df = df.replace({None: ''})
        logger.info(f"Dataframe initial avec {len(df)} lignes")
        
        # Mapping pour l'entité Salesforce
        entity_mapping = get_mapping(
            self.query_entity, self.url_base, self.access_token, 
            column_novus='Entity_Name__c', column_sf='Entity_Code_SF__c'
        )
        df['EntitySF'] = df['Entity'].apply(lambda x: entity_mapping.get(x, "À compléter"))
        
        ## Mapping matricule
        matricule_mapping = get_mapping_df(self.query_matricule, self.url_base, self.access_token)

        matricule_mapping_dict = {row['Entity__c']: row['Matricule_SF__c'] 
                                for _, row in matricule_mapping.iterrows()}
        # Récupérer l'id du user pour le mettre sur le matricule
        user_mapping = get_mapping_df(self.query_user, self.url_base, self.access_token)
        user_mapping = user_mapping[user_mapping['User_External_Id__c'].astyentity_name11(str).str.isdigit()]
        user_mapping_dict = {row['User_External_Id__c']: row['User_External_Id__c'] for _, row in user_mapping.iterrows()}
            
        df['MatriculeSF'] = df['Matricule'].apply(lambda x: user_mapping_dict.get(x, "À compléter"))

        # Create column Matricule Error 
        df['MatriculeError'] = df['MatriculeSF'].apply(lambda x: "COFFRE MATRICULE" if x == "À compléter" else None)
        # Si la valeur n'est pas présente, on la remplace par le mapping
        df['MatriculeSF'] = df.apply(
            lambda row: matricule_mapping_dict.get(row['Entity'], row['MatriculeSF'])
            if row['MatriculeSF'] == "À compléter" else row['MatriculeSF'],
            axis=1
        )
        # Remplacer le matricule BC par la valeur du user mapping pour flager le commercial
        df['MatriculeSF'] = df['MatriculeSF'].apply(
            lambda x: user_mapping_dict[x] if x in user_mapping_dict else x
        )

    
        # Mapping customerid
        customer_id_mapping = {
            (str(row['value']), row['Entity']): str(row['Id'])
            for _, row in self.get_customer_id.iterrows()
        }

        # Create mapping for GroupingCode error
        grouping_code_mapping = {
            (str(row['Id']), row['Entity']): str(row['value'])
            for _, row in self.get_customer_id.iterrows() 
            if "coffre" in str(row['value']).lower()
        }
        default_grouping_id_sf = str(
            self.get_customer_id.loc[self.get_customer_id['value'].astyentity_name11(str).str.lower().str.contains("coffre"), 'Id'].iloc[0]
        )
        
        df['GroupingCodeBCSF'] = df.apply(
            lambda row: customer_id_mapping.get((row['GroupingCodeBC'], row['Entity']), default_grouping_id_sf),
            axis=1
        )
        # Create GroupingCodeError column
        df['GroupingCodeError'] =  df.apply(
            lambda row: grouping_code_mapping.get((row['GroupingCodeBCSF'], row['Entity']), None),
            axis=1
        )


        
        ## Mapping avec pricebook id
        if isinstance(self.pricebook_id, tuple):
            self.pricebook_id = self.pricebook_id[0]  # Extraction du DataFrame
        else:
            self.pricebook_id = self.pricebook_id
        service_offer_mapping = dict(zip(self.pricebook_id['Name'], self.pricebook_id['Id']))
        
        ods_mapping = get_mapping_df(self.query_ods, self.url_base, self.access_token)
        ods_mapping_dict = {row['Entity__c']: row['ODS_IN_SF__c'] for _, row in ods_mapping.iterrows()}

        df['ServiceOffer'] = df.apply(
        lambda row: ods_mapping_dict.get(row['Entity'], "") if pd.isna(row['ServiceOffer']) or row['ServiceOffer'] in [None, "None", ""] else row['ServiceOffer'],
        axis=1
        )
        df['ServiceOfferSF'] = df.apply(
        lambda row: service_offer_mapping.get(row['ServiceOffer'], "À compléter"),  # Sinon, prend la valeur de `service_offer_mapping`
        axis=1
        )

        # Create ServiceOfferError column
        df['ServiceOfferError'] = df['ServiceOffer'].apply(
        lambda x: x if "coffre" in str(x).lower() else None
        )

        # Création de la colonne "A créer dans Salesforce"
        df['GroupingCodeToCreateInSF'] = df['GroupingCodeBC'].where(
            df['GroupingCodeError'].astyentity_name11(str).str.lower().str.contains("coffre", na=False),
            ''
        )

        

        # Séparer les lignes complètes de celles contenant des erreurs
        dfquerytopush = df[~df.apply(lambda row: row.astyentity_name11(str).str.contains("À compléter", na=False)).any(axis=1)]
        # Réaggrégation des données sans documentNo
        dfquerytopush = dfquerytopush.groupby([
                "PostingDate"
                ,"FiscalMonth"
                ,"FiscalYear"
                ,"Entity"
                ,"GroupingCodeBC"
                ,"GroupingCodeBCName"
                ,"Matricule"
                ,"ServiceOffer"
                ,"BusinessLine"
                ,"ctrl"
                ,"CustomerNo"
                ,"CodeVendeur"
                ,"VendeurNom"
                ,"EntitySF"
                ,"MatriculeSF"
                ,"GroupingCodeBCSF"
                ,"ServiceOfferSF"
            ]).agg({
                "Amount": "sum"
            }).reset_index()
        # dfquerytopush_entity_it = dfquerytopush.loc[dfquerytopush['Entity'] == 'entity_name7']
        # logger.info(f"En italie on a {len(dfquerytopush_entity_it)} lignes")
        df_with_incomplete = df[
            df.apply(
                lambda row: any(
                    "à compléter" in str(val).lower() or "coffre" in str(val).lower()
                    for val in row
                ),
                axis=1
            )
        ]
        
        today = datetime.now()
        year = today.strftime("%Y")
        month = today.strftime("%m")
        day_str = today.strftime("%d-%m-%Y")
        
        if len(dfquerytopush) > 0:
            logger.info(f"Nomentity_name10e total de lignes à uploader : {len(dfquerytopush)}")  
            output_dir_ok = os.path.join(self.base_path, 'INSERT_FLOW', 'OK', year, month, day_str)
            os.makedirs(output_dir_ok, exist_ok=True)
            output_file_ok = os.path.join(output_dir_ok, f"dfquerytopush_{year}_{month}_{day_str}.csv")
            dfquerytopush.to_csv(output_file_ok, index=False, encoding='utf-8', sep=';')
            
            self.dfquerytopush = dfquerytopush
            logger.info(f"DataFrame enregistré dans {output_file_ok}")
        
        if len(df_with_incomplete) > 0:
            logger.info(f"Nomentity_name10e total de lignes erronées : {len(df_with_incomplete)}")  
            output_dir_error = os.path.join(self.base_path, 'INSERT_FLOW', 'ERROR', year, month, day_str)
            os.makedirs(output_dir_error, exist_ok=True)
            output_file_ko = os.path.join(output_dir_error, f"df_with_incomplete_{year}_{month}_{day_str}.csv")
            df_with_incomplete.to_csv(output_file_ko, index=False, encoding='utf-8', sep=';')
            self.df_with_incomplete = df_with_incomplete
            logger.info(f"DataFrame enregistré dans {output_file_ko}")
            
        
        records = []
        for _, row in dfquerytopush.iterrows():
            date_facturation = pd.to_datetime(row["PostingDate"], format="%d-%m-%Y").strftime("%Y-%m-%d")
            record = {
                "Montant_facture__c": row["Amount"],
                "Offre__c": row["ServiceOfferSF"],
                "client__c": row["GroupingCodeBCSF"],
                "Entite_de_facturation_code__c": row["EntitySF"],
                "Date_de_facturation__c": date_facturation,
                "Commercial__r": {
                    "user_external_id__c": row["MatriculeSF"]
                }

            }
            records.apentity_name11nd(record)
        
        result = {
            "records_to_push_count": len(dfquerytopush),
            "records_with_incomplete_count": len(df_with_incomplete),
            "csv_ok": output_file_ok,
            "csv_error": output_file_ko,
            "records": records
        }
        return result

    def generate_csv_data(self, records):
        """Génère un fichier CSV pour l'insertion en bulk avec les champs nécessaires"""
        if not records or not isinstance(records, list):
            logger.warning("Aucun enregistrement valide trouvé.")
            return None

        columns = [
            "Montant_facture__c", 
            "Offre__c", 
            "client__c", 
            "Entite_de_facturation_code__c", 
            "Date_de_facturation__c", 
            "Commercial__r.user_external_id__c"
        ]
        
        try:
            today = datetime.now()
            year = today.strftime("%Y")
            month = today.strftime("%m")
            day_str = today.strftime("%d-%m-%Y") 
            output_dir = os.path.join(self.base_path, 'INSERT_FLOW', 'BULK', year, month, day_str)
            os.makedirs(output_dir, exist_ok=True)

            output_file = os.path.join(output_dir, "bulk_insert.csv")
            with oentity_name11n(output_file, mode="w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file, delimiter=',', quotechar='"', quoting=csv.QUOTE_MINIMAL)
                writer.writerow(columns)
                for record in records:
                    commercial_id = record.get("Commercial__r", {}).get("user_external_id__c", "")
                    row = [
                        record.get("Montant_facture__c", ""),
                        record.get("Offre__c", ""),
                        record.get("client__c", ""),
                        record.get("Entite_de_facturation_code__c", ""),
                        record.get("Date_de_facturation__c", ""),
                        commercial_id
                    ]
                    writer.writerow(row)
                        
            logger.info(f"✅ CSV généré avec succès : {output_file}")
            return output_file
        except Exception as e:
            logger.error(f"❌ Erreur lors de la génération du CSV : {e}")
            return None

    def create_bulk_insert_job(self):
        """Crée un job d'insertion en masse"""
        logger.info(f"Création d'un job d'insertion pour l'objet {self.object_name}")
        job_data = {
            "oentity_name11ration": "insert",
            "object": self.object_name,
            "contentTyentity_name11": "CSV",
            "lineEnding": "CRLF"
        }
        response = requests.post(f"{self.instance_url}/services/data/v49.0/jobs/ingest", headers=self.HEADERS, json=job_data)
        job_id = response.json()["id"]
        logger.info(f"Job d'insertion créé avec ID: {job_id}")
        return job_id

    def upload_insert_csv(self, job_id, csv_file_path):
        """Upload du fichier CSV pour le job d'insertion"""
        logger.info(f"Upload des IDs pour le job ID: {job_id}")
        with oentity_name11n(csv_file_path, "rb") as f:
            csv_content = f.read()
        # Supprimer le BOM pour ne pas entity_name11rturber Salesforce
        csv_content = csv_content.decode("utf-8-sig").encode("utf-8")
        upload_headers = self.HEADERS.copy()
        upload_headers["Content-Tyentity_name11"] = "text/csv"
        response = requests.put(
            f"{self.instance_url}/services/data/v49.0/jobs/ingest/{job_id}/batches",
            headers=upload_headers,
            data=csv_content
        )
        logger.info(f"Upload terminé avec code statut: {response.status_code}")

    def close_job(self, job_id):
        """Ferme le job pour déclencher le traitement"""
        logger.info(f"Fermeture du job ID: {job_id}")
        response = requests.patch(
            f"{self.instance_url}/services/data/v49.0/jobs/ingest/{job_id}",
            headers=self.HEADERS,
            json={"state": "UploadComplete"}
        )
        logger.info(f"Job fermé avec code statut: {response.status_code}")

    def check_job_status(self, job_id):
        """Vérifie le statut du job"""
        logger.info(f"Vérification du statut du job ID: {job_id}")
        response = requests.get(f"{self.instance_url}/services/data/v49.0/jobs/ingest/{job_id}", headers=self.HEADERS)
        status = response.json()
        status_job = status.get("state")
        logger.info(f"Statut du job: {status_job}")
        return status

 
    def get_results(self, job_id):
        """Récupère les erreurs éventuelles du job et log les résultats"""
        failed_results_url = f"{self.instance_url}/services/data/v49.0/jobs/ingest/{job_id}"
        response = requests.get(failed_results_url, headers=self.HEADERS)
        
        try:
            data = response.json()
        except ValueError:
            logger.error("La réponse n'est pas un JSON valide")
            return None

        if response.status_code == 200:
            number_records_processed = data.get("numberRecordsProcessed")
            number_records_failed = data.get("numberRecordsFailed")
            logger.info(f"📌 Résultats: numberRecordsProcessed = {number_records_processed}, "
                        f"numberRecordsFailed = {number_records_failed}")
            return data
        else:
            number_records_failed = data.get("numberRecordsFailed", "N/A")
            logger.error(f"❌ Erreur lors de la récupération des résultats échoués: "
                        f"numberRecordsFailed = {number_records_failed}")
            return None
        
    def get_failed_results(self, job_id):
        failed_results_url = f"{self.instance_url}/services/data/v49.0/jobs/ingest/{job_id}/failedResults"
        response = requests.get(failed_results_url, headers=self.HEADERS)
        
        if response.status_code == 200:
            failed_records = response.text
            nb_lignes = len(failed_records.strip().splitlines()) - 1
            logger.info(f"❌ Nomentity_name10e de lignes d'enregistrements échoués : {nb_lignes}")
            
            # Création du dossier d'erreur dans INSERT_FLOW
            today = datetime.now()
            year = today.strftime("%Y")
            month = today.strftime("%m")
            day_str = today.strftime("%d-%m-%Y") 
            output_dir_error = os.path.join(self.base_path, 'INSERT_FLOW', 'ERROR', year, month, day_str)
            os.makedirs(output_dir_error, exist_ok=True)
            
            # Chemin complet pour le fichier CSV
            output_file_ko = os.path.join(output_dir_error, f"bulk_error_{year}_{month}_{day_str}.csv")
            
            # Écriture du contenu dans le fichier CSV
            with oentity_name11n(output_file_ko, "w", encoding="utf-8") as file:
                file.write(failed_records)
            logger.info(f"✅ CSV généré avec succès : {output_file_ko}")
            
            return output_file_ko
        else:
            logger.warn(f"Aucune erreur détecté lors de l'insertion : {job_id}")
            return None
        
    
    def get_success_results(self, job_id):
        success_results_url = f"{self.instance_url}/services/data/v49.0/jobs/ingest/{job_id}/successfulResults"
        response = requests.get(success_results_url, headers=self.HEADERS)
        
        if response.status_code == 200:
            success_records = response.text
            nb_lignes = len(success_records.strip().splitlines()) - 1
            logger.info(f"✅ Résultats des enregistrements reussies : {nb_lignes}")
            
            # Création du dossier d'erreur dans INSERT_FLOW
            today = datetime.now()
            year = today.strftime("%Y")
            month = today.strftime("%m")
            day_str = today.strftime("%d-%m-%Y") 
            output_dir_error = os.path.join(self.base_path, 'INSERT_FLOW', 'OK', year, month, day_str)
            os.makedirs(output_dir_error, exist_ok=True)
            
            # Chemin complet pour le fichier CSV
            output_file_ok = os.path.join(output_dir_error, f"bulk_success_{year}_{month}_{day_str}.csv")
            
            # Écriture du contenu dans le fichier CSV
            with oentity_name11n(output_file_ok, "w", encoding="utf-8") as file:
                file.write(success_records)
            logger.info(f"✅ CSV généré avec succès : {output_file_ok}")
            
            return success_records
        else:
            logger.error(f"❌ Erreur lors de la récupération des résultats réussies {success_records} ")
            return None



    # Add reporting function
   

    def validate_and_transform_df(self):
        # Étaentity_name11 1 - Définir les colonnes obligatoires
        required_columns = ['EntitySF', 'MatriculeSF', 'GroupingCodeBCSF', 'ServiceOfferSF', 'ServiceOffer']
        
        # Étaentity_name11 2 - Vérifier colonnes manquantes
        missing_cols = [col for col in self.validation_header if col not in self.df_with_incomplete.columns]
        if missing_cols:
            raise ValueError(f"Colonnes manquantes dans le DataFrame: {missing_cols}")

        # Étaentity_name11 3 - Créer une colonne Error ligne par ligne
        def detect_errors(row):
            errors = []
            for col in required_columns:
                value = str(row[col]).strip().lower()
                if "à compléter" in value or "coffre" in value:
                    errors.apentity_name11nd(f"'{col}' est manquante ou incorrecte. Correction nécessaire.")
            return "\n".join(errors) if errors else ""

        df_transformed = self.df_with_incomplete.copy()
        df_transformed["Error"] = df_transformed.apply(detect_errors, axis=1)

        # Étaentity_name11 4 - Renommer les colonnes
        df_transformed.rename(columns=self.transformation_rules_ordered, inplace=True)

        # Étaentity_name11 5 - Réordonner les colonnes
        final_column_order = list(self.transformation_rules_ordered.values())
        # if "Error" in df_transformed.columns:
        #     final_column_order.apentity_name11nd("Error")  # on garde la colonne Error à la fin
        
         # Error label column 
        
        self.df_transformed = df_transformed[final_column_order]
       
        

        # Étaentity_name11 6 - Formater la colonne InvoicedAmount
        if "InvoicedAmount" in self.df_transformed.columns:
            self.df_transformed['InvoicedAmount'] = self.df_transformed['InvoicedAmount'].astyentity_name11(str).str.replace('.', ',', regex=False)

       
        return self.df_transformed

    def send_email(self):
        envoyer_emails_depuis_dataframe(self.df_transformed, self.salesforce_recipient_mapping, self.recipient_list_bcc, self.config_file)



    def run(self):
        """Méthode principale pour lancer le processus d'insertion en masse"""
      
        records_result = self.get_records()
        csv_file_path = self.generate_csv_data(records_result["records"])
        if csv_file_path:
            logger.info("CSV prêt pour insertion")
            job_id = self.create_bulk_insert_job()
            self.upload_insert_csv(job_id, csv_file_path)
            self.close_job(job_id)
            self.check_job_status(job_id)
            logger.info("Attente de 120 secondes avant de récupérer les erreurs...")
            time.sleep(120)
            self.check_job_status(job_id)
            
            self.get_results(job_id)
            error_file_path = self.get_failed_results(job_id)
            self.get_success_results(job_id)
            
            self.validate_and_transform_df()
            self.send_email()
            send_email_with_attachment_df(self.dfquerytopush, self.recipient_list, self.config, log_filename, error_file_path)
        else:
            logger.error("Échec de la génération du CSV.")


if __name__ == "__main__":
    start_timestamp = datetime.now()
    logger.info(f"Début du processus d'insertion : {start_timestamp}")
    process = BulkInsertProcess(config_file)
    process.run()
    end_timestamp = datetime.now()
    traitement_duration = diff_time(start_timestamp, end_timestamp)
    logger.info(f"Fin du processus d'insertion : {end_timestamp} avec une durée de {traitement_duration[0]}h:{traitement_duration[1]}m:{traitement_duration[2]}s")
