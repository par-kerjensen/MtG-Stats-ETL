import pandas as pd
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy import select
from database import local_session, engine
from schemas import Base, Decks, Cards, DeckCards

def load_data(scryfall_df, events_df):
    load_cards_dim(scryfall_df)
    print('Cards_Dim loaded')

    load_decks_dim(events_df)
    print('Decks_Dim loaded')
    print('All dimension tables loaded')

    load_deck_cards_fact(events_df)
    print('Deck_Cards_Fact loaded')
    print('All tables loaded')

def load_cards_dim(scryfall_df):
    batch_size = 1000
    scryfall_df = scryfall_df.astype(object).where(pd.notnull(scryfall_df), None)
    simple_scryfall = scryfall_df.to_dict(orient = 'records')
    with local_session() as session:
        for i in range(0, len(simple_scryfall), batch_size):
            batch = simple_scryfall[i : i + batch_size]
            stmt = insert(Cards).values(batch)
            stmt = stmt.on_conflict_do_update(
                index_elements = ['name'],
                set_ = {
                    'released_at': stmt.excluded.released_at,
                    'layout': stmt.excluded.layout,
                    'cmc': stmt.excluded.cmc,
                    'set': stmt.excluded.set,
                    'set_name': stmt.excluded.set_name,
                    'artist': stmt.excluded.artist,
                    'price': stmt.excluded.price,
                    'front_name': stmt.excluded.front_name,
                    'front_display': stmt.excluded.front_display,
                    'front_mana_cost': stmt.excluded.front_mana_cost,
                    'front_type_line': stmt.excluded.front_type_line,
                    'front_oracle_text': stmt.excluded.front_oracle_text,
                    'front_power': stmt.excluded.front_power,
                    'front_colors': stmt.excluded.front_colors,
                    'alt_name': stmt.excluded.alt_name,
                    'alt_display': stmt.excluded.alt_display,
                    'alt_mana_cost': stmt.excluded.alt_mana_cost,
                    'alt_type_line': stmt.excluded.alt_type_line,
                    'alt_oracle_text': stmt.excluded.alt_oracle_text,
                    'alt_power': stmt.excluded.alt_power,
                    'alt_colors': stmt.excluded.alt_colors
                }
            )
            session.execute(stmt)
        session.commit()


def load_decks_dim(events_df):
    events_df = events_df[['archetype', 'event', 'date', 'player', 'deck']]
    batch_size = 1000
    events_df = events_df.astype(object).where(pd.notnull(events_df), None)
    simple_decks = events_df.to_dict(orient = 'records')
    with local_session() as session:
        for i in range(0, len(simple_decks), batch_size):
            batch = simple_decks[i : i + batch_size]
            stmt = insert(Decks).values(batch)
            stmt = stmt.on_conflict_do_update(
                index_elements = {'deck'},
                set_ = {
                    'archetype': stmt.excluded.archetype,
                    'player': stmt.excluded.player,
                    'event': stmt.excluded.event,
                    'date': stmt.excluded.date
                }
            )
            session.execute(stmt)
        session.commit()

def load_deck_cards_fact(events_df):
    main_deck = events_df.drop(columns = ['sideboard']).explode('main_deck')
    main_deck[['card', 'quantity']] = pd.DataFrame(main_deck['main_deck'].tolist(), index = main_deck.index)
    main_deck[['zone']] = 'main deck'
    main_deck = main_deck[['deck', 'card', 'quantity', 'zone']]

    sideboard = events_df.drop(columns = ['main_deck']).explode('sideboard')
    sideboard[['card', 'quantity']] = pd.DataFrame(sideboard['sideboard'].tolist(), index = sideboard.index)
    sideboard[['zone']] = 'sideboard'
    sideboard = sideboard[['deck', 'card', 'quantity', 'zone']]

    deck_cards = pd.concat([main_deck, sideboard], ignore_index = True)
    cards_map = {}
    decks_map = {}
    batch_size = 1000
    with local_session() as session:
        cards_map = dict(
            session.execute(select(Cards.name, Cards.id)).all()
        )
        decks_map = dict(
            session.execute(select(Decks.deck, Decks.id)).all()
        )
        deck_cards['card'] = deck_cards['card'].map(cards_map)
        deck_cards['deck'] = deck_cards['deck'].map(decks_map)
        deck_cards = deck_cards.astype(object).where(pd.notnull(deck_cards), None)

        #This is here only as a failsafe for if decks registered on mtgtop8 contain cards not legal in standard
        #Preserves the rest of the deck for analytics purposes
        deck_cards = deck_cards.dropna(subset = ['card'])

        simple_deck_cards = deck_cards.to_dict(orient = 'records')
        for i in range(0, len(deck_cards), batch_size):
            batch = simple_deck_cards[i: i + batch_size]
            stmt = insert(DeckCards).values(batch)
            stmt = stmt.on_conflict_do_update(
                index_elements = {'id'},
                set_ = {
                    'deck': stmt.excluded.deck,
                    'card': stmt.excluded.card,
                    'zone': stmt.excluded.zone,
                    'quantity': stmt.excluded.quantity
                }
            )
            session.execute(stmt)
        session.commit()