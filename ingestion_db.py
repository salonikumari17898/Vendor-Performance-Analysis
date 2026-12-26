
import pandas as pd
import os
from sqlalchemy import create_engine
import logging
import time

os.makedirs("logs",exist_ok=True)
logging.basicConfig(
    filename="logs/ingestion_db.log",
    level=logging.DEBUG,
    format="%(asctime)s - %(levelname)s - %(message)s",
    filemode="a",
    force = True
)

engine = create_engine('sqlite:///inventory.db')


def ingest_db(df, table_name, engine):
    '''Load DataFrame into database'''
    df.to_sql(
        table_name,
        con=engine,
        if_exists='replace',
        index=False,
        chunksize =10000
    )


def load_raw_data():
    '''Load CSV files and ingest them into database'''

    start = time.time()

    for file in os.listdir('data'):
        if file.endswith('.csv'):

            df = pd.read_csv('data/' + file)

            logging.info(f'Ingesting {file} in db')

            ingest_db(df, file[:-4], engine)

    end = time.time()

    total_time = (end - start) / 60

    logging.info('----------Ingestion Complete---------')
    logging.info(f'Total Time Taken: {total_time} minutes')


if __name__ == '__main__':
    load_raw_data()
