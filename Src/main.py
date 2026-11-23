import utils.mtgtop8
import utils.scryfall
import utils.transform

import pandas as pd

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine

def main():
    #retrieve environment variables
    load_dotenv('.env')
    user = os.getenv('POSTGRES_USER')
    password = os.getenv('POSTGRES_PASSWORD')
    host = os.getenv('POSTGRES_HOST')
    port = os.getenv('POSTGRES_PORT')
    db_name = os.getenv('DATABASE_NAME')

    db_url = f"postgresql://{user}:{password}@{host}:{port}/{db_name}"
    engine = create_engine(db_url)

    scryfall_df, event_df = extract()

    #scryfall_df.to_sql(name = 'oracle_cards', con = engine, if_exists)
    #enriched_cards = transform(test_df)
    #load()


#TODO change structure to allow for format versatility, eventually expand to modern
def extract():
    #Get list of all standard cards with appropriate data
    scryfall_data = utils.scryfall.get_scryfall_data()

    #Given URL is for large standard events of the last 2 months, easily exchanged with data for Modern
    #Maybe in the future
    event_data = utils.mtgtop8.scrape_mtgtop8_data("https://www.mtgtop8.com/format?f=ST&meta=46&cp=")
    print(event_data.info())
    print(event_data.head())
    return scryfall_data, event_data


def transform(card_df):
    enriched_cards = utils.transform.enrich_data(card_df)

#do transformations here, potentially with more data sources (though I'm not sure what would be best, this seems pretty comprehensive)

#def load():
#Not sure about how to implement this part yet, but for proper analysis I want to split these tables
#into 'blocks' where the metagame between each set is represented so I can compare them against each other later
#This also helps to reduce query times and confusion
#Do this by deploying every 2 months and adding entries to their appropriate tables based on event dates
#Can fetch these dates programmatically with scryfall

#At the endpoint of this, post warehouse creation, i want to use BI tools to represent these metagame changes

#This is gonna be cool as hell!  can't wait to get this working and show Tristan and Dal.

if __name__ =="__main__":
    main()