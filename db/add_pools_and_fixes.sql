-- Add photo_url column to places table if not exists
ALTER TABLE places ADD COLUMN IF NOT EXISTS photo_url TEXT;

-- Add pools category to subcategories
INSERT INTO subcategories (id, name, display_name, callback_data, category, active, "order") VALUES
('titus_thermen', 'Titus Thermen', '🏊 Titus Thermen', 'item_titus_thermen', 'pools', TRUE, 1),
('panoramabad', 'Panoramabad Bornheim', '🌊 Panoramabad', 'item_panoramabad', 'pools', TRUE, 2),
('rebstockbad', 'Rebstockbad', '🎢 Rebstockbad', 'item_rebstockbad', 'pools', TRUE, 3),
('brentanobad', 'Brentanobad', '☀️ Brentanobad', 'item_brentanobad', 'pools', TRUE, 4),
('stadionbad', 'Stadionbad', '🏟️ Stadionbad', 'item_stadionbad', 'pools', TRUE, 5),
('hallenbad_hoechst', 'Hallenbad Hoechst', '🏊 Hallenbad Hoechst', 'item_hallenbad_hoechst', 'pools', TRUE, 6),
('freibad_hausen', 'Freibad Hausen', '🌤️ Freibad Hausen', 'item_freibad_hausen', 'pools', TRUE, 7),
('textorbad', 'Textorbad', '🏊 Textorbad', 'item_textorbad', 'pools', TRUE, 8)
ON CONFLICT (id) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    callback_data = EXCLUDED.callback_data,
    category = EXCLUDED.category,
    active = TRUE;

-- Add pools to places table with real data and Google Maps links
INSERT INTO places (id, name, emoji, description, address, working_hours, website, maps_link, frankfurt_pass_conditions, active) VALUES
('titus_thermen', 'Titus Thermen', '🏊',
 'Большой аквапарк с бассейнами, водопадами, горками 50м, детской зоной, сауной и фитнесом. Находится в ТЦ NordWestZentrum.',
 'Walter-Moeller-Platz 2, 60439 Frankfurt',
 'Пн-Сб 9:00-22:00, Вс 9:00-20:00',
 'https://frankfurter-baeder.de/baeder/titus-thermen/',
 'https://www.google.com/maps/place/Titus+Thermen/@50.1584555,8.6315676,17z',
 'Взрослые: 2 EUR, Молодёжь 15-17: 1 EUR (базовое время без сауны)', TRUE),

('panoramabad', 'Panoramabad Bornheim', '🌊',
 'Современный комплекс на холме Борнхайм. 25м бассейн, открытый бассейн, гигантская горка, вышка 3м, джакузи.',
 'Inheidener Str. 60, 60385 Frankfurt',
 'Пн-Пт 6:30-22:00, Сб-Вс 8:00-20:00',
 'https://frankfurter-baeder.de/baeder/panoramabad-bornheim/',
 'https://www.google.com/maps/place/Panoramabad+Bornheim/@50.1289,8.7195,17z',
 'Взрослые: 2 EUR, Молодёжь 15-17: 1 EUR', TRUE),

('rebstockbad', 'Rebstockbad', '🎢',
 'Крупнейший аквапарк города! Волновой бассейн, пляж, пальмы, горки 120м и 125м, прыжки до 5м, детская зона, сауна.',
 'Zum Rebstockbad 7, 60486 Frankfurt',
 'Пн 14:00-22:00, Вт-Сб 9:00-22:00, Вс 9:00-20:00',
 'https://frankfurter-baeder.de/baeder/rebstockbad/',
 'https://www.google.com/maps/place/Rebstockbad/@50.1127,8.6287,17z',
 'Взрослые: 2 EUR, Молодёжь 15-17: 1 EUR (базовое время)', TRUE),

('brentanobad', 'Brentanobad', '☀️',
 'Крупнейший открытый бассейн Германии! 50м олимпийский бассейн, зона для прыжков, огромные лужайки для загара.',
 'Rodelbergweg 2, 60489 Frankfurt',
 'Май-Сентябрь: ежедневно 7:00-20:00',
 'https://frankfurter-baeder.de/baeder/freibad-brentanobad/',
 'https://www.google.com/maps/place/Brentanobad/@50.1262,8.6159,17z',
 'Взрослые: 1 EUR, Молодёжь 15-17: 0,50 EUR', TRUE),

('stadionbad', 'Stadionbad', '🏟️',
 'Открытый бассейн рядом со стадионом. Отлично для спортивного плавания и семейного отдыха.',
 'Mörfelder Landstr. 362, 60528 Frankfurt',
 'Май-Сентябрь: ежедневно 7:00-20:00',
 'https://frankfurter-baeder.de/baeder/freibad-stadionbad/',
 'https://www.google.com/maps/place/Stadionbad/@50.0693,8.6571,17z',
 'Взрослые: 1 EUR, Молодёжь 15-17: 0,50 EUR', TRUE),

('hallenbad_hoechst', 'Hallenbad Hoechst', '🏊',
 'Классический крытый бассейн в районе Хёхст. Бассейн 25м, детская зона, сауна.',
 'Gebeschusstraße 10, 65929 Frankfurt',
 'Пн-Пт 6:30-21:00, Сб-Вс 8:00-18:00',
 'https://frankfurter-baeder.de/baeder/hallenbad-hoechst/',
 'https://www.google.com/maps/place/Hallenbad+H%C3%B6chst/@50.0984,8.5385,17z',
 'Взрослые: 1 EUR, Молодёжь 15-17: 0,50 EUR', TRUE),

('freibad_hausen', 'Freibad Hausen', '🌤️',
 'Открытый бассейн в районе Хаузен. Отличное место для летнего отдыха.',
 'Ludwig-Landmann-Str. 346, 60487 Frankfurt',
 'Май-Сентябрь: ежедневно 7:00-20:00',
 'https://frankfurter-baeder.de/baeder/freibad-hausen/',
 'https://www.google.com/maps/place/Freibad+Hausen/@50.1298,8.6028,17z',
 'Взрослые: 1 EUR, Молодёжь 15-17: 0,50 EUR', TRUE),

('textorbad', 'Textorbad', '🏊',
 'Крытый бассейн в Заксенхаузене. Бассейн для плавания, детская зона, удобное расположение.',
 'Textorstraße 23, 60594 Frankfurt',
 'Пн-Пт 6:30-22:00, Сб-Вс 8:00-18:00',
 'https://frankfurter-baeder.de/baeder/hallenbad-textorbad/',
 'https://www.google.com/maps/place/Textorbad/@50.1025,8.6834,17z',
 'Взрослые: 1 EUR, Молодёжь 15-17: 0,50 EUR', TRUE)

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

-- Move filmmuseum from theaters to museums (50percent category)
UPDATE subcategories SET category = '50percent' WHERE id = 'filmmuseum';

-- Update Google Maps links with REAL working links (not short goo.gl links that expired)
-- Museums
UPDATE places SET maps_link = 'https://www.google.com/maps/place/St%C3%A4del+Museum/@50.1053,8.6713,17z' WHERE id = 'stadel';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Schirn+Kunsthalle+Frankfurt/@50.1104,8.6851,17z' WHERE id = 'schirn';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Senckenberg+Naturmuseum/@50.1176,8.6518,17z' WHERE id = 'senckenberg';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Liebieghaus+Skulpturensammlung/@50.1028,8.6689,17z' WHERE id = 'liebieghaus';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Geldmuseum/@50.1396,8.6627,17z' WHERE id = 'geldmuseum';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Museum+f%C3%BCr+Kommunikation+Frankfurt/@50.1065,8.6726,17z' WHERE id = 'kommunikation';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/ExploraMuseum/@50.1198,8.6527,17z' WHERE id = 'explora';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Museum+Judengasse/@50.1126,8.6919,17z' WHERE id = 'judengasse';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Frankfurter+Kunstverein/@50.1110,8.6789,17z' WHERE id = 'kunstverein';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Deutsches+Filmmuseum/@50.1063,8.6835,17z' WHERE id = 'filmmuseum';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/MMK+Museum+f%C3%BCr+Moderne+Kunst/@50.1115,8.6897,17z' WHERE id = 'mmk';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Historisches+Museum+Frankfurt/@50.1087,8.6822,17z' WHERE id = 'historisches';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Ikonenmuseum+Frankfurt/@50.1096,8.6766,17z' WHERE id = 'ikonenmuseum';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Museum+Angewandte+Kunst/@50.1074,8.6865,17z' WHERE id = 'angewandte_kunst';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Weltkulturen+Museum/@50.1054,8.6725,17z' WHERE id = 'weltkulturen';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Deutsches+Architekturmuseum/@50.1059,8.6841,17z' WHERE id = 'architektur';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Bibelhaus+Erlebnis+Museum/@50.1072,8.6779,17z' WHERE id = 'bibelhaus';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Caricatura+Museum+Frankfurt/@50.1108,8.6888,17z' WHERE id = 'caricatura';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Goethe-Haus/@50.1116,8.6778,17z' WHERE id = 'goethehaus';

-- Theaters
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Oper+Frankfurt/@50.1164,8.6717,17z' WHERE id = 'oper';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Schauspiel+Frankfurt/@50.1142,8.7007,17z' WHERE id = 'schauspiel';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/The+English+Theatre+Frankfurt/@50.1084,8.6841,17z' WHERE id = 'english_theatre';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Caligari+FilmBuehne/@50.0981,8.5401,17z' WHERE id = 'caligari';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Die+Drehleier/@50.1086,8.6945,17z' WHERE id = 'drehleier';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Mousonturm/@50.1197,8.7027,17z' WHERE id = 'mousonturm';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Alte+Oper+Frankfurt/@50.1162,8.6725,17z' WHERE id = 'alte_oper';

-- Libraries
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Stadtb%C3%BCcherei+Frankfurt/@50.1124,8.6803,17z' WHERE id = 'stadtbuecherei';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Zentralbibliothek+Frankfurt/@50.1124,8.6803,17z' WHERE id = 'zentral_bib';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Universit%C3%A4tsbibliothek+Frankfurt/@50.1273,8.6674,17z' WHERE id = 'uni_bib';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Volkshochschule+Frankfurt/@50.1159,8.6867,17z' WHERE id = 'vhs';

-- Zoo and Palmengarten
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Zoo+Frankfurt/@50.1157,8.7009,17z' WHERE id = 'zoo';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Palmengarten/@50.1223,8.6587,17z' WHERE id = 'palmengarten';

-- Parks with real Google Maps links
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Gr%C3%BCneburgpark/@50.1297,8.6597,17z' WHERE id = 'grueneburg_park';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Bethmannpark/@50.1162,8.6981,17z' WHERE id = 'bethmann_park';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Lohrpark/@50.1487,8.7198,17z' WHERE id = 'lohr_park';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Nizza/@50.1062,8.6724,17z' WHERE id = 'nizza_park';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Holzhausenpark/@50.1237,8.6753,17z' WHERE id = 'holzhausen_park';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/G%C3%BCnthersburgpark/@50.1333,8.7081,17z' WHERE id = 'guenthersburg_park';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Ostpark/@50.1153,8.7212,17z' WHERE id = 'ostpark';
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Hafenpark/@50.1089,8.7127,17z' WHERE id = 'hafenpark';

-- Ice skating
UPDATE places SET maps_link = 'https://www.google.com/maps/place/Eissporthalle+Frankfurt/@50.1293,8.7084,17z' WHERE id = 'ice_skating';

-- Remove invalid/placeholder maps links
UPDATE places SET maps_link = NULL WHERE maps_link LIKE '%NaN%' OR maps_link LIKE '%null%' OR maps_link LIKE '%undefined%';
UPDATE places SET maps_link = NULL WHERE maps_link LIKE '%1234%' OR maps_link LIKE '%JJJJ%' OR maps_link LIKE '%mZ7mZ7%';

-- Add Deutschland Ticket info as a special place
INSERT INTO places (id, name, emoji, description, address, working_hours, website, maps_link, frankfurt_pass_conditions, active, full_text) VALUES
('deutschland_ticket_info', 'Deutschland Ticket Info', '🎫',
 'Информация о льготном Deutschland Ticket для владельцев Frankfurt Pass.',
 'VGF Kundenzentrum, Hauptwache, Frankfurt',
 'Пн-Пт 8:00-20:00',
 'https://meine.vgf-ffm.de',
 'https://www.google.com/maps/place/VGF+Kundenzentrum/@50.1138,8.6782,17z',
 'Deutschland Ticket Abo: 31,50 EUR/месяц вместо 63 EUR',
 TRUE,
 '<b>Deutschland Ticket с Frankfurt-Pass mobil</b>

<b>Цены с 01.01.2026:</b>
- Deutschland Ticket (Abo): 31,50 EUR/месяц
- Seniorenticket Hessen (Abo): 13,50 EUR/месяц
- Schülerticket Hessen (Abo): 13,50 EUR/месяц

<b>Обычная цена:</b> 63 EUR/месяц

<b>Как получить скидку:</b>
1. Получите Frankfurt-Pass в Sozialrathaus
2. Запросите Frankfurt-Pass mobil (отдельный документ!)
3. Оформите билет онлайн: meine.vgf-ffm.de

<b>Важно:</b>
Frankfurt-Pass mobil - это дополнительный документ к обычному Frankfurt-Pass. Его нужно запросить отдельно!

<b>Где подать заявку:</b>
- Онлайн: frankfurtpass.de
- В Sozialrathaus по месту жительства')
ON CONFLICT (id) DO UPDATE SET
    description = EXCLUDED.description,
    frankfurt_pass_conditions = EXCLUDED.frankfurt_pass_conditions,
    full_text = EXCLUDED.full_text,
    active = TRUE;
