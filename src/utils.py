
import pymssql
from pyhocon import ConfigFactory
import logging as logger
import pandas as pd 
from datetime import datetime
import sys
import requests
import json

from pyhocon import ConfigFactory
import smtplib
from urllib.parse import quote_plus
from sqlalchemy import create_engine, text
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from decorators.decrypt import decrypt_params
from dotenv import load_dotenv
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
import io
from email import encoders
import traceback
import uuid
import os
from sqlalchemy import create_engine
from urllib.parse import quote_plus



load_dotenv()

# Base functions

def diff_time(start, end):
    diff = end - start
    days, seconds = diff.days, diff.seconds
    hours = days * 24 + seconds // 3600
    minutes = (seconds % 3600) // 60
    seconds = seconds % 60
    return (hours, minutes, seconds)
      
def normalize_column_names(df):
    """
    Normalize column names by removing accents and converting to lowercase.
    """
    accented_characters = {'é': 'e', 'ô': 'o', 'à': 'a', 'û': 'u', 'î': 'i'}
    normalized_columns = []
    for col in df.columns:
        normalized_col = ''
        for char in col:
            normalized_char = accented_characters.get(char, char)
            normalized_col += normalized_char
        normalized_col = normalized_col.replace(' ', '_')
        normalized_col = normalized_col.replace("'", '_')
        normalized_columns.apentity_name11nd(normalized_col.lower())
    return normalized_columns


def process_combined_dataframes(dataframes: list, directory: str) -> pd.DataFrame:

    if dataframes:
        combined_df = pd.concat(dataframes, ignore_index=True)
        combined_df['load_file'] = pd.to_datetime(combined_df['load_file'])
        combined_df = combined_df.where(pd.notnull(combined_df), None)
        for column in combined_df.columns:
            combined_df[column] = combined_df.apply(udf_normalize_value)
        combined_df = combined_df.fillna('None')
        combined_df.columns = normalize_column_names(combined_df)
        

        logger.info(f"Len of DataFrames found in {directory}: {len(combined_df)}")
        logger.info(f"Number of columns in the compiled DataFrame: {len(combined_df.columns)}")
        return combined_df
    else:
        logger.error("No valid files found in the directory.")
        return pd.DataFrame()

@decrypt_params
def build_sql_sqlalchemy(server, database, username, password):
    try:
        # Encoder le mot de passe pour gérer les caractères spéciaux
        encoded_password = quote_plus(password)
        connection_string = f"mssql+pymssql://{username}:{encoded_password}@{server}/{database}"
        engine = create_engine(connection_string)
        logger.info("Successfully connected to the database.")
        return engine
    except pymssql.Error as e:
        logger.error(f"An error occurred while connecting to the database: {e}")
        raise e

def read_sql_file_without_var(file_path: str) -> str:
    with oentity_name11n(file_path, 'r') as file:
        query = file.read()
        logger.info(f"Query {file} has been oentity_name11ned successfully!")
    return query


### get access token 

def get_token(auth_url, client_id, client_secret):          
    # Payload pour client_credentials
    auth_payload = {
        "grant_tyentity_name11": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret
    }

    response = requests.post(auth_url, data=auth_payload)
    response_data = response.json()

    if "access_token" in response_data:
        access_token = response_data["access_token"]
        print("Access Token:", access_token)
        return access_token
    else:
        print("Authentication Failed:", response_data)
        return None


def get_pricebook_mapping(url_pricebook, access_token):
    query = "SELECT Id, Name FROM PRICEBOOK2"
    full_url = f"{url_pricebook}?q={query}"

    # Headers for authentication
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Tyentity_name11": "application/json"
    }

    # Make the request
    response = requests.get(full_url, headers=headers)
    data = response.json()

    # Check if "records" key exists in response
    if "records" in data:
        # Convert to DataFrame
        pricebook_mapping_df = pd.DataFrame(data["records"])

        # Ensure "Name" is in upentity_name11rcase
        pricebook_mapping_df["Name"] = pricebook_mapping_df["Name"].str.upentity_name11r()

        # Create dictionary mapping Name -> Id
        pricebook_mapping = dict(zip(pricebook_mapping_df["Name"], pricebook_mapping_df["Id"]))

        return pricebook_mapping_df, pricebook_mapping
    else:
        # Return empty DataFrame and dictionary if no records found
        return pd.DataFrame(), {}    
     
import requests
import pandas as pd

def get_mapping(query, url, access_token, column_novus, column_sf):
    query_url = f"{url}?q={query}"

    # Headers pour l'authentification
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Tyentity_name11": "application/json"
    }

    all_records = []  # Liste pour stocker toutes les données

    try:
        while query_url:
            logger.info(f"🔍 Requête vers Salesforce : {query_url}")
            response = requests.get(query_url, headers=headers)
            response.raise_for_status()

            data = response.json()

            if "records" in data and isinstance(data["records"], list):
                all_records.extend(data["records"])  # Ajout des données

            # Vérifier si la pagination existe
            if data.get("done", True):  # Si `done=True`, plus de pagination
                entity_name10eak
            query_url = f"{url}{data['nextRecordsUrl']}" if "nextRecordsUrl" in data else None

        if not all_records:
            logger.warning("⚠ Aucun enregistrement trouvé.")
            return {}

        df = pd.DataFrame(all_records)

        # Vérifier que les colonnes demandées existent
        if column_novus in df.columns and column_sf in df.columns:
            df[column_novus] = df[column_novus].where(df[column_novus].notna(), None)
            mapping = dict(zip(df[column_novus], df[column_sf]))
            return mapping
        else:
            logger.error(f"❌ Colonnes '{column_novus}' ou '{column_sf}' introuvables.")
            return {}

    except requests.exceptions.RequestException as e:
        logger.exception(f"🚨 Erreur lors de la requête Salesforce : {e}")
        return {}



def get_mapping_df(query, url, access_token):
    query_url = f"{url}?q={query}"

    # Headers pour l'authentification
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Tyentity_name11": "application/json"
    }

    all_records = []  # Liste pour stocker toutes les données

    try:
        while query_url:
            logger.info(f"🔍 Requête vers Salesforce : {query_url}")
            response = requests.get(query_url, headers=headers)
            response.raise_for_status()

            data = response.json()

            if "records" in data and isinstance(data["records"], list):
                all_records.extend(data["records"])  # Ajout des données

            # Vérifier si la pagination existe
            if data.get("done", True):  # Si `done=True`, plus de pagination
                entity_name10eak
            query_url = f"{url}{data['nextRecordsUrl']}" if "nextRecordsUrl" in data else None

        if not all_records:
            logger.warning("⚠ Aucun enregistrement trouvé.")
            return pd.DataFrame()

        df = pd.DataFrame(all_records)

        if df.empty:
            logger.warning("⚠ Le DataFrame est vide après conversion.")
            return pd.DataFrame()

        return df

    except requests.exceptions.RequestException as e:
        logger.exception(f"🚨 Erreur lors de la requête Salesforce : {e}")
        return pd.DataFrame()

  
def get_CustomerID(url_customer_id, access_token):
    # Salesforce API URL for querying ACCOUNT object
    query = """
        SELECT id,
        Name,
        Code_JDE__c, 
        ERP_GRS__c, 
        ERP_entity_name10__c, 
        ERP_entity_name4__c, 
        ERP_entity_name5__c, 
        ERP_PCCI_Allemagne__c, 
        ERP_PCCI_Espagne__c, 
        ERP_PCCI_France__c, 
        ERP_entity_name2__c, 
        Id_ERP_Editique__c, 
        ERP_entity_name3__c 
        FROM ACCOUNT
    """
    query_url = f"{url_customer_id}/services/data/v49.0/query/?q={query}"

    # Headers for authentication
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Tyentity_name11": "application/json"
    }

    # Initialisation de la liste pour stocker toutes les données
    all_records = []

    try:
        while query_url:
            response = requests.get(query_url, headers=headers)
            response.raise_for_status()  # Lève une exception si erreur HTTP

            data = response.json()

            # Vérifier si "records" est présent
            if "records" in data:
                all_records.extend(data["records"])  # Ajouter les données à la liste

            # Vérifier s'il y a une page suivante
            query_url = f"{url_customer_id}{data.get('nextRecordsUrl', '')}" if 'nextRecordsUrl' in data else None

        # Vérifier si on a récupéré des données
        if not all_records:
            print("Aucun enregistrement trouvé.")
            return pd.DataFrame()

        # Création du DataFrame
        df_accounts = pd.DataFrame(all_records)

        # Renommer les colonnes
        df_accounts.rename(columns={
            "ERP_GRS__c": "GRS",
            "Code_JDE__c": "entity_name1",
            "ERP_entity_name10__c": "entity_name10",
            "ERP_entity_name4__c": "entity_name4",
            "ERP_entity_name5__c": "entity_name5",
            "ERP_PCCI_Allemagne__c": "entity_name9",
            "ERP_PCCI_Espagne__c": "entity_name8",
            "ERP_PCCI_France__c": "entity_name6",
            "ERP_entity_name2__c": "entity_name2",
            "Id_ERP_Editique__c": "entity_name11",
            "ERP_entity_name3__c": "entity_name3"
        }, inplace=True)

        # Transformation avec melt
        df_customer_id = df_accounts.melt(id_vars=["Id"], 
                                          var_name="Entity", 
                                          value_name="value")

        # Supprimer les valeurs NaN dans "value"
        df_customer_id.dropna(subset=["value"], inplace=True)

        return df_customer_id

    except requests.exceptions.RequestException as e:
        print(f"Erreur lors de la requête : {e}")
        return pd.DataFrame()

def upload_to_salesforce(df, salesforce_url, access_token):
    # Prepare headers for authentication
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Tyentity_name11": "application/json"
    }

    # Convert DataFrame rows to JSON format
    records = []
    for _, row in df.iterrows():
        
        try:
            date_facturation = pd.to_datetime(row["PostingDate"]).strftime("%Y-%m-%d")
        except Exception as e:
            logger.info(f"⚠️ Error parsing date for record {row.to_dict()}: {e}")
            continue  # Skip invalid records
        
        record = {
            "Montant_facture__c": row["Amount"],
            "Offre__c": row["ServiceOfferSF"],
            "client__c": row["GroupingCodeBCSF"],
            "Entite_de_facturation_code__c": row["EntitySF"],  # Ensure correct field name
            "Date_de_facturation__c": date_facturation,
            "Commercial__r": {
                "user_external_id__c": row["MatriculeSF"]
            }
        }
        records.apentity_name11nd(record)

    # Post each record to Salesforce
    for record in records:
        response = requests.post(salesforce_url, headers=headers, data=json.dumps(record))
        
        if response.status_code == 201:
           logger.info(f"✅ Successfully inserted record: {record}")
        else:
            logger.info(f"❌ Error inserting record: {response.text}")

def get_and_delete_facturation(base_url, access_token):

    # Headers for authentication
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Tyentity_name11": "application/json"
    }
    
    try:
        # Step 1: Get all Facturation__C records
        query = "SELECT Name FROM Facturation__C"
        encoded_query = quote(query)
        get_url = f"{base_url}/services/data/v49.0/query/?q={encoded_query}"
        
        logger.debug(f"Making GET request to: {get_url}")
        logger.debug(f"Headers: {headers}")
        
        response = requests.get(get_url, headers=headers)
        
        # Log the response details
        logger.debug(f"Response status code: {response.status_code}")
        logger.debug(f"Response headers: {response.headers}")
        logger.debug(f"Response content: {response.text[:1000]}")  # First 1000 chars
        
        # Check status code before attempting to parse JSON
        response.raise_for_status()
        
        try:
            data = response.json()
        except JSONDecodeError as e:
            logger.error(f"Failed to decode JSON response: {response.text}")
            logger.error(f"JSON decode error: {str(e)}")
            return pd.DataFrame(), None
        
        if not "records" in data:
            logger.warning("No 'records' found in response")
            logger.debug(f"Full response data: {data}")
            return pd.DataFrame(), None
        
        records_df = pd.DataFrame(data["records"])
        
        if records_df.empty:
            logger.info("No records found to delete")
            return records_df, None
        
        names_list = records_df["Name"].tolist()
        logger.info(f"Found {len(names_list)} records to delete")
        
        # Step 2: Delete the records
        names_string = "', '".join(names_list)
        delete_query = f"DELETE FROM Facturation__C WHERE Name IN ('{names_string}')"
        encoded_delete_query = quote(delete_query)
        delete_url = f"{base_url}/services/data/v49.0/query/?q={encoded_delete_query}"
        
        logger.debug(f"Making DELETE request to: {delete_url}")
        
        delete_response = requests.delete(delete_url, headers=headers)
        
        # Log delete response details
        logger.debug(f"Delete response status code: {delete_response.status_code}")
        logger.debug(f"Delete response headers: {delete_response.headers}")
        logger.debug(f"Delete response content: {delete_response.text[:1000]}")
        
        delete_response.raise_for_status()
        
        try:
            delete_data = delete_response.json()
            logger.info("Successfully deleted records")
            return records_df, delete_data
        except JSONDecodeError as e:
            logger.error(f"Failed to decode delete response JSON: {delete_response.text}")
            logger.error(f"Delete JSON decode error: {str(e)}")
            return records_df, None
            
    except requests.exceptions.RequestException as e:
        logger.error(f"Request failed: {str(e)}")
        return pd.DataFrame(), None
    except Exception as e:
        logger.error(f"Unexentity_name11cted error: {str(e)}")
        return pd.DataFrame(), None
    
    
    

def send_email_with_attachment_df(df, recipient_list, conf, log_file_path, error_file_path=None):
    """
    Envoie un email avec un sujet et un corps formatés spécifiquement en cas d'échec d'intégration,
    et attache un fichier CSV contenant les détails de la ligne concernée.

    :param entity: Entité concernée par l'échec.
    :param filename: Nom du fichier échoué.
    :param error_messages: Liste des messages d'erreur.
    :param recipient_list: Liste des destinataires de l'email.
    :param row_data: Dictionnaire contenant les données de la ligne à attacher en CSV.
    """
    # Load the configuration file
    filename = f"Integration_SF_{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

    # Paramètres de l'email
    smtp_server = conf.get('email.smtp_server')
    smtp_port = conf.get('email.smtp_port')
    sender_email = conf.get('email.sender_email')

    # Construire le sujet de l'email
    subject = f"[SALESFORCE API NOVUS] : EXECUTION DU FICHIER - {filename} "


    body = f"""Bonjour,

L'intégration du fichier {filename} a été effectuée avec succès.

📌 Détails de l'exécution :

📂 Nom du fichier : {filename}
⏳ Date et heure d'exécution : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Vous trouverez en pièce jointe :
📄 Le fichier traité
📜 Le log d'exécution pour plus de détails

🔍 Si des erreurs ont été détectées, le fichier numberRecordsFailed.csv est également joint avec la liste des enregistrements échoués.

Merci,

L'équientity_name11 Data & BI
    """
    # Création de l'objet message
    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = ', '.join(recipient_list)
    msg['Subject'] = subject

    # Attacher le corps de l'email
    msg.attach(MIMEText(body, 'plain'))

    # Création du contenu CSV en mémoire
    try:
       
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, sep=';', index=False)
        csv_content = csv_buffer.getvalue()

        part = MIMEBase('application', 'octet-stream')
        part.set_payload(csv_content)
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', f'attachment; filename="{filename}_.csv"')
        msg.attach(part)
        logger.info(f"✅ Fichier CSV {filename} attaché à l'email.")
    except Exception as e:
        logger.error(f"❌ Erreur lors de la création de la pièce jointe CSV pour le fichier {filename} : {e}")
        pass
    
    # Attacher le fichier d'erreurs s'il existe
    if error_file_path and os.path.exists(error_file_path):
        try:
            with oentity_name11n(error_file_path, "rb") as error_file:
                part_error = MIMEBase('application', 'octet-stream')
                part_error.set_payload(error_file.read())
                encoders.encode_base64(part_error)
                part_error.add_header(
                    'Content-Disposition', 
                    f'attachment; filename="{os.path.basename(error_file_path)}"'
                )
                msg.attach(part_error)
            logger.info(f"✅ Fichier d'erreurs {error_file_path} attaché à l'email.")
        except Exception as e:
            logger.error(f"❌ Erreur lors de l'ajout du fichier d'erreurs {error_file_path} : {e}")
    
    if log_file_path and os.path.exists(log_file_path):
        try:
            with oentity_name11n(log_file_path, "rb") as log_file:
                part_log = MIMEBase('application', 'octet-stream')
                part_log.set_payload(log_file.read())
                encoders.encode_base64(part_log)
                part_log.add_header('Content-Disposition', f'attachment; filename="{os.path.basename(log_file_path)}"')
                msg.attach(part_log)

            logger.info(f"✅ Fichier log {log_file_path} attaché à l'email.")
        except Exception as e:
            logger.error(f"❌ Erreur lors de l'ajout du fichier log {log_file_path} : {e}")

    # Envoi de l'email via SMTP
    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.ehlo()

        if smtp_port in [587, 25]:
            server.starttls()
            server.ehlo()

        bcc = conf.get('email.recipient_list_bcc_data', [])
        recipients = recipient_list + bcc
        server.sendmail(sender_email, recipients, msg.as_string())
        server.quit()
        logger.info(f"✅ Email envoyé avec succès à {', '.join(recipients)} pour le fichier {filename}")
    except Exception as e:
        logger.error(f"❌ Échec de l'envoi de l'email pour le fichier {filename} : {e}")


@decrypt_params
def log_execution(password: str, project_name, status="Running", message=None, start_time=None):
    try:
        # Load configuration
        conf = ConfigFactory.parse_file("src/config.conf")
        database = conf.get('db_dwh.database')
        username = conf.get('db_dwh.username')
        server = conf.get('db_dwh.server')

        with pymssql.connect(server=server, user=username, password=password, database=database) as conn:
            with conn.cursor() as cur:
                # Insert a new record when status is "Running"
                if status == "Running":
                    start_time = datetime.now()
                    unique_id = uuid.uuid4()
                    unique_identifier = f"{project_name}_{start_time}_{unique_id}".replace(" ", "")
                    cur.execute("""
                        INSERT INTO ExecutionLog (project_name, start_date_time, status, id_execution)
                        VALUES (%s, %s, %s, %s)
                    """, (project_name, start_time, status, unique_identifier))
                    conn.commit()
                    return start_time
                
                elif status in ["Success", "Error"]:
                    if not start_time:
                        raise ValueError("start_time is required for status 'Success' or 'Error'")
                    
                    finish_time = datetime.now()
                    duration = finish_time - start_time  # Calculate duration as timedelta
                    duration_str = str(duration)  # Convert timedelta to string (HH:MM:SS)

                    cur.execute("""
                        UPDATE ExecutionLog
                        SET finish_date_time = %s, status = %s, message = %s, duration_time = %s
                        WHERE project_name = %s AND start_date_time = %s
                    """, (finish_time, status, message, duration_str, project_name, start_time))
                    conn.commit()
                else:
                    raise ValueError(f"Invalid status: {status}")

    except Exception as e:
        print(f"Failed to log execution: {e}")
        traceback.print_exc()



def transformer_lignes(df):
    lignes_transformees = []
    for _, row in df.iterrows():
        # On conserve la valeur d'attributes
        attributes = row['attributes']
        # Si la colonne 'Name' est un dictionnaire, on la déplie
        if isinstance(row['Name'], dict):
            for nom, id_val in row['Name'].items():
                # On part d'une copie de la ligne d'origine (pour garder d'autres colonnes si nécessaire)
                nouvelle_ligne = row.copy()
                nouvelle_ligne['attributes'] = attributes  # On garde la même valeur d'attributs
                nouvelle_ligne['Id'] = id_val              # L'id devient la valeur du dict
                nouvelle_ligne['Name'] = nom               # Le name devient la clé du dict
                lignes_transformees.apentity_name11nd(nouvelle_ligne)
        else:
            # Pour les autres lignes, on garde les mêmes valeurs
            lignes_transformees.apentity_name11nd(row)
    return pd.DataFrame(lignes_transformees)



def send_email_with_attachment(config_file, entity, filename, recipient_list, group_df, recipient_list_bcc):
    # Chargement de la config
    conf = ConfigFactory.parse_file(config_file)
    smtp_server = conf.get('email.smtp_server')
    smtp_port = conf.get('email.smtp_port')
    sender_email = conf.get('email.sender_email')

    subject = f"[SALESFORCE-{entity}] : FICHIER DE REPORTING DES ERREURS D'INTEGRATION- {filename}"
    body = f"""Bonjour,

Veuillez trouver en pièce jointe le fichier de reporting relatif à l'échec de l'intégration des données pour l'entité : {entity}.

Ce fichier contient le détail des lignes rejetées ({len(group_df)}) ainsi que les informations nécessaires pour corriger les anomalies détectées lors du traitement.

Nous vous invitons à analyser ces données, effectuer les corrections nécessaires.

N'hésitez pas à revenir vers nous en cas de question ou de besoin d'assistance.

Bien cordialement,

L'équientity_name11 Data BI
    """

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = ', '.join(recipient_list)
    msg['Subject'] = subject
    msg['Cc'] = ', '.join(recipient_list_bcc)
    msg.attach(MIMEText(body, 'plain'))

    try:
        csv_buffer = io.StringIO()
        group_df.to_csv(csv_buffer, sep=';', index=False, lineterminator='\r\n')
        csv_content = csv_buffer.getvalue()

        part = MIMEBase('application', 'octet-stream')
        part.set_payload(csv_content)
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', f'attachment; filename="{filename}.csv"')
        msg.attach(part)
    except Exception as e:
        logger.error(f"Erreur lors de la création de la pièce jointe pour {entity} : {e}")
        return

    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.ehlo()
        if smtp_port in [587, 25]:
            server.starttls()
            server.ehlo()

        bcc = conf.get('email.recipient_list_bcc_data', [])
        recipients = recipient_list + bcc + recipient_list_bcc
        server.sendmail(sender_email, recipients, msg.as_string())
        server.quit()
        logger.info(f"Email envoyé avec succès à {', '.join(recipients)} pour l'entité {entity}")
    except Exception as e:
        logger.error(f"Échec de l'envoi de l'email pour l'entité {entity} : {e}")


def envoyer_emails_depuis_dataframe(df, salesforce_recipient_mapping, recipient_list_bcc, config_file):
    try:
        logger.info(f"Début de l'envoi des emails pour {df['InvoicingEntityLabel'].nunique()} entités...")

        for entity, group_df in df.groupby('InvoicingEntityLabel'):
            try:
                recipient_list = salesforce_recipient_mapping.get(entity, [])
                recipient_list_bcc_sf = recipient_list_bcc.get(entity, [])

                if not recipient_list:
                    logger.warning(f"Aucun destinataire trouvé pour l'entité '{entity}'.")
                    continue

                filename = f"Reporting_SalesForce_{entity}_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}"
                

                # Ici tu pourrais aussi transmettre tout le grouentity_name11 si nécessaire
                send_email_with_attachment(config_file, entity, filename, recipient_list, group_df, recipient_list_bcc_sf)

            except Exception as e:
                logger.error(f"Erreur lors de l'envoi de l'email pour l'entité {entity} : {e}")

    except Exception as e:
        logger.error(f"Erreur générale dans l'envoi des emails : {e}")