import pandas as pd
from sqlalchemy.dialects.postgresql import insert
from database import local_session, engine
from schemas import Base, Decks, Cards, DeckCards

def load_data(scryfall_df, events_df):
    load_cards_dim(scryfall_df)
    print('Cards_dim loaded')

    load_decks_dim(events_df)
    print('Decks_dim loaded')
    print('All dimension tables loaded')

def load_cards_dim(scryfall_df):
    batch_size = 1000
    scryfall_df = scryfall_df.astype(object).where(pd.notnull(scryfall_df), None)
    simple_scryfall = scryfall_df.to_dict(orient = 'records')
    with local_session() as session:
        for i in range(0, len(simple_scryfall), batch_size):
            batch = simple_scryfall[i : i + batch_size]
            stmt = insert(Cards).values(batch)
            stmt = stmt.on_conflict_do_update(
                index_elements = ['id'],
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
    events_df = events_df[['Name', 'Player', 'Event', 'Date']]
    events_df = events_df.rename(columns = {'Name': 'archetype', 'Player': 'player', 'Event': 'event', 'Date': 'date'})
    batch_size = 1000
    events_df = events_df.astype(object).where(pd.notnull(events_df), None)
    simple_decks = events_df.to_dict(orient = 'records')
    with local_session() as session:
        for i in range(0, len(simple_decks), batch_size):
            batch = simple_decks[i : i + batch_size]
            stmt = insert(Decks).values(batch)
            stmt = stmt.on_conflict_do_update(
                index_elements = {'id'},
                set_ = {
                    'archetype': stmt.excluded.archetype,
                    'player': stmt.excluded.player,
                    'event': stmt.excluded.event,
                    'date': stmt.excluded.date
                }
            )
            session.execute(stmt)
        session.commit()