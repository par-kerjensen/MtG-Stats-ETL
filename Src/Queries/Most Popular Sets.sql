SELECT cards.set_name,
COUNT(cards.set_name) as count
FROM "Deck_Cards_Fact" deck_cards
JOIN "Cards_Dim" cards on deck_cards.card = cards.id
WHERE deck_cards.zone = 'main deck'
AND cards.front_type_line NOT LIKE '%Land%'
GROUP BY cards.set_name
ORDER BY count DESC
LIMIT 20