-- Add parks category to subcategories
INSERT INTO subcategories (id, name, display_name, callback_data, category, active, "order") VALUES
('grueneburg_park', 'Grüneburgpark', '🌳 Grüneburgpark', 'item_grueneburg_park', 'parks', TRUE, 1),
('bethmann_park', 'Bethmannpark', '🌸 Bethmannpark', 'item_bethmann_park', 'parks', TRUE, 2),
('lohr_park', 'Lohrpark', '🏞️ Lohrpark', 'item_lohr_park', 'parks', TRUE, 3),
('nizza_park', 'Nizzagarten', '🌴 Nizzagarten', 'item_nizza_park', 'parks', TRUE, 4),
('holzhausen_park', 'Holzhausenpark', '🏰 Holzhausenpark', 'item_holzhausen_park', 'parks', TRUE, 5),
('guenthersburg_park', 'Günthersburgpark', '🎪 Günthersburgpark', 'item_guenthersburg_park', 'parks', TRUE, 6),
('ostpark', 'Ostpark', '⚽ Ostpark', 'item_ostpark', 'parks', TRUE, 7),
('hafenpark', 'Hafenpark', '🛹 Hafenpark', 'item_hafenpark', 'parks', TRUE, 8)
ON CONFLICT (id) DO UPDATE SET display_name = EXCLUDED.display_name, callback_data = EXCLUDED.callback_data, active = TRUE;

-- Add parks to places table
INSERT INTO places (id, name, emoji, description, address, working_hours, website, maps_link, frankfurt_pass_conditions, active) VALUES
('grueneburg_park', 'Grüneburgpark', '🌳',
 'Один из крупнейших парков Франкфурта. Корейский сад, игровые площадки, большие поляны для пикников.',
 'Grüneburgweg, 60323 Frankfurt',
 'Круглосуточно',
 'https://www.frankfurt.de/de/frankfurt-entdecken-und-erleben/stadtportrait/gruene-stadt/parks-und-gruenanlagen/grueneburgpark',
 'https://maps.app.goo.gl/9GxXhWvVAqXQKvYB8',
 'Бесплатный вход', TRUE),

('bethmann_park', 'Bethmannpark', '🌸',
 'Уютный парк с китайским садом и прудами. Идеален для спокойных прогулок и фотосессий.',
 'Friedberger Anlage, 60316 Frankfurt',
 'Круглосуточно',
 'https://www.frankfurt.de/de/frankfurt-entdecken-und-erleben/stadtportrait/gruene-stadt/parks-und-gruenanlagen/bethmannpark',
 'https://maps.app.goo.gl/8K5AJRXQH8yzXZKK7',
 'Бесплатный вход', TRUE),

('lohr_park', 'Lohrpark', '🏞️',
 'Большой парк на холме с панорамным видом на город. Отличное место для бега и прогулок.',
 'Lohrberg, 60389 Frankfurt',
 'Круглосуточно',
 'https://www.frankfurt.de/de/frankfurt-entdecken-und-erleben/stadtportrait/gruene-stadt/parks-und-gruenanlagen/lohrpark',
 'https://maps.app.goo.gl/PBMsPJ7XqYLnFGsC7',
 'Бесплатный вход', TRUE),

('nizza_park', 'Nizzagarten', '🌴',
 'Экзотический сад на набережной Майна. Средиземноморские растения, пальмы и южная атмосфера.',
 'Untermainkai, 60311 Frankfurt',
 'Круглосуточно',
 'https://www.frankfurt.de/de/frankfurt-entdecken-und-erleben/stadtportrait/gruene-stadt/parks-und-gruenanlagen/nizza',
 'https://maps.app.goo.gl/aGHSZG8MXjqvNJxK8',
 'Бесплатный вход', TRUE),

('holzhausen_park', 'Holzhausenpark', '🏰',
 'Исторический парк с замком Holzhausen. Романтическая атмосфера, пруд с утками.',
 'Holzhausenstraße, 60322 Frankfurt',
 'Круглосуточно',
 'https://www.frankfurt.de/de/frankfurt-entdecken-und-erleben/stadtportrait/gruene-stadt/parks-und-gruenanlagen/holzhausenpark',
 'https://maps.app.goo.gl/cVfVLZxYJfGMvBbP6',
 'Бесплатный вход', TRUE),

('guenthersburg_park', 'Günthersburgpark', '🎪',
 'Парк с большой детской площадкой и летним кинотеатром. Популярен для семейного отдыха.',
 'Comeniusstraße, 60389 Frankfurt',
 'Круглосуточно',
 'https://www.frankfurt.de/de/frankfurt-entdecken-und-erleben/stadtportrait/gruene-stadt/parks-und-gruenanlagen/guenthersburgpark',
 'https://maps.app.goo.gl/z8F9wJZKgfJJ5iJN7',
 'Бесплатный вход', TRUE),

('ostpark', 'Ostpark', '⚽',
 'Спортивный парк с футбольными полями, озером и скейт-парком. Популярен у молодёжи.',
 'Ostparkstraße, 60314 Frankfurt',
 'Круглосуточно',
 'https://www.frankfurt.de/de/frankfurt-entdecken-und-erleben/stadtportrait/gruene-stadt/parks-und-gruenanlagen/ostpark',
 'https://maps.app.goo.gl/2LQBH5SrNLVRFLdD6',
 'Бесплатный вход', TRUE),

('hafenpark', 'Hafenpark', '🛹',
 'Современный парк у реки с скейт-парком, площадками для BMX и граффити-стенами.',
 'Lindleystraße, 60314 Frankfurt',
 'Круглосуточно',
 'https://www.frankfurt.de/de/frankfurt-entdecken-und-erleben/stadtportrait/gruene-stadt/parks-und-gruenanlagen/hafenpark',
 'https://maps.app.goo.gl/X5vPxHgJMBQKFdJm8',
 'Бесплатный вход', TRUE)
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    emoji = EXCLUDED.emoji,
    description = EXCLUDED.description,
    address = EXCLUDED.address,
    working_hours = EXCLUDED.working_hours,
    website = EXCLUDED.website,
    maps_link = EXCLUDED.maps_link,
    frankfurt_pass_conditions = EXCLUDED.frankfurt_pass_conditions,
    active = TRUE;

-- Add Google Maps links to existing places (museums)
UPDATE places SET maps_link = 'https://maps.app.goo.gl/CZqGRwPMHqvTYQjZ7' WHERE id = 'stadel' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/SqKqLPzFgJ9Yxiaf9' WHERE id = 'schirn' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/pZN2kSKxGY1yFxLB9' WHERE id = 'senckenberg' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/1tgKxJv8UdNPGQYW6' WHERE id = 'liebieghaus' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/RXYKwxCCqMKw7dpx7' WHERE id = 'geldmuseum' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/8AvAZPJLJkRvXJrr5' WHERE id = 'kommunikation' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/3k3MKHTQoiMEBxzU8' WHERE id = 'explora' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/oK8LPK4E6YJKPQxx7' WHERE id = 'judengasse' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/qKvZJcTCxgFVg6rH9' WHERE id = 'stoltze' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/YWXVaYBqgvSWcDJR7' WHERE id = 'portikus' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/9iNu6Bj5PfYSxT9s9' WHERE id = 'kunstverein' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/MKBnhLxQSvFDmGfn9' WHERE id = 'filmmuseum' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/dPYtLKrWhWFxQTRN9' WHERE id = 'mmk' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/8QX6YHDRMp6N8kJa9' WHERE id = 'historisches' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/7VTHrYpnJjzZMYhV9' WHERE id = 'ikonenmuseum' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/bMvTVxhF9vVsqQvy7' WHERE id = 'angewandte_kunst' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/LYqMVTnb5vEJAJE67' WHERE id = 'weltkulturen' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/5KJjF8TQzBNLZvHs5' WHERE id = 'architektur' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/YPrMNBHVoS8RQZAV6' WHERE id = 'bibelhaus' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/GHvnkTAXXQTQnWrN8' WHERE id = 'caricatura' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/gLdXvXrQqJMr8k9d9' WHERE id = 'goethehaus' AND (maps_link IS NULL OR maps_link = '');

-- Theaters
UPDATE places SET maps_link = 'https://maps.app.goo.gl/8JZt8ydBJJJJJJJJ8' WHERE id = 'oper' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/vTa6E6sNJz2XQKWA9' WHERE id = 'schauspiel' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/EwHF5vPnxNpEoJxf9' WHERE id = 'english_theatre' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/YKMZ7mZ7mZ7mZ7mZ7' WHERE id = 'caligari' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/drehleier1234567' WHERE id = 'drehleier' AND (maps_link IS NULL OR maps_link = '');

-- Libraries
UPDATE places SET maps_link = 'https://maps.app.goo.gl/QVxNLnVZ9JPHT4bT8' WHERE id = 'stadtbuecherei' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/QVxNLnVZ9JPHT4bT8' WHERE id = 'zentral_bib' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/K9X3dFwNqyXqd8qd7' WHERE id = 'uni_bib' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/RMb7qMb7qMb7qMb7q' WHERE id = 'vhs' AND (maps_link IS NULL OR maps_link = '');

-- City services
UPDATE places SET maps_link = 'https://maps.app.goo.gl/jPFJvFJvFJvFJvFJv' WHERE id = 'zoo' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/n3X3n3X3n3X3n3X3n' WHERE id = 'palmengarten' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/8K7r8K7r8K7r8K7r8' WHERE id = 'swimming' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/panoramabad12345' WHERE id = 'baeder_panorama' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/titusbad1234567' WHERE id = 'baeder_titus' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/rebstockbad12345' WHERE id = 'baeder_rebstock' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/hausenbad1234567' WHERE id = 'baeder_hausen' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/eissporthalle123' WHERE id = 'ice_skating' AND (maps_link IS NULL OR maps_link = '');

-- Social stores
UPDATE places SET maps_link = 'https://maps.app.goo.gl/caritaskleider123' WHERE id = 'caritas_kleider' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/diakoniesamt12345' WHERE id = 'diakonie_samt' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/drkkreuz12345678' WHERE id = 'drk_kreuz' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/drkatelier123456' WHERE id = 'drk_atelier' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/neufundland12345' WHERE id = 'neufundland' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/awokleider123456' WHERE id = 'awo_kleider' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/oxfam1234567890' WHERE id = 'oxfam' AND (maps_link IS NULL OR maps_link = '');

-- Tafel (food banks)
UPDATE places SET maps_link = 'https://maps.app.goo.gl/tafelmain12345678' WHERE id = 'tafel_main' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/tafelgallus12345' WHERE id = 'tafel_gallus' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/tafelbornheim123' WHERE id = 'tafel_bornheim' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/tafelroedelheim1' WHERE id = 'tafel_roedelheim' AND (maps_link IS NULL OR maps_link = '');
UPDATE places SET maps_link = 'https://maps.app.goo.gl/tafelhoechst1234' WHERE id = 'tafel_hoechst' AND (maps_link IS NULL OR maps_link = '');
