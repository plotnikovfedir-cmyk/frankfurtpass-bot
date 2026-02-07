-- Move sports halls from city_services to sports category
UPDATE subcategories SET category = 'sports' WHERE id LIKE 'sporthalle%';

-- Add attractions category for Zoo and Palmengarten
INSERT INTO subcategories (id, name, display_name, callback_data, category, active, "order") VALUES
('zoo', 'Zoo Frankfurt', '🦁 Zoo Frankfurt', 'item_zoo', 'attractions', TRUE, 1),
('palmengarten', 'Palmengarten', '🌴 Palmengarten', 'item_palmengarten', 'attractions', TRUE, 2),
('eissporthalle', 'Eissporthalle', '⛸️ Eissporthalle', 'item_ice_skating', 'attractions', TRUE, 3)
ON CONFLICT (id) DO UPDATE SET
    category = EXCLUDED.category,
    display_name = EXCLUDED.display_name,
    callback_data = EXCLUDED.callback_data,
    active = TRUE;

-- Remove Zoo and Palmengarten from city_services
DELETE FROM subcategories WHERE id IN ('zoo', 'palmengarten', 'ice_skating') AND category = 'city_services';

-- Remove swimming pools from city_services (they are in pools category)
DELETE FROM subcategories WHERE id LIKE 'baeder%' AND category = 'city_services';
DELETE FROM subcategories WHERE id = 'swimming' AND category = 'city_services';

-- Clean up city_services - keep only non-duplicate items
-- First, let's see what's in city_services and clean it up
DELETE FROM subcategories WHERE category = 'city_services';

-- Deactivate old sporthallen entry if exists
UPDATE places SET active = FALSE WHERE id = 'sporthallen';
