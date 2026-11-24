import pandas as pd
import requests
import io

def get_scryfall_data():

    #Get bulk data object from scryfall
    headers = {
        'Accept': 'application/json',
        'User-Agent': 'MtG Stats ETL Project'
    }
    url = "https://api.scryfall.com/bulk-data/oracle-cards"
    try:
        response = requests.get(url, headers = headers)
    except:
        raise Exception(f'The scryfall request went wrong')

    #Get bulk oracle cards file from scryfall
    bulk_info = response.json()
    bulk_download_uri = bulk_info.get("jsonl_download_uri")
    try:
        response = requests.get(bulk_download_uri, stream = True)
    except:
        raise Exception(f'The scryfall request went wrong')

    #Parse jsonl file into pandas dataframe    
    scryfall_cards = pd.read_json(io.BytesIO(response.content), lines = True, compression = 'gzip')

    #Trim to all cards legal in standard
    legality_frame = pd.json_normalize(scryfall_cards['legalities'])
    standard_cards = scryfall_cards[legality_frame['standard'] == 'legal']

    #Add price columns to each row
    price_frame = pd.json_normalize(standard_cards['prices'])
    standard_cards = pd.merge(standard_cards, price_frame, left_index = True, right_index = True)
    standard_cards['usd'] = pd.to_numeric(standard_cards['usd'], errors = 'coerce')

    #Trim to fields needed for analytics
    standard_cards = standard_cards[['name', 'released_at', 'layout', 'image_uris', 'mana_cost', 'cmc', 'type_line', 'oracle_text', 'power', 'toughness', 'colors', 'keywords', 'set', 'set_name', 'artist', 'card_faces', 'usd']]
   
    #Split names into front face/back face or spell name/adventure, etc.
    standard_cards['main_name'] = standard_cards['name'].str.split('//').str[0]
    standard_cards['alt_name'] = standard_cards['name'].str.split('//').str[1]

    #Set index to combined name and rename usd to price
    standard_cards = standard_cards.set_index('name').sort_values(by='name').rename(columns = {'usd': 'price'})
    return standard_cards