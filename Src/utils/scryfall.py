import pandas as pd
import requests
from datetime import datetime
import io

def get_scryfall_data():

    headers = {
        'Accept': 'application/json',
        'User-Agent': 'MtG Stats ETL Project'
    }
    cards_url = "https://api.scryfall.com/bulk-data/default-cards"
    try:
        response = requests.get(cards_url, headers = headers)
        response.raise_for_status()
    except:
        raise Exception(f'Something went wrong while grabbing the Bulk Data URI')

    bulk_info = response.json()
    bulk_download_uri = bulk_info.get("jsonl_download_uri")
    try:
        response = requests.get(bulk_download_uri, stream = True)
    except:
        raise Exception(f'Something went wrong while grabbing the bulk card JSON')

    scryfall_cards = pd.read_json(io.BytesIO(response.content), lines = True, compression = 'gzip')

    sets_url = "https://api.scryfall.com/sets"
    try:
        response = requests.get(sets_url, headers = headers)
        response.raise_for_status()
    except:
        raise Exception(f'Something went wrong while grabbing the sets JSON')

    #Ran into an issue with the way scryfall handles bulk oracle cards
    #Their API stores each card's most recent printing, but many standard legal cards are reprinted into commander, muddying data
    #This led to things like the Star Trek commander set being one of the most popular sets in standard despite not technically being a standard set
    #Locking printings of cards to core/expansion sets and sorting by latest date instead gives us the most recent rotational/core set a card is printed in
    #Happy with this because now if something is reprinted it'll just come from that set
    start_time = datetime(2023, 1, 1, 0, 0, 0)
    set_info = response.json().get('data')
    sets = pd.DataFrame(set_info)
    sets['released_at'] = pd.to_datetime(sets['released_at'])
    sets = sets[(sets['set_type'].isin(['expansion', 'core']) & (sets['released_at'] >= start_time))]
    sets = sets['code'].to_list()

    #Trim to all cards legal in standard
    legality_frame = pd.json_normalize(scryfall_cards['legalities'])
    standard_cards = scryfall_cards[legality_frame['standard'] == 'legal']
    standard_cards = standard_cards[(standard_cards['lang'] == 'en') & (standard_cards['set'].isin(sets))]
    standard_cards = standard_cards.sort_values('released_at').drop_duplicates(subset = ['name'], keep = 'last')
    standard_cards = standard_cards[standard_cards['layout'] != 'reversible_card']

    price_frame = pd.json_normalize(standard_cards['prices'])
    standard_cards = pd.merge(standard_cards, price_frame, left_index = True, right_index = True)
    standard_cards['usd'] = pd.to_numeric(standard_cards['usd'], errors = 'coerce')

    #Split face level data into front and alt faces
    front_face = pd.json_normalize(standard_cards['card_faces'].str[0]).rename(columns = {'image_uris.display' : 'display'})
    front_face = front_face[['name', 'display', 'mana_cost', 'type_line', 'oracle_text', 'power', 'toughness', 'colors']]

    #Fill null front face fields from cards with single face
    image_frame = pd.json_normalize(standard_cards['image_uris'])['display']
    front_face['display'] = front_face['display'].fillna(image_frame)
    front_face[['name', 'mana_cost', 'type_line', 'oracle_text', 'power', 'toughness', 'colors']] = front_face[['name', 'mana_cost', 'type_line', 'oracle_text', 'power', 'toughness', 'colors']].fillna(standard_cards[['name', 'mana_cost', 'type_line', 'oracle_text', 'power', 'toughness', 'colors']])
    front_face = front_face.add_prefix('front_')

    alt_face = pd.json_normalize(standard_cards['card_faces'].str[1]).rename(columns = {'image_uris.display' : 'display'}).add_prefix('alt_')

    standard_cards = pd.merge(standard_cards, front_face, left_index = True, right_index = True)
    standard_cards = pd.merge(standard_cards, alt_face, left_index = True, right_index = True)

    #Fix prepare, adventure, transform, and mdfc name layout
    mask = standard_cards['layout'].isin(['prepare', 'adventure', 'transform', 'modal_dfc'])
    standard_cards.loc[mask, 'name'] = standard_cards.loc[mask, 'name'].str.split(' // ').str[0]

    #Trim to fields needed for analytics
    standard_cards = standard_cards[['name', 'released_at', 'layout', 'cmc', 'keywords', 'set', 'set_name', 'artist', 'usd', 'front_name', 'front_display', 'front_mana_cost', 'front_type_line', 'front_oracle_text', 'front_power', 'front_toughness', 'front_colors', 'alt_name', 'alt_display', 'alt_mana_cost', 'alt_type_line', 'alt_oracle_text', 'alt_power', 'alt_toughness', 'alt_colors']]

    standard_cards = standard_cards.sort_values(by='name').rename(columns = {'usd': 'price'})
    return standard_cards