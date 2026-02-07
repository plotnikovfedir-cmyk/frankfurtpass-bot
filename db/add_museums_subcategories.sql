-- Migration: Add museums to subcategories table
-- Date: 2026-02-06

-- Museums with 1 Euro entry (Frankfurt-Pass)
INSERT INTO subcategories (id, name, display_name, callback_data, category, active, "order") VALUES
('stadel', 'Städel Museum', '🎨 Städel Museum', 'item_stadel', '1euro', TRUE, 1),
('schirn', 'Schirn Kunsthalle', '🖼️ Schirn Kunsthalle', 'item_schirn', '1euro', TRUE, 2),
('senckenberg', 'Senckenberg Museum', '🦖 Senckenberg Museum', 'item_senckenberg', '1euro', TRUE, 3),
('liebieghaus', 'Liebieghaus', '🗿 Liebieghaus', 'item_liebieghaus', '1euro', TRUE, 4),
('geldmuseum', 'Geldmuseum', '💰 Geldmuseum', 'item_geldmuseum', '1euro', TRUE, 5)
ON CONFLICT (id) DO UPDATE SET
    category = EXCLUDED.category,
    display_name = EXCLUDED.display_name,
    callback_data = EXCLUDED.callback_data,
    active = TRUE;

-- Museums with 50% discount
INSERT INTO subcategories (id, name, display_name, callback_data, category, active, "order") VALUES
('kommunikation', 'Museum für Kommunikation', '📡 Museum für Kommunikation', 'item_kommunikation', '50percent', TRUE, 1),
('explora', 'Explora Museum', '🔬 Explora Museum', 'item_explora', '50percent', TRUE, 2),
('filmmuseum', 'Deutsches Filmmuseum', '🎬 Deutsches Filmmuseum', 'item_filmmuseum', '50percent', TRUE, 3)
ON CONFLICT (id) DO UPDATE SET
    category = EXCLUDED.category,
    display_name = EXCLUDED.display_name,
    callback_data = EXCLUDED.callback_data,
    active = TRUE;

-- Museums with free entry
INSERT INTO subcategories (id, name, display_name, callback_data, category, active, "order") VALUES
('judengasse', 'Museum Judengasse', '🕍 Museum Judengasse', 'item_judengasse', 'free', TRUE, 1),
('stoltze', 'Stoltze Museum', '📜 Stoltze Museum', 'item_stoltze', 'free', TRUE, 2),
('portikus', 'Portikus', '🏛️ Portikus', 'item_portikus', 'free', TRUE, 3),
('kunstverein', 'Frankfurter Kunstverein', '🎭 Frankfurter Kunstverein', 'item_kunstverein', 'free', TRUE, 4)
ON CONFLICT (id) DO UPDATE SET
    category = EXCLUDED.category,
    display_name = EXCLUDED.display_name,
    callback_data = EXCLUDED.callback_data,
    active = TRUE;

-- Add places data for museums if not exists
INSERT INTO places (id, name, emoji, description, address, phone, website, working_hours, frankfurt_pass_conditions, active) VALUES
('stadel', 'Städel Museum', '🎨',
 'Один из крупнейших художественных музеев Германии. Коллекция охватывает 700 лет европейского искусства.',
 'Schaumainkai 63, 60596 Frankfurt', '+49 69 605098200', 'https://www.staedelmuseum.de',
 'Вт-Вс 10:00-18:00, Чт до 21:00',
 'Вход 1€ с Frankfurt-Pass', TRUE),

('schirn', 'Schirn Kunsthalle', '🖼️',
 'Ведущий выставочный зал современного искусства в центре Франкфурта.',
 'Römerberg, 60311 Frankfurt', '+49 69 299882-0', 'https://www.schirn.de',
 'Вт-Вс 10:00-19:00, Ср, Чт до 22:00',
 'Вход 1€ с Frankfurt-Pass', TRUE),

('senckenberg', 'Senckenberg Naturmuseum', '🦖',
 'Второй по величине музей естественной истории в Германии. Знаменитые скелеты динозавров.',
 'Senckenberganlage 25, 60325 Frankfurt', '+49 69 7542-0', 'https://www.senckenberg.de',
 'Пн-Пт 9:00-17:00, Сб-Вс 9:00-18:00',
 'Вход 1€ с Frankfurt-Pass', TRUE),

('liebieghaus', 'Liebieghaus Skulpturensammlung', '🗿',
 'Музей скульптур от античности до классицизма в красивой вилле XIX века.',
 'Schaumainkai 71, 60596 Frankfurt', '+49 69 650049-0', 'https://www.liebieghaus.de',
 'Вт-Вс 10:00-18:00, Чт до 21:00',
 'Вход 1€ с Frankfurt-Pass', TRUE),

('geldmuseum', 'Geldmuseum der Bundesbank', '💰',
 'Интерактивный музей о деньгах, валюте и монетарной политике. Бесплатный вход для всех!',
 'Wilhelm-Epstein-Straße 14, 60431 Frankfurt', '+49 69 9566-3073', 'https://www.bundesbank.de/geldmuseum',
 'Вт-Вс 10:00-17:00',
 'Вход бесплатный (1€ спец. выставки)', TRUE),

('kommunikation', 'Museum für Kommunikation', '📡',
 'Музей истории связи и коммуникаций от почтовых голубей до интернета.',
 'Schaumainkai 53, 60596 Frankfurt', '+49 69 60600', 'https://www.mfk-frankfurt.de',
 'Вт-Вс 10:00-18:00',
 'Скидка 50% с Frankfurt-Pass', TRUE),

('explora', 'ExploraMuseum', '🔬',
 'Интерактивный научный музей с оптическими иллюзиями и экспериментами.',
 'Glauburgstraße 1, 60318 Frankfurt', '+49 69 78888830', 'https://www.explora-frankfurt.de',
 'Пн-Пт 10:00-18:00, Сб-Вс 10:00-19:00',
 'Скидка 50% с Frankfurt-Pass', TRUE),

('filmmuseum', 'Deutsches Filmmuseum', '🎬',
 'Музей истории кино с кинозалом и интерактивными выставками.',
 'Schaumainkai 41, 60596 Frankfurt', '+49 69 961220-220', 'https://www.deutsches-filminstitut.de',
 'Вт-Вс 10:00-18:00',
 'Скидка 50% с Frankfurt-Pass', TRUE),

('judengasse', 'Museum Judengasse', '🕍',
 'Музей на месте бывшего еврейского гетто с археологическими находками.',
 'Battonnstraße 47, 60311 Frankfurt', '+49 69 212-35000', 'https://www.juedischesmuseum.de',
 'Вт-Вс 10:00-18:00',
 'Бесплатный вход с Frankfurt-Pass', TRUE),

('stoltze', 'Stoltze-Museum', '📜',
 'Музей, посвящённый Фридриху Штольце - франкфуртскому поэту и сатирику.',
 'Markt 7, 60311 Frankfurt', '+49 69 212-30352', 'https://www.frankfurt.de/stoltze',
 'Ср 10:00-17:00, Сб-Вс 11:00-17:00',
 'Бесплатный вход с Frankfurt-Pass', TRUE),

('portikus', 'Portikus', '🏛️',
 'Галерея современного искусства на острове в реке Майн.',
 'Alte Brücke 2, 60594 Frankfurt', '+49 69 962445-0', 'https://www.portikus.de',
 'Ср-Пн 11:00-18:00',
 'Бесплатный вход', TRUE),

('kunstverein', 'Frankfurter Kunstverein', '🎭',
 'Один из старейших художественных союзов Германии с выставками современного искусства.',
 'Steinernes Haus am Römerberg, Markt 44, 60311 Frankfurt', '+49 69 219314-0', 'https://www.fkv.de',
 'Вт-Вс 11:00-19:00',
 'Бесплатный вход с Frankfurt-Pass', TRUE)
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    emoji = EXCLUDED.emoji,
    description = EXCLUDED.description,
    address = EXCLUDED.address,
    phone = EXCLUDED.phone,
    website = EXCLUDED.website,
    working_hours = EXCLUDED.working_hours,
    frankfurt_pass_conditions = EXCLUDED.frankfurt_pass_conditions,
    active = EXCLUDED.active;
