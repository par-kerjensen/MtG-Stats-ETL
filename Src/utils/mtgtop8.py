import pandas as pd
import requests
import hashlib
from bs4 import BeautifulSoup
from datetime import datetime


def scrape_mtgtop8_data(url_fragment):
    page_count = find_page_count(url_fragment)
    decks = []
    for i in range(1, page_count + 1):
        print("fetching events on page " + str(i))
        event_links = get_events(url_fragment + str(i))
        for event in event_links:
            print("fetching decklist links from event")
            decklist_links = get_decklist_links("https://www.mtgtop8.com/" + event)
            for deck in decklist_links:
                print("fetching decks from decklist link")
                decklist = get_decklist_from_link("https://mtgtop8.com/event" + deck)
                if decklist is not None:
                    decks.append(decklist)
    
    df = pd.DataFrame(decks)
    df['deck'] = df.apply(create_natural_key, axis = 1)
    df = df.drop_duplicates(subset = ['deck'])
    return df

def find_page_count(url_fragment):
    largest_page = 1
    while True:
        try:
            response = requests.get(url_fragment + str(largest_page))
            response.raise_for_status()
        except:
            raise Exception(f'There was an error in finding the page count')
        soup = BeautifulSoup(response.text, "html.parser")

        #Finds the button right before the 'next' button and records its number
        high_page = soup.find('div', string = "Next").previous
        if high_page == largest_page:
            break
        else:
            largest_page = high_page
    return int(largest_page)

def get_events(url):
    try:
        response = requests.get(url)
        response.raise_for_status()
    except:
        raise Exception(f'There was an error in getting the event links')
    soup = BeautifulSoup(response.text, "html.parser")

    links = [a.get('href') for a in soup.table.find_all('table')[1].find_all('a', href = True, class_ = None)]
    return(links)


def get_decklist_links(url):
    try:
        response = requests.get(url)
        response.raise_for_status()
    except:
        raise Exception(f'There was an error in getting the decklist links')
    soup = BeautifulSoup(response.text, "html.parser")
    
    links = soup.body.find('div', attrs={"style" : "width:25%;"}).find_all('a', href = True, class_ = None)
    links = links[::2]
    del links[0]
    links = [a.get('href') for a in links]
    return links

def get_decklist_from_link(url):
    try:
        response = requests.get(url)
        response.raise_for_status()
    except:
        print("decklist couldn't be found, most likely a network issue.")
        return None
    soup = BeautifulSoup(response.text, "html.parser")

    title = soup.body.find('a', class_ = 'player_big').parent.text.split()
    deck_name = " ".join(title[1:-2])
    if '-' in deck_name:
        deck_name = deck_name.split('-')[0].strip()
        print('Stripping hypen!')

    event_name = soup.body.find('div', class_ = "event_title").text

    date = soup.body.find('div', attrs = {'style': 'margin-bottom:5px;'}).text.split(' - ')[1]
    date = datetime.strptime(date, '%d/%m/%y')

    player_name = soup.body.find('a', class_ = 'player_big').text

    #Decklist stored as dictionary of card : count
    maindeck_list = [i.text for i in soup.find_all('div', attrs = {'style': 'margin:3px;flex:1;'})[0].find_all('div', class_ = "deck_line hover_tr")] + [i.text for i in soup.find_all('div', attrs = {'style': 'margin:3px;flex:1;'})[1].find_all('div', class_ = "deck_line hover_tr")]
    maindeck_list = [i.split(" ", 1)[::-1] for i in maindeck_list]

    #Removing excess whitespace, fixing name scheme of 'room' subtype cards, which aren't represented properly on mtgtop8
    for entry in maindeck_list:
        entry[0] = entry[0].strip()
        if "/" in entry[0]:
            tmp_list = entry[0].split(" / ")
            entry[0] = tmp_list[0] + ' // ' + tmp_list[1]

    #Sideboard stored as dictionary of card : count
    sideboard_list = [i.text for i in soup.find_all('div', attrs = {'style': 'margin:3px;flex:1;'})[2].find_all('div', class_ = "deck_line hover_tr")]
    sideboard_list = [i.split(" ", 1)[::-1] for i in sideboard_list]

    #Removing excess whitespace, fixing name scheme of 'room' subtype cards, which aren't represented properly on mtgtop8
    for entry in sideboard_list:
        entry[0] = entry[0].strip()
        if "/" in entry[0]:
            tmp_list = entry[0].split(" / ")
            entry[0] = tmp_list[0] + ' // ' + tmp_list[1]

    deck = {"archetype" : deck_name, "event" : event_name, "date" : date, "player": player_name, "url": url, "main_deck": maindeck_list, "sideboard": sideboard_list}
    return deck

def create_natural_key(row):
    str = f'{row['archetype']}|{row['url']}|{row['date']}|{row['player']}'
    hash = hashlib.sha256(str.encode('utf-8')).hexdigest()[:16]
    return hash