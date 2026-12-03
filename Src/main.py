from extract_transform import extract_data
#from transform import ()
import pandas as pd


#TODO Transform tables and data into proper form to be loaded into PostGres database.
def main():

    scryfall_df, event_df = extract_data()

    print('done!')
    #transform()

    #load()

if __name__ =="__main__":
    main()