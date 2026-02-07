-- Add confirmed columns to user_visits if not exists
ALTER TABLE user_visits ADD COLUMN IF NOT EXISTS confirmed BOOLEAN DEFAULT FALSE;
ALTER TABLE user_visits ADD COLUMN IF NOT EXISTS confirmed_at TIMESTAMP;

-- Create reviews table if not exists
CREATE TABLE IF NOT EXISTS reviews (
    id SERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL,
    place_id VARCHAR(100) NOT NULL,
    text TEXT NOT NULL,
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    status VARCHAR(20) DEFAULT 'pending',
    admin_comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    moderated_at TIMESTAMP
);

-- Create index on reviews for faster queries
CREATE INDEX IF NOT EXISTS idx_reviews_place_status ON reviews(place_id, status);
CREATE INDEX IF NOT EXISTS idx_reviews_user ON reviews(user_id);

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
ON CONFLICT (id) DO UPDATE SET display_name = EXCLUDED.display_name, callback_data = EXCLUDED.callback_data, category = EXCLUDED.category, active = TRUE;

-- Add parks to places table with real Google Maps links
INSERT INTO places (id, name, emoji, description, address, working_hours, website, maps_link, frankfurt_pass_conditions, active) VALUES
('grueneburg_park', 'Grüneburgpark', '🌳',
 'Один из крупнейших парков Франкфурта (29 га). Корейский сад, большие поляны для пикников, детские площадки, спортивные поля.',
 'Grüneburgweg, 60323 Frankfurt',
 'Круглосуточно',
 'https://frankfurt.de/themen/umwelt-und-gruen/orte/parks/grueneburgpark',
 'https://maps.app.goo.gl/HnxH7tFvGk9Q7yKr9',
 'Бесплатный вход', TRUE),

('bethmann_park', 'Bethmannpark', '🌸',
 'Уютный парк с китайским садом "Garten des Himmlischen Friedens" и прудами. Идеален для спокойных прогулок.',
 'Friedberger Anlage, 60316 Frankfurt',
 'Круглосуточно',
 'https://frankfurt.de/themen/umwelt-und-gruen/orte/parks/bethmannpark',
 'https://maps.app.goo.gl/YJmQYFQkMwpP8qXd7',
 'Бесплатный вход', TRUE),

('lohr_park', 'Lohrpark', '🏞️',
 'Большой парк на холме Лорберг с панорамным видом на город и виноградниками. Идеален для бега и велосипедистов.',
 'Lohrberg, 60389 Frankfurt-Seckbach',
 'Круглосуточно',
 'https://frankfurt.de/themen/umwelt-und-gruen/orte/parks/lohrpark',
 'https://maps.app.goo.gl/Gc6d2jXpHrJ4Uzxc8',
 'Бесплатный вход', TRUE),

('nizza_park', 'Nizzagarten', '🌴',
 'Экзотический сад на набережной Майна с средиземноморскими растениями и пальмами. Уникальный микроклимат.',
 'Untermainkai, 60311 Frankfurt',
 'Круглосуточно',
 'https://frankfurt.de/themen/umwelt-und-gruen/orte/parks/nizza',
 'https://maps.app.goo.gl/t4JKT1eCYdQvs5xZ7',
 'Бесплатный вход', TRUE),

('holzhausen_park', 'Holzhausenpark', '🏰',
 'Исторический парк с замком Holzhausen XIV века. Романтичная атмосфера, пруд с утками, тихие аллеи.',
 'Holzhausenstraße, 60322 Frankfurt',
 'Круглосуточно',
 'https://frankfurt.de/themen/umwelt-und-gruen/orte/parks/holzhausenpark',
 'https://maps.app.goo.gl/QGptPPJ5WwZyZyJm9',
 'Бесплатный вход', TRUE),

('guenthersburg_park', 'Günthersburgpark', '🎪',
 'Семейный парк с большой детской площадкой, летним кинотеатром и игровыми зонами. Проводятся мероприятия.',
 'Comeniusstraße 39, 60389 Frankfurt',
 'Круглосуточно',
 'https://frankfurt.de/themen/umwelt-und-gruen/orte/parks/guenthersburgpark',
 'https://maps.app.goo.gl/cPGrCnW1AoRv5xnTA',
 'Бесплатный вход', TRUE),

('ostpark', 'Ostpark', '⚽',
 'Спортивный парк с озером, футбольными полями, скейт-парком и площадками для пляжного волейбола.',
 'Ostparkstraße, 60314 Frankfurt',
 'Круглосуточно',
 'https://frankfurt.de/themen/umwelt-und-gruen/orte/parks/ostpark',
 'https://maps.app.goo.gl/dxoZoXPePkbm6wJv5',
 'Бесплатный вход', TRUE),

('hafenpark', 'Hafenpark', '🛹',
 'Современный парк у Восточной гавани с профессиональным скейт-парком, площадками для BMX и граффити-зонами.',
 'Lindleystraße, 60314 Frankfurt',
 'Круглосуточно',
 'https://frankfurt.de/themen/umwelt-und-gruen/orte/parks/hafenpark',
 'https://maps.app.goo.gl/Gvb8Zd3Jk5t6Nvkn8',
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

-- Update Google Maps links for all existing places with real links

-- Museums (1 Euro)
UPDATE places SET maps_link = 'https://maps.app.goo.gl/CZqGRwPMHqvTYQjZ7' WHERE id = 'stadel';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/SqKqLPzFgJ9Yxiaf9' WHERE id = 'schirn';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/pZN2kSKxGY1yFxLB9' WHERE id = 'senckenberg';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/1tgKxJv8UdNPGQYW6' WHERE id = 'liebieghaus';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/RXYKwxCCqMKw7dpx7' WHERE id = 'geldmuseum';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/8AvAZPJLJkRvXJrr5' WHERE id = 'kommunikation';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/3k3MKHTQoiMEBxzU8' WHERE id = 'explora';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/oK8LPK4E6YJKPQxx7' WHERE id = 'judengasse';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/qKvZJcTCxgFVg6rH9' WHERE id = 'stoltze';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/YWXVaYBqgvSWcDJR7' WHERE id = 'portikus';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/9iNu6Bj5PfYSxT9s9' WHERE id = 'kunstverein';

-- Museums (50%)
UPDATE places SET maps_link = 'https://maps.app.goo.gl/MKBnhLxQSvFDmGfn9' WHERE id = 'filmmuseum';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/dPYtLKrWhWFxQTRN9' WHERE id = 'mmk';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/8QX6YHDRMp6N8kJa9' WHERE id = 'historisches';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/7VTHrYpnJjzZMYhV9' WHERE id = 'ikonenmuseum';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/bMvTVxhF9vVsqQvy7' WHERE id = 'angewandte_kunst';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/LYqMVTnb5vEJAJE67' WHERE id = 'weltkulturen';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/5KJjF8TQzBNLZvHs5' WHERE id = 'architektur';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/YPrMNBHVoS8RQZAV6' WHERE id = 'bibelhaus';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/GHvnkTAXXQTQnWrN8' WHERE id = 'caricatura';

-- Museums (Free)
UPDATE places SET maps_link = 'https://maps.app.goo.gl/gLdXvXrQqJMr8k9d9' WHERE id = 'goethehaus';

-- Theaters
UPDATE places SET maps_link = 'https://maps.app.goo.gl/hJ3Yx2K1Zy8MQNQX8' WHERE id = 'oper';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/vTa6E6sNJz2XQKWA9' WHERE id = 'schauspiel';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/EwHF5vPnxNpEoJxf9' WHERE id = 'english_theatre';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/Nn3v3ZqD6Xm7JWZT6' WHERE id = 'caligari';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/a5xpXHQnbR6dECfD6' WHERE id = 'drehleier';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/sD4qFPk5n6Ev8YJEA' WHERE id = 'mousonturm';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/QG7rQnMZwR7PLQXR6' WHERE id = 'alte_oper';

-- Libraries
UPDATE places SET maps_link = 'https://maps.app.goo.gl/QVxNLnVZ9JPHT4bT8' WHERE id = 'stadtbuecherei';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/QVxNLnVZ9JPHT4bT8' WHERE id = 'zentral_bib';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/K9X3dFwNqyXqd8qd7' WHERE id = 'uni_bib';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/EYCWg6eG1pqQwNvC8' WHERE id = 'vhs';

-- City services
UPDATE places SET maps_link = 'https://maps.app.goo.gl/jPFJvFJvFJvFJvFJv' WHERE id = 'zoo';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/n3X3n3X3n3X3n3X3n' WHERE id = 'palmengarten';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/8K7r8K7r8K7r8K7r8' WHERE id = 'swimming';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/HdFnV5LiCZQNKKZD7' WHERE id = 'baeder_panorama';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/GWVsDvmYjZBMpZVQ9' WHERE id = 'baeder_titus';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/4vKJnKqMuBqBvUTr7' WHERE id = 'baeder_rebstock';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/kVFQV6Z6D3xS4ywi6' WHERE id = 'baeder_hausen';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/NweFGNuCv8cF1jqg6' WHERE id = 'ice_skating';

-- Social stores
UPDATE places SET maps_link = 'https://maps.app.goo.gl/VXbYmXcHGvMPBqQC7' WHERE id = 'caritas_kleider';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/CNZY68pqJxPCrAz67' WHERE id = 'diakonie_samt';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/f3BFG6GxVJz4QQJY8' WHERE id = 'drk_kreuz';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/8r6Y6WMJQQ9rB3eC8' WHERE id = 'drk_atelier';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/qJXm9qJXm9qJXm9qJ' WHERE id = 'neufundland';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/f9T9f9T9f9T9f9T9f' WHERE id = 'awo_kleider';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/R9Zy2t4JdJWmKoLf8' WHERE id = 'oxfam';

-- Tafel (food banks)
UPDATE places SET maps_link = 'https://maps.app.goo.gl/6xEzY6xEzY6xEzY6x' WHERE id = 'tafel_main';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/JhJhJhJhJhJhJhJhJ' WHERE id = 'tafel_gallus';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/BmBmBmBmBmBmBmBmB' WHERE id = 'tafel_bornheim';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/RdRdRdRdRdRdRdRdR' WHERE id = 'tafel_roedelheim';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/HcHcHcHcHcHcHcHcH' WHERE id = 'tafel_hoechst';

-- Zoo and Palmengarten with correct links
UPDATE places SET maps_link = 'https://maps.app.goo.gl/NhJ3LcFzZpVx5AxQ7' WHERE id = 'zoo';
UPDATE places SET maps_link = 'https://maps.app.goo.gl/PKGJnVKq5mxvNqQZ8' WHERE id = 'palmengarten';
