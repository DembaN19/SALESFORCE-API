import requests
import csv
import os
from datetime import datetime
import pandas as pd

from src.utils import *
from src.setup import *
from urllib.parse import quote
from json.decoder import JSONDecodeError


config = ConfigFactory.parse_file(config_file)
instance_url = config.get('sforce_access.instance_url')
auth_url = config.get('sforce_access.auth_url')
client_id = config.get('sforce_access.client_id')
client_secret = config.get('sforce_access.client_secret')
queryEntitypath = config.get('sql_path.sql_mapping_entity')
query_matricule = config.get('sql_path.sql_mapping_matricule')
query_customer = config.get('sql_path.sql_mapping_customer')
query_entity = read_sql_file_without_var(queryEntitypath)
query_matricule = read_sql_file_without_var(query_matricule)
query_customer = read_sql_file_without_var(query_customer)
url_base = config.get('sforce_access.url_base')
url_customer_id = config.get('sforce_access.url_customer_id')
url_pricebook = config.get('sforce_access.url_pricebook')
base_path = config.get('pathsfolders.archfiles_budget')
query_user = config.get('sql_path.sql_mapping_user')
query_user = read_sql_file_without_var(query_user)
commercial_mapping = config.get('commercial_mapping')
def get_salesforce_fields(config, headers):
    instance_url = config.get('sforce_access.instance_url')
    object_name = "user"  # À modifier si besoin
    describe_url = f"{instance_url}/services/data/v49.0/sobjects/{object_name}/describe"
    response = requests.get(describe_url, headers=headers)
    if response.status_code == 200:
        fields = response.json()["fields"]
        field_names = [field["name"] for field in fields]
        logger.info(f"Champs récupérés avec succès : {field_names}")
        return field_names
    else:
        logger.error(f"Erreur lors de la récupération des champs : {response.text}")
        return None

def get_headers(access_token):
    return {
        "Authorization": f"Bearer {access_token}",
        "Content-Tyentity_name11": "application/json"
    }
access_token = get_token(auth_url, client_id, client_secret)
headers = get_headers(access_token)
result = get_salesforce_fields(config, headers)

# récupère ça : SELECT Id, Entity__c, Customer_Novus__c, Customer_SF__c FROM Mapping_Customer__mdt

 # Step 1: Get all Facturation__C records
def get_mapping_customer_df(base_url, headers, logger):
    query = """SELECT id,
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

    if "records" not in data:
        logger.warning("No 'records' found in response")
        logger.debug(f"Full response data: {data}")
        return pd.DataFrame(), None

    records_df = pd.DataFrame(data["records"])
    return records_df, data

df, data = get_mapping_customer_df(instance_url, headers, logger)





def get_salesforce_fields(instance_url, object_name, HEADERS):
    """Récupère dynamiquement tous les champs d'un objet Salesforce"""
    describe_url = f"{instance_url}/services/data/v49.0/sobjects/{object_name}/describe"
    response = requests.get(describe_url, headers=HEADERS)

    if response.status_code == 200:
        fields = response.json()["fields"]
        field_names = [field["name"] for field in fields]
        logger.info(f"Champs récupérés avec succès : {field_names}")
        return field_names
    else:
        logger.error(f"Erreur lors de la récupération des champs : {response.text}")
        return None

fields = get_salesforce_fields(instance_url, "Facturation__c", headers)

def get_salesforce_records(instance_url, object_name, HEADERS, fields):
    """Récupère les enregistrements Salesforce filtrés par Year__c = '2024'"""
    field_list = ", ".join(fields)
    query = f"SELECT {field_list} FROM {object_name}"
    encoded_query = quote(query)

    get_url = f"{instance_url}/services/data/v49.0/query/?q={encoded_query}"
    all_records = []

    while get_url:
        response = requests.get(get_url, headers=HEADERS)

        if response.status_code == 200:
            data = response.json()
            all_records.extend(data.get("records", []))  # Ajouter les enregistrements récupérés

            # Vérifier s'il y a une URL pour les résultats suivants
            get_url = f"{instance_url}{data.get('nextRecordsUrl')}" if "nextRecordsUrl" in data else None
        else:
            logger.error("Erreur lors de la récupération des enregistrements : %s", response.text)
            return None

    logger.info("Récupération de %d enregistrements réussie", len(all_records))
    return all_records




all_records = get_salesforce_records(instance_url, "user", headers, fields)
df = pd.json_normalize(all_records) 


def get_config(config_file):
    return ConfigFactory.parse_file(config_file)

def get_engine_dwh(config):
    return build_sql_sqlalchemy(
        config.get('db_dwh.server'),
        config.get('db_dwh.database'),
        config.get('db_dwh.username'),
        config.get('db_dwh.password')
    )

def get_access_token(config):
    return get_token(
        auth_url,
        client_id,
        client_secret
    )



def get_salesforce_fields(config, headers):
    instance_url = config.get('sforce_access.instance_url')
    object_name = "client__c"  # À modifier si besoin
    describe_url = f"{instance_url}/services/data/v49.0/sobjects/{object_name}/describe"
    response = requests.get(describe_url, headers=headers)
    if response.status_code == 200:
        fields = response.json()["fields"]
        field_names = [field["name"] for field in fields]
        logger.info(f"Champs récupérés avec succès : {field_names}")
        return field_names
    else:
        logger.error(f"Erreur lors de la récupération des champs : {response.text}")
        return None



def get_records(config, engineDWH, access_token):
    # Lecture de la requête pour récupérer les données
    querydf = read_sql_file_without_var(config.get('sql_path.sql_dwh_data'))
    engineDWH = build_sql_sqlalchemy(
        config.get('db_dwh.server'),
        config.get('db_dwh.database'),
        config.get('db_dwh.username'),
        config.get('db_dwh.password')
    )

    df = pd.read_sql(querydf, engineDWH)
    df = df.replace({None: ''})
    logger.info(f"Dataframe initial avec {len(df)} lignes")
    
    df['Entity'].unique()

    url_base = config.get('sforce_access.url_base')
    
    # Mapping pour l'entité Salesforce
    query_entity = read_sql_file_without_var(config.get('sql_path.sql_mapping_entity'))
    entity_mapping = get_mapping(query_entity, url_base, get_access_token(config), 
                                 column_novus='Entity_Name__c', column_sf='Entity_Code_SF__c')
    df['EntitySF'] = df['Entity'].apply(lambda x: entity_mapping.get(x, "À compléter"))

    # Mapping matricule
    query_matricule = read_sql_file_without_var(config.get('sql_path.sql_mapping_matricule'))
    matricule_mapping = get_mapping_df(query_matricule, url_base, get_access_token(config))
    matricule_mapping_dict = {row['Entity__c']: row['Matricule_SF__c'] 
                              for _, row in matricule_mapping.iterrows()}
    # Remplacement systématique par la valeur issue du mapping
    user_mapping = get_mapping_df(query_user, url_base,  get_access_token(config))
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
    get_customer_id = get_CustomerID(config.get('sforce_access.url_customer_id'), get_access_token(config))
    customer_id_mapping = {
        (str(row['value']), row['Entity']): str(row['Id'])
        for _, row in get_customer_id.iterrows()
    }

    # Create mapping for GroupingCode error
    grouping_code_mapping = {
        (str(row['Id']), row['Entity']): str(row['value'])
        for _, row in get_customer_id.iterrows() 
        if "coffre" in str(row['value']).lower()
    }
    
    key = ("G510044", "entity_name10")  # (value, Entity)

    if key in customer_id_mapping:
        customer_id = customer_id_mapping[key]
        print(f"Customer ID trouvé : {customer_id}")
    else:
        print("Aucune correspondance trouvée")

    
    default_grouping_id_sf = str(
            get_customer_id.loc[get_customer_id['value'].astyentity_name11(str).str.lower().str.contains("coffre"), 'Id'].iloc[0]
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

    # Création de la colonne "A créer dans Salesforce"
    df['A créer dans Salesforce'] = df.apply(
        lambda row: '' if (row['GroupingCodeBCSF'], row['Entity']) in grouping_code_mapping else row['GroupingCodeBC'],
        axis=1
    )

    df.to_csv('test_df.csv', index=False)



    # Mapping avec pricebook id
    pricebook_id = get_pricebook_mapping(config.get('sforce_access.url_pricebook'), get_access_token(config))
    if isinstance(pricebook_id, tuple):
        pricebook_id = pricebook_id[0]  # Extraction du DataFrame
    else:
        pricebook_id = pricebook_id
    pricebook_id = transformer_lignes(pricebook_id)
    service_offer_mapping = dict(zip(pricebook_id['Name'], pricebook_id['Id']))
    # ✅ Application de la transformation avec apply()
    query_ods = read_sql_file_without_var(config.get('sql_path.sql_mapping_ods'))
    ods_mapping = get_mapping_df(query_ods, url_base, access_token)
    ods_mapping_dict = {row['Entity__c']: row['ODS_IN_SF__c'] for _, row in ods_mapping.iterrows()}


    coffre_offer_mapping = dict(
    zip(ods_mapping['ODS_IN_SF__c'], ods_mapping['Id'])
    )

    # Étaentity_name11 2 : filtrer pour ne garder que les entrées non nulles
    coffre_offer_mapping = {
        k: v for k, v in coffre_offer_mapping.items() if k is not None
    }

    # Étaentity_name11 3 : mettre à jour le dictionnaire existant
    service_offer_mapping.update(coffre_offer_mapping)
    
    df['ServiceOffer'] = df.apply(
    lambda row: ods_mapping_dict.get(row['Entity'], "") if pd.isna(row['ServiceOffer']) or row['ServiceOffer'] in [None, "None", ""] else row['ServiceOffer'],
    axis=1
    )
    df['ServiceOfferSF'] = df.apply(
    lambda row: service_offer_mapping.get(row['ServiceOffer'], "À compléter"),  # Sinon, prend la valeur de `service_offer_mapping`
    axis=1
    )


    
    # Séparer les lignes complètes de celles contenant des erreurs
    dfquerytopush = df[~df.apply(lambda row: row.astyentity_name11(str).str.contains("À compléter", na=False)).any(axis=1)]

    print(f"dataframe initial : {len(df)}")
    print(f"dataframe initial : {len(dfquerytopush)}")
    # Séparation des lignes complètes et incomplètes
    df_with_incomplete = df[df.apply(lambda row: row.astyentity_name11(str).str.contains("COFFRE", na=False)).any(axis=1)]

    df_with_incomplete.to_csv("df_with_incomplete.csv", index=False)

    today = datetime.now()
    year = today.strftime("%Y")
    month = today.strftime("%m")
    day_str = today.strftime("%d-%m-%Y")
    base_path = config.get('pathsfolders.archfiles')

    if len(dfquerytopush) > 0:
        logger.info(f"Nomentity_name10e total de lignes à uploader : {len(dfquerytopush)}")
        output_dir_ok = os.path.join(base_path, 'INSERT_FLOW', 'OK', year, month, day_str)
        os.makedirs(output_dir_ok, exist_ok=True)
        output_file = os.path.join(output_dir_ok, f"dfquerytopush_{year}_{month}_{day_str}.csv")
        dfquerytopush.to_csv(output_file, index=False, encoding='utf-8')
        logger.info(f"DataFrame enregistré dans {output_file}")
    else:
        output_file = None

    if len(df_with_incomplete) > 0:
        logger.info(f"Nomentity_name10e total de lignes erronées : {len(df_with_incomplete)}")
        output_dir_error = os.path.join(base_path, 'INSERT_FLOW', 'ERROR', year, month, day_str)
        os.makedirs(output_dir_error, exist_ok=True)
        output_file_ko = os.path.join(output_dir_error, f"df_with_incomplete_{year}_{month}_{day_str}.csv")
        df_with_incomplete.to_csv(output_file_ko, index=False, encoding='utf-8')
        logger.info(f"DataFrame enregistré dans {output_file_ko}")
    else:
        output_file_ko = None

    records = []
    for _, row in dfquerytopush.iterrows():
        date_facturation = pd.to_datetime(row["PostingDate"], format="%d-%m-%Y").strftime("%Y/%m/%d")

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
        "csv_ok": output_file,
        "csv_error": output_file_ko,
        "records": records
    }
    return result

def generate_csv_data(records, base_path):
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
        output_dir = os.path.join(base_path, 'INSERT_FLOW', year, month, day_str)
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

def create_bulk_insert_job(config, headers):
    instance_url = config.get('sforce_access.instance_url')
    object_name = "Facturation__c"
    logger.info(f"Création d'un job d'insertion pour l'objet {object_name}")
    job_data = {
        "oentity_name11ration": "insert",
        "object": object_name,
        "contentTyentity_name11": "CSV",
        "lineEnding": "CRLF"
    }
    response = requests.post(f"{instance_url}/services/data/v49.0/jobs/ingest", headers=headers, json=job_data)
    job_id = response.json()["id"]
    logger.info(f"Job d'insertion créé avec ID: {job_id}")
    return job_id

def upload_insert_csv(config, headers, job_id, csv_file_path):
    instance_url = config.get('sforce_access.instance_url')
    logger.info(f"Upload des IDs pour le job ID: {job_id}")
    with oentity_name11n(csv_file_path, "rb") as f:
        csv_content = f.read()
    # Suppression du BOM
    csv_content = csv_content.decode("utf-8-sig").encode("utf-8")
    upload_headers = headers.copy()
    upload_headers["Content-Tyentity_name11"] = "text/csv"
    response = requests.put(
        f"{instance_url}/services/data/v49.0/jobs/ingest/{job_id}/batches",
        headers=upload_headers,
        data=csv_content
    )
    logger.info(f"Upload terminé avec code statut: {response.status_code}")

def close_job(config, headers, job_id):
    instance_url = config.get('sforce_access.instance_url')
    logger.info(f"Fermeture du job ID: {job_id}")
    response = requests.patch(
        f"{instance_url}/services/data/v49.0/jobs/ingest/{job_id}",
        headers=headers,
        json={"state": "UploadComplete"}
    )
    logger.info(f"Job fermé avec code statut: {response.status_code}")

def check_job_status(config, headers, job_id):
    instance_url = config.get('sforce_access.instance_url')
    logger.info(f"Vérification du statut du job ID: {job_id}")
    response = requests.get(f"{instance_url}/services/data/v49.0/jobs/ingest/{job_id}", headers=headers)
    status = response.json()
    logger.info(f"Statut du job: {status}")
    return status

def get_failed_results(config, headers, job_id):
    instance_url = config.get('sforce_access.instance_url')
    failed_results_url = f"{instance_url}/services/data/v49.0/jobs/ingest/{job_id}/failedResults"
    response = requests.get(failed_results_url, headers=headers)
    if response.status_code == 200:
        failed_records = response.text
        logger.info(f"📌 Résultats des enregistrements échoués : {failed_records}")
        return failed_records
    else:
        logger.error(f"❌ Erreur lors de la récupération des résultats échoués : {response.text}")
        return None

def run_bulk_insert_process(config_file):
    config = get_config(config_file)
    engineDWH = get_engine_dwh(config)
    access_token = get_access_token(config)
    headers = get_headers(access_token)
    
    # Optionnel : récupération des champs Salesforce
    result = get_salesforce_fields(config, headers)
    
    records_result = get_records(config, engineDWH, access_token)
    base_path = config.get('pathsfolders.archfiles')
    csv_file_path = generate_csv_data(records_result["records"], base_path)
    if csv_file_path:
        logger.info("CSV prêt pour insertion")
        job_id = create_bulk_insert_job(config, headers)
        upload_insert_csv(config, headers, job_id, csv_file_path)
        close_job(config, headers, job_id)
        check_job_status(config, headers, job_id)
        get_failed_results(config, headers, job_id)
        send_email_with_attachment_df(records_result["records"], config.get('email.recipient_list'), config, log_filename)
    else:
        logger.error("Échec de la génération du CSV.")

if __name__ == "__main__":
    start_timestamp = datetime.now()
    logger.info(f"Début du processus d'insertion : {start_timestamp}")
    run_bulk_insert_process(config_file)
    end_timestamp = datetime.now()
    traitement_duration = diff_time(start_timestamp, end_timestamp)
    logger.info(f"Fin du processus d'insertion : {end_timestamp} avec une durée de {traitement_duration[0]}h:{traitement_duration[1]}m:{traitement_duration[2]}s")



query_entity = read_sql_file_without_var(config.get('sql_path.sql_mapping_entity'))
full_url = f"{config.get('sforce_access.url_base')}?q={query_entity}"

# Headers pour l'authentification
headers = {
    "Authorization": f"Bearer {get_access_token(config)}",
    "Content-Tyentity_name11": "application/json"
}


# Effectuer la requête GET
response = requests.get(full_url, headers=headers)


data = response.json()