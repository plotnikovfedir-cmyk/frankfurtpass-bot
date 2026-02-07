-- Migration: Add partners and offers tables
-- Date: 2026-02-06

-- Partners table
CREATE TABLE IF NOT EXISTS partners (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    short_name VARCHAR(100),
    emoji VARCHAR(10) DEFAULT '🏪',
    rating DECIMAL(2,1) DEFAULT 5.0,
    category VARCHAR(100),
    status VARCHAR(50) DEFAULT 'Открыто',
    address TEXT,
    phone VARCHAR(50),
    website VARCHAR(255),
    instagram VARCHAR(100),
    maps_link TEXT,
    description TEXT,
    team_info TEXT,
    working_hours VARCHAR(255),
    photo_url TEXT,
    active BOOLEAN DEFAULT TRUE,
    featured BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Partner offers table
CREATE TABLE IF NOT EXISTS partner_offers (
    id VARCHAR(100) PRIMARY KEY,
    partner_id VARCHAR(100) NOT NULL REFERENCES partners(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    emoji VARCHAR(10) DEFAULT '🎁',
    description TEXT,
    for_who VARCHAR(255),
    how_to TEXT,
    promo_code VARCHAR(50),
    badge VARCHAR(50),
    discount_percent INTEGER,
    is_top BOOLEAN DEFAULT FALSE,
    is_new BOOLEAN DEFAULT TRUE,
    valid_from DATE,
    valid_until DATE,
    active BOOLEAN DEFAULT TRUE,
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_partners_active ON partners(active);
CREATE INDEX IF NOT EXISTS idx_partner_offers_partner ON partner_offers(partner_id);
CREATE INDEX IF NOT EXISTS idx_partner_offers_active ON partner_offers(active);
CREATE INDEX IF NOT EXISTS idx_partner_offers_top ON partner_offers(is_top);

-- Insert Woof Tattoo partner
INSERT INTO partners (id, name, short_name, emoji, rating, category, status, address, phone, website, instagram, description, team_info, working_hours, photo_url, active, featured)
VALUES (
    'woof_tattoo',
    'Woof Tattoo & Custom Art Studio Frankfurt',
    'Woof Tattoo',
    '🎨',
    4.9,
    'Tattoo shop',
    'Открыто',
    'Brückenstraße 54, 60594 Frankfurt am Main, Hessen, Германия',
    '+49 69 30076498',
    'wooftattoo.com',
    'woof_tattoo',
    'Уютная тату-студия с художественной атмосферой и разными стилями: fine-line, микро-реализм, lettering, traditional и др.',
    'Международный коллектив мастеров, говорящих на нескольких языках и создающих уникальные дизайны.',
    'Пн-Сб 11:00-20:00',
    'https://images.unsplash.com/photo-1598371839696-5c5bb00bdc28?w=800&q=80',
    TRUE,
    TRUE
)
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    short_name = EXCLUDED.short_name,
    description = EXCLUDED.description,
    team_info = EXCLUDED.team_info,
    working_hours = EXCLUDED.working_hours,
    updated_at = CURRENT_TIMESTAMP;

-- Insert Woof Tattoo offers
INSERT INTO partner_offers (id, partner_id, title, emoji, description, for_who, how_to, promo_code, badge, discount_percent, is_top, is_new, sort_order)
VALUES
    ('woof_first_tattoo', 'woof_tattoo', '−20% на первое тату', '🔥', 'Скидка 20% на первую татуировку', 'Новым клиентам', 'Нажми «Получить код» и покажи при записи/в студии', 'WOOF20FIRST', '🔥 Хит', 20, FALSE, TRUE, 1),
    ('woof_birthday', 'woof_tattoo', '−20% в день рождения', '🎉', 'Скидка 20% на любое тату или услугу в твой день рождения', 'Именинникам', 'Нажми «Получить код», укажи дату рождения, покажи на месте', 'WOOFBDAY20', '🎉 Личное', 20, FALSE, TRUE, 2),
    ('woof_piercing', 'woof_tattoo', '−30% на первый пирсинг', '💎', 'Скидка 30% на первую процедуру пирсинга', 'Новым клиентам', 'Нажми «Получить код» и предъяви в салоне', 'WOOF30PIERCE', '💎 Топ недели', 30, TRUE, TRUE, 3)
ON CONFLICT (id) DO UPDATE SET
    title = EXCLUDED.title,
    description = EXCLUDED.description,
    promo_code = EXCLUDED.promo_code,
    is_top = EXCLUDED.is_top,
    updated_at = CURRENT_TIMESTAMP;

-- Partner applications table (for "Become a partner" requests)
CREATE TABLE IF NOT EXISTS partner_applications (
    id SERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL,
    username VARCHAR(255),
    first_name VARCHAR(255),
    business_name VARCHAR(255),
    category VARCHAR(100),
    offer_description TEXT,
    contact_info TEXT,
    status VARCHAR(20) DEFAULT 'pending',
    admin_comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_partner_applications_status ON partner_applications(status);
