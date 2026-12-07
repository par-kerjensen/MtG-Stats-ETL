SELECT cards.name, 
COUNT(DISTINCT decks.id) AS decks_playing,
ROUND(AVG(deck_cards.quantity), 2) AS avg_copies_per_deck
FROM "Deck_Cards_Fact" deck_cards
JOIN "Cards_Dim" cards on deck_cards.card = cards.id
JOIN "Decks_Dim" decks on deck_cards.deck = decks.id
WHERE deck_cards.zone = 'main deck'
AND cards.front_type_line NOT LIKE '%Land%'
GROUP BY cards.name
ORDER BY decks_playing DESC
limit 20