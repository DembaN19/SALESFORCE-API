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

def get_salesforce_fields(config, headers):
    instance_url = config.get('sforce_access.instance_url')
    object_name = "Master_Commit__c"  # À modifier si besoin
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

# df transformation 
querydf = config.get('sql_path.sql_getDataBudget')
querydf = read_sql_file_without_var(querydf)
engineDWH = build_sql_sqlalchemy(
            config.get('db_dwh.server'),
            config.get('db_dwh.database'),
            config.get('db_dwh.username'),
            config.get('db_dwh.password')
        )
        
df = pd.read_sql(querydf, engineDWH)
df = df.replace({None: ''})

# Mapping pour l'entité Salesforce
entity_mapping = get_mapping(
    query_entity, url_base, access_token, 
    column_novus='Entity_Name__c', column_sf='Entity_Code_SF__c'
)
df['EntitySF'] = df['Entity'].apply(lambda x: entity_mapping.get(x, "À compléter"))

## Mapping matricule
# On remplace la valeur de la colonne par le mapping si aucune valeur n'est présente
matricule_mapping = get_mapping_df(query_matricule, url_base, access_token)
matricule_mapping_dict = {row['Entity__c']: row['Matricule_SF__c'] for _, row in matricule_mapping.iterrows()}


df['MatriculeSF'] = df['Entity'].apply(lambda x: matricule_mapping_dict.get(x, "À compléter"))

get_customer_id = get_CustomerID(url_customer_id, access_token) 
get_customer_id.to_csv('customer_id.csv', index=False, sep='|', encoding='utf-8')
### Mapping customerid 
customer_id_mapping = {
    (str(row['value']), row['Entity']): str(row['Id']) for _, row in get_customer_id.iterrows()
}
df['GroupingCodeBCSF'] = df.apply(
    lambda row: customer_id_mapping.get((row['GroupingCodeBC'], row['Entity']), "001Aa0000183fnqIAA"),
    axis=1
)

pricebook_id = get_pricebook_mapping(url_pricebook, access_token)
## Mapping avec pricebook id
if isinstance(pricebook_id, tuple):
    pricebook_id = pricebook_id[0]  # Extraction du DataFrame
else:
    pricebook_id = pricebook_id
service_offer_mapping = dict(zip(pricebook_id['Name'], pricebook_id['Id']))

query_ods = config.get('sql_path.sql_mapping_ods')
query_ods = read_sql_file_without_var(query_ods)
ods_mapping = get_mapping_df(query_ods, url_base, access_token)
ods_mapping_dict = {row['Entity__c']: row['ODS_IN_SF__c'] for _, row in ods_mapping.iterrows()}


df['ServiceOffer'] = df.apply(
lambda row: ods_mapping_dict.get(row['Entity'], "") if pd.isna(row['ServiceOffer']) or row['ServiceOffer'] in [None, "None", ""] else row['ServiceOffer'],
axis=1
)
df['ServiceOfferSF'] = df.apply(
lambda row: service_offer_mapping.get(row['ServiceOffer'], "À compléter"),  # Sinon, prend la valeur de `service_offer_mapping`
axis=1
)

# Si c'est A compléter, on prend la valeur de ods_mapping_dict pour la colonne ServiceOffer

df['ServiceOffer'] = df.apply(
    lambda row: ods_mapping_dict.get(row['Entity'], "À compléter") if row['ServiceOfferSF'] == "À compléter" else row['ServiceOffer'],
    axis=1
)
# Ensuite on reflag la colonne ServiceOfferSF

df['ServiceOfferSF'] = df.apply(
lambda row: service_offer_mapping.get(row['ServiceOffer'], "À compléter"),  # Sinon, prend la valeur de `service_offer_mapping`
axis=1
)
df['TupleSF'] = (
    df['GroupingCodeBCSF'].astyentity_name11(str).str.strip() +
    df['MatriculeSF'].astyentity_name11(str).str.strip() +
    df['ServiceOfferSF'].astyentity_name11(str).str.strip() +
    df['YearGL'].astyentity_name11(int).astyentity_name11(str)
)
df.to_csv('budget.csv', index=False, sep='|', encoding='utf-8')


 # Séparer les lignes complètes de celles contenant des erreurs
dfquerytopush = df[~df.apply(lambda row: row.astyentity_name11(str).str.contains("À compléter", na=False)).any(axis=1)]

# Séparer les lignes complètes de celles contenant des erreurs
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
    output_dir_ok = os.path.join(base_path, 'INSERT_FLOW', 'OK', year, month, day_str)
    os.makedirs(output_dir_ok, exist_ok=True)
    output_file_ok = os.path.join(output_dir_ok, f"dfquerytopush_{year}_{month}_{day_str}.csv")
    dfquerytopush.to_csv(output_file_ok, index=False, encoding='utf-8', sep=';')
    
    logger.info(f"DataFrame enregistré dans {output_file_ok}")

if len(df_with_incomplete) > 0:
    logger.info(f"Nomentity_name10e total de lignes erronées : {len(df_with_incomplete)}")  
    output_dir_error = os.path.join(base_path, 'INSERT_FLOW', 'ERROR', year, month, day_str)
    os.makedirs(output_dir_error, exist_ok=True)
    output_file_ko = os.path.join(output_dir_error, f"df_with_incomplete_{year}_{month}_{day_str}.csv")
    df_with_incomplete.to_csv(output_file_ko, index=False, encoding='utf-8', sep=';')
    logger.info(f"DataFrame enregistré dans {output_file_ko}")
    

records = []
for _, row in dfquerytopush.iterrows():
    record = {
        "Tuple__c": row["TupleSF"],
        "Compte__c": row["GroupingCodeBCSF"],
        "Commercial__c": row["MatriculeSF"],
        "Offre__c": row["ServiceOfferSF"],
        "Year__c": row["YearGL"],
        "MC_lock__c": False,
        "OwnerId": row["MatriculeSF"],
        "Budget_Janvier__c": row["Budget_Janvier__c"],
        "Budget_Fevrier__c": row["Budget_Fevrier__c"],
        "Budget_Mars__c": row["Budget_Mars__c"],
        "Budget_Avril__c": row["Budget_Avril__c"],
        "Budget_Mai__c": row["Budget_Mai__c"],
        "Budget_Juin__c": row["Budget_Juin__c"],
        "Budget_Juillet__c": row["Budget_Juillet__c"],
        "Budget_Aout__c": row["Budget_Aout__c"],
        "Budget_Septementity_name10e__c": row["Budget_Septementity_name10e__c"],
        "Budget_Octoentity_name10e__c": row["Budget_Octoentity_name10e__c"],
        "Budget_Novementity_name10e__c": row["Budget_Novementity_name10e__c"],
        "Budget_Decementity_name10e__c": row["Budget_Decementity_name10e__c"]
    }
    records.apentity_name11nd(record)

result = {
    "records_to_push_count": len(dfquerytopush),
    "records_with_incomplete_count": len(df_with_incomplete),
    "csv_ok": output_file_ok,
    "csv_error": output_file_ko,
    "records": records
}