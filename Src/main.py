from database import start_database
from extract_transform import extract_data
from load import load_data
import pandas as pd


#TODO Transform tables and data into proper form to be loaded into PostGres database.
def main():

    start_database()
    print('Database online')

    scryfall_df, event_df = extract_data()
    print('Data extracted and transformed')

    load_data(scryfall_df, event_df)
    print('Data loaded and sent to Postgres')

if __name__ =="__main__":
    main()