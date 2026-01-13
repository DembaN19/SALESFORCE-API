
import requests
import csv
import os
from datetime import datetime
from urllib.parse import quote
from src.utils import *
from src.setup import *
import time


class BulkDeleteProcess:
    def __init__(self, config_file):
        # Charger la configuration et initialiser les paramètres
        self.config = ConfigFactory.parse_file(config_file)
        self.instance_url = self.config.get('sforce_access.instance_url')
        self.auth_url = self.config.get('sforce_access.auth_url')
        self.client_id = self.config.get('sforce_access.client_id')
        self.client_secret = self.config.get('sforce_access.client_secret')
        self.username = self.config.get('sforce_access.username')
        self.password = self.config.get('sforce_access.password')
        self.base_path = self.config.get('pathsfolders.archfiles')
        
        self.access_token = get_token(self.auth_url, self.client_id, self.client_secret)
        self.object_name = "Facturation__c"  # Modifiez si besoin
        
        self.HEADERS = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Tyentity_name11": "application/json"
        }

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

    def get_salesforce_records(self, fields):
        """Récupère les enregistrements Salesforce filtrés par Year__c = '2024'"""
        field_list = ", ".join(fields)
        query = f"SELECT {field_list} FROM {self.object_name}"
        encoded_query = quote(query)

        get_url = f"{self.instance_url}/services/data/v49.0/query/?q={encoded_query}"
        all_records = []

        while get_url:
            response = requests.get(get_url, headers=self.HEADERS)

            if response.status_code == 200:
                data = response.json()
                all_records.extend(data.get("records", []))  # Ajouter les enregistrements récupérés

                # Vérifier s'il y a une URL pour les résultats suivants
                get_url = f"{self.instance_url}{data.get('nextRecordsUrl')}" if "nextRecordsUrl" in data else None
            else:
                logger.error("Erreur lors de la récupération des enregistrements : %s", response.text)
                return None

        logger.info("Récupération de %d enregistrements réussie", len(all_records))
        return all_records




    def generate_csv_data(self, records):
        """Génère un fichier CSV avec uniquement la colonne 'Id'"""
        if not records or not isinstance(records, list):
            logger.warning("Aucun enregistrement valide trouvé.")
            return None

        # Extraire les IDs
        ids = [record["Id"] for record in records if "Id" in record and record["Id"]]
        if not ids:
            logger.warning("Aucun ID valide trouvé dans les enregistrements.")
            return None

        try:
            today = datetime.now()
            year = today.strftime("%Y")
            month = today.strftime("%m")
            day_str = today.strftime("%d-%m-%Y") 
            output_dir = os.path.join(self.base_path, 'DELETE_FLOW', year, month, day_str)
            os.makedirs(output_dir, exist_ok=True)

            output_file = os.path.join(output_dir, "bulk_delete.csv")
            with oentity_name11n(output_file, mode="w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file, delimiter=',', quotechar='"', quoting=csv.QUOTE_MINIMAL)
                writer.writerow(["Id"])
                for record_id in ids:
                    writer.writerow([record_id])
                    
            logger.info(f"✅ CSV généré avec succès : {output_file}")
            return output_file
        except Exception as e:
            logger.error(f"❌ Erreur lors de la génération du CSV : {e}")
            return None

    def create_bulk_delete_job(self):
        """Crée un job de suppression en masse"""
        logger.info(f"Création d'un job de suppression pour l'objet {self.object_name}")
        job_data = {
            "oentity_name11ration": "delete",
            "object": self.object_name,
            "contentTyentity_name11": "CSV",
            "lineEnding": "CRLF"
        }
        response = requests.post(f"{self.instance_url}/services/data/v49.0/jobs/ingest", headers=self.HEADERS, json=job_data)
        job_id = response.json()["id"]
        logger.info(f"Job de suppression créé avec ID: {job_id}")
        return job_id

    def upload_delete_csv(self, job_id, csv_file_path):
        """Upload du fichier CSV contenant les IDs à supprimer"""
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

    def get_failed_results(self, job_id):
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

    def run(self):
        """Méthode principale pour lancer tout le processus de suppression en masse"""
        fields = self.get_salesforce_fields()
        if fields:
            records = self.get_salesforce_records(fields)
            csv_file_path = self.generate_csv_data(records)
            if csv_file_path:
                logger.info("CSV prêt pour suppression")
                job_id = self.create_bulk_delete_job()
                self.upload_delete_csv(job_id, csv_file_path)
                self.close_job(job_id)
                self.check_job_status(job_id)
                logger.info("Attente de 150 secondes avant de récupérer les erreurs...")
                time.sleep(150)
                self.check_job_status(job_id)
    
            
                self.get_failed_results(job_id)
            else:
                logger.error("Échec de la génération du CSV.")
        else:
            logger.error("Échec de la récupération des champs Salesforce.")
        


if __name__ == "__main__":
    start_timestamp = datetime.now()
    logger.info(f"Début du processus de Suppression : {start_timestamp}")
    process = BulkDeleteProcess(config_file)
    process.run()
    end_timestamp = datetime.now()
    traitement_duration = diff_time(start_timestamp, end_timestamp)
    logger.info(f"Fin du procesus de Suppression : {end_timestamp} avec une durée de {traitement_duration[0]}h:{traitement_duration[1]}m:{traitement_duration[2]}s")
