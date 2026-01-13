from datetime import datetime
import logging as logger
from src.utils import *
from src.setup import *
from src.main_function_delete import BulkDeleteProcess
from src.main_function_insert import BulkInsertProcess
from src.main_function_insert_budget import BulkInsertBudgetProcess

def main():
    start_timestamp = datetime.now()
    logger.info(f'Start timestamp: {datetime.now()}')

    # # Suppression par bulkDelete
    process = BulkDeleteProcess(config_file)
    process.run()
    
    # # Insertion par BulkInsert
    process_insert = BulkInsertProcess(config_file)
    process_insert.run()
    
    # Insertion par BulkInsertBudget
    # process_insert_budget = BulkInsertBudgetProcess(config_file)
    # process_insert_budget.run()
    



    # Time duration
    end_timestamp = datetime.now()
    logger.info(f'Traitement finished timestamp: {end_timestamp}')
    traitement_duration = diff_time(start_timestamp , end_timestamp)
    logger.info(f'Duration job: {traitement_duration[0]}h:{traitement_duration[1]}m:{traitement_duration[2]}s ')

if __name__ == "__main__":
    
    try:   
        ## add function to push log into table sql
        project_name = Path.cwd().name
        conf = ConfigFactory.parse_file(config_file) 
        start_time = log_execution(conf.get('db_dwh.password') , project_name, status="Running" )
        main()
        log_execution(conf.get('db_dwh.password') , project_name, status="Success", start_time=start_time)
    except Exception as e:
        log_execution(conf.get('db_dwh.password') ,project_name, status="Error", message=str(e), start_time=start_time) 

    
    
    
