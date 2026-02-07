-- Migration: Add housing category and new items
-- Date: 2026-02-06

-- Add housing category
INSERT INTO categories (id, name, display_name, callback_data, description, active, "order") VALUES
('city_housing', 'Жилье', '🏠 Жильё и услуги', 'cat_housing', 'Жилищные услуги и консультации', TRUE, 8)
ON CONFLICT (id) DO NOTHING;

-- Add housing subcategories
INSERT INTO subcategories (id, name, display_name, callback_data, category, active, "order") VALUES
('wohnungsamt', 'Wohnungsamt', '🏠 Жилищное ведомство', 'item_wohnungsamt', 'city_housing', TRUE, 1),
('stadtwerke_beratung', 'Stadtwerke Beratung', '💡 Консультации Stadtwerke', 'item_stadtwerke_beratung', 'city_housing', TRUE, 2),
('mietberatung', 'Mietberatung', '📋 Консультации арендаторов', 'item_mietberatung', 'city_housing', TRUE, 3),
('sozialwohnungen', 'Sozialwohnungen', '🏘️ Социальное жильё', 'item_sozialwohnungen', 'city_housing', TRUE, 4),
('stromspar', 'Stromspar-Check', '⚡ Экономия электричества', 'item_stromspar', 'city_housing', TRUE, 5)
ON CONFLICT (id) DO NOTHING;

-- Add housing places
INSERT INTO places (id, name, emoji, description, address, phone, website, working_hours, frankfurt_pass_conditions, active) VALUES
('wohnungsamt', 'Жилищное ведомство / Wohnungsamt', '🏠',
 'Помощь в поиске жилья и жилищные консультации. Здесь можно получить информацию о социальном жилье, субсидиях на аренду (Wohngeld) и программах поддержки.',
 'Kurt-Schumacher-Str. 10, 60311 Frankfurt', '+496921241000', 'https://frankfurt.de/wohnen',
 'Пн-Чт 8:00-16:00, Пт 8:00-12:00',
 'С Frankfurt-Pass: приоритетная консультация, помощь в оформлении субсидий',
 TRUE),

('stadtwerke_beratung', 'Консультации Городских служб / Stadtwerke Beratung', '💡',
 'Консультации по коммунальным услугам и энергосбережению. Помощь в выборе тарифов, оформлении льгот на электричество и газ.',
 'Solmsstraße 38, 60486 Frankfurt', '+496921242000', 'https://stadtwerke-frankfurt.de',
 'Пн-Пт 8:00-18:00',
 'С Frankfurt-Pass: скидки на коммунальные услуги, бесплатная консультация',
 TRUE),

('mietberatung', 'Консультации арендаторов / Mietberatung', '📋',
 'Юридические консультации по вопросам аренды. Помощь при конфликтах с арендодателем, проверка договоров, защита прав арендаторов.',
 'Dominikanergasse 5, 60311 Frankfurt', '+496921243000', 'https://frankfurt.de/mietberatung',
 'Пн,Ср,Пт 10:00-12:00, Чт 16:00-18:00',
 'С Frankfurt-Pass: бесплатная юридическая консультация по аренде',
 TRUE),

('sozialwohnungen', 'Социальное жильё / Sozialwohnungen', '🏘️',
 'Управление социальным жильём и субсидии. Информация о доступном жилье, подача заявок на социальное жильё (WBS).',
 'Eschersheimer Landstr. 241-249, 60320 Frankfurt', '+496921244000', 'https://frankfurt.de/sozialwohnung',
 'Пн-Чт 8:00-15:00, Пт 8:00-12:00',
 'С Frankfurt-Pass: приоритет в очереди на социальное жильё',
 TRUE),

('stromspar', 'Stromspar-Check / Экономия электричества', '⚡',
 'Бесплатная проверка энергопотребления от Caritas. Специалисты приходят домой и помогают снизить счета за электричество и воду.',
 'Alte Mainzer Gasse 10, 60311 Frankfurt', '+4969298980', 'https://caritas-frankfurt.de/stromspar',
 'По записи',
 'С Frankfurt-Pass: полностью бесплатная услуга + бесплатные энергосберегающие лампы',
 TRUE)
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

-- Add new sporthalle to sports category
INSERT INTO subcategories (id, name, display_name, callback_data, category, active, "order") VALUES
('sporthalle_mitte', 'Sporthalle Mitte', '🏐 Sporthalle Mitte', 'item_sporthalle_mitte', 'sports', TRUE, 6)
ON CONFLICT (id) DO NOTHING;

INSERT INTO places (id, name, emoji, description, address, phone, website, working_hours, frankfurt_pass_conditions, active) VALUES
('sporthalle_mitte', 'Спортивный зал Центр / Sporthalle Mitte', '🏐',
 'Многофункциональный спортивный зал в центре Франкфурта. Волейбол, баскетбол, бадминтон и другие виды спорта.',
 'Eschersheimer Landstr. 14, 60322 Frankfurt', '+496921240123', 'https://frankfurt.de/sporthalle-mitte',
 'Пн-Пт 8:00-22:00, Сб-Вс 9:00-20:00',
 'С Frankfurt-Pass: бесплатное посещение или значительная скидка',
 TRUE)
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
