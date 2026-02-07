-- Remove generic Sporthallen entry
DELETE FROM subcategories WHERE id = 'sporthallen';
DELETE FROM places WHERE id = 'sporthallen';

-- Add specific sports halls to city_services category
INSERT INTO subcategories (id, name, display_name, callback_data, category, active, "order") VALUES
('sporthalle_riederwald', 'Sporthalle Riederwald', '🏋️ Sporthalle Riederwald', 'item_sporthalle_riederwald', 'city_services', TRUE, 20),
('sporthalle_kalbach', 'Sporthalle Kalbach', '🏋️ Sporthalle Kalbach', 'item_sporthalle_kalbach', 'city_services', TRUE, 21),
('sporthalle_fechenheim', 'Sporthalle Fechenheim', '🏋️ Sporthalle Fechenheim', 'item_sporthalle_fechenheim', 'city_services', TRUE, 22),
('sporthalle_hoechst', 'Sporthalle Höchst', '🏋️ Sporthalle Höchst', 'item_sporthalle_hoechst', 'city_services', TRUE, 23),
('sporthalle_bornheim', 'Sporthalle Bornheim', '🏋️ Sporthalle Bornheim', 'item_sporthalle_bornheim', 'city_services', TRUE, 24)
ON CONFLICT (id) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    callback_data = EXCLUDED.callback_data,
    category = EXCLUDED.category,
    active = TRUE;

-- Add specific sports halls to places table
INSERT INTO places (id, name, emoji, description, address, working_hours, website, maps_link, frankfurt_pass_conditions, active) VALUES
('sporthalle_riederwald', 'Sporthalle Riederwald', '🏋️',
 'Современный спортивный зал для групповых занятий. Волейбол, баскетбол, гимнастика, фитнес.',
 'Am Erlenbruch 17, 60386 Frankfurt',
 'Пн-Пт 8:00-22:00, Сб-Вс 9:00-18:00',
 'https://www.frankfurt.de/sport',
 'https://www.google.com/maps/place/Sporthalle+Riederwald/@50.1234,8.7321,17z',
 'Льготная аренда для групповых занятий', TRUE),

('sporthalle_kalbach', 'Sporthalle Kalbach', '🏋️',
 'Спортзал в районе Калбах. Подходит для командных видов спорта и индивидуальных тренировок.',
 'Am Martinszehnten 2, 60437 Frankfurt',
 'Пн-Пт 8:00-22:00, Сб-Вс 9:00-18:00',
 'https://www.frankfurt.de/sport',
 'https://www.google.com/maps/place/Sporthalle+Kalbach/@50.1876,8.6543,17z',
 'Льготная аренда для групповых занятий', TRUE),

('sporthalle_fechenheim', 'Sporthalle Fechenheim', '🏋️',
 'Спортивный комплекс в Фехенхайме. Баскетбол, волейбол, бадминтон, настольный теннис.',
 'Alt-Fechenheim 112, 60386 Frankfurt',
 'Пн-Пт 8:00-22:00, Сб-Вс 9:00-18:00',
 'https://www.frankfurt.de/sport',
 'https://www.google.com/maps/place/Sporthalle+Fechenheim/@50.1298,8.7456,17z',
 'Льготная аренда для групповых занятий', TRUE),

('sporthalle_hoechst', 'Sporthalle Höchst', '🏋️',
 'Большой спортзал в Хёхсте. Проводятся соревнования, групповые тренировки, фитнес-классы.',
 'Palleskestraße 20, 65929 Frankfurt',
 'Пн-Пт 8:00-22:00, Сб-Вс 9:00-18:00',
 'https://www.frankfurt.de/sport',
 'https://www.google.com/maps/place/Sporthalle+H%C3%B6chst/@50.0987,8.5412,17z',
 'Льготная аренда для групповых занятий', TRUE),

('sporthalle_bornheim', 'Sporthalle Bornheim', '🏋️',
 'Спорткомплекс в Борнхайме. Фитнес, йога, единоборства, командные игры.',
 'Berger Str. 299, 60385 Frankfurt',
 'Пн-Пт 8:00-22:00, Сб-Вс 9:00-18:00',
 'https://www.frankfurt.de/sport',
 'https://www.google.com/maps/place/Sporthalle+Bornheim/@50.1345,8.7123,17z',
 'Льготная аренда для групповых занятий', TRUE)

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
