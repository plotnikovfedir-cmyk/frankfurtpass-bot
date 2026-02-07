-- Инициализация базы данных FrankfurtPass Bot

-- Расширение для UUID
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Таблица категорий
CREATE TABLE IF NOT EXISTS categories (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    display_name VARCHAR(100) NOT NULL,
    callback_data VARCHAR(50) NOT NULL,
    description TEXT,
    active BOOLEAN DEFAULT TRUE,
    "order" INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица подкатегорий (музеи, театры и т.д.)
CREATE TABLE IF NOT EXISTS subcategories (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    display_name VARCHAR(100) NOT NULL,
    callback_data VARCHAR(50) NOT NULL,
    category VARCHAR(50),
    active BOOLEAN DEFAULT TRUE,
    "order" INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица мест/заведений с подробной информацией
CREATE TABLE IF NOT EXISTS places (
    id VARCHAR(50) PRIMARY KEY,
    emoji VARCHAR(10),
    name VARCHAR(200) NOT NULL,
    frankfurt_pass_conditions TEXT,
    description TEXT,
    address TEXT,
    working_hours TEXT,
    transport TEXT,
    phone VARCHAR(50),
    website VARCHAR(500),
    maps_link VARCHAR(500),
    photo_url VARCHAR(500),
    additional_info TEXT,
    full_text TEXT,
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица пользователей бота
CREATE TABLE IF NOT EXISTS users (
    user_id BIGINT PRIMARY KEY,
    username VARCHAR(100),
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    language_code VARCHAR(10) DEFAULT 'de',
    is_blocked BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица для отслеживания взаимодействий пользователей
CREATE TABLE IF NOT EXISTS user_interactions (
    id SERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(user_id) ON DELETE CASCADE,
    place_id VARCHAR(50) REFERENCES places(id) ON DELETE SET NULL,
    action_type VARCHAR(50), -- 'view', 'favorite', 'share'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица избранного
CREATE TABLE IF NOT EXISTS favorites (
    id SERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(user_id) ON DELETE CASCADE,
    place_id VARCHAR(50) REFERENCES places(id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, place_id)
);

-- Таблица для логов и статистики
CREATE TABLE IF NOT EXISTS bot_logs (
    id SERIAL PRIMARY KEY,
    user_id BIGINT,
    message_type VARCHAR(50),
    message_text TEXT,
    command VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Индексы для оптимизации запросов
CREATE INDEX IF NOT EXISTS idx_categories_active ON categories(active);
CREATE INDEX IF NOT EXISTS idx_categories_order ON categories("order");
CREATE INDEX IF NOT EXISTS idx_subcategories_category ON subcategories(category);
CREATE INDEX IF NOT EXISTS idx_places_active ON places(active);
CREATE INDEX IF NOT EXISTS idx_users_last_active ON users(last_active);
CREATE INDEX IF NOT EXISTS idx_user_interactions_user ON user_interactions(user_id);
CREATE INDEX IF NOT EXISTS idx_user_interactions_place ON user_interactions(place_id);
CREATE INDEX IF NOT EXISTS idx_favorites_user ON favorites(user_id);

-- Триггеры для автоматического обновления updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_categories_updated_at BEFORE UPDATE ON categories
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_subcategories_updated_at BEFORE UPDATE ON subcategories
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_places_updated_at BEFORE UPDATE ON places
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Вставка начальных данных
INSERT INTO categories (id, name, display_name, callback_data, description, active, "order") VALUES
('tips', 'Советы', '💡 Полезные советы', 'tips', 'Важные советы для владельцев Frankfurt-Pass', TRUE, 0)
ON CONFLICT (id) DO NOTHING;

COMMENT ON TABLE categories IS 'Основные категории услуг FrankfurtPass';
COMMENT ON TABLE subcategories IS 'Подкатегории и группы внутри основных категорий';
COMMENT ON TABLE places IS 'Места и заведения с подробной информацией';
COMMENT ON TABLE users IS 'Пользователи Telegram бота';
COMMENT ON TABLE user_interactions IS 'История взаимодействий пользователей с местами';
COMMENT ON TABLE favorites IS 'Избранные места пользователей';
