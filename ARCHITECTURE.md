# 🏗️ Архитектура проекта FrankfurtPass Bot

## Общая схема

```
┌─────────────────────────────────────────────────────────────────┐
│                         ПОЛЬЗОВАТЕЛИ                            │
│                                                                 │
│  ┌──────────────┐                          ┌──────────────┐    │
│  │   Telegram   │                          │   Браузер    │    │
│  │  Messenger   │                          │ (Админ-панель│    │
│  └──────┬───────┘                          └──────┬───────┘    │
└─────────┼─────────────────────────────────────────┼────────────┘
          │                                         │
          ▼                                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                         DOCKER COMPOSE                          │
│                                                                 │
│  ┌─────────────────┐  ┌─────────────────┐  ┌──────────────┐   │
│  │  Telegram Bot   │  │   Admin Panel   │  │  PostgreSQL  │   │
│  │   (aiogram)     │  │    (FastAPI)    │  │      DB      │   │
│  │                 │  │                 │  │              │   │
│  │ • Меню/кнопки  │  │ • Категории    │  │ • users      │   │
│  │ • Партнёры    │  │ • Настройки    │  │ • places     │   │
│  │ • Избранное   │  │ • Места        │  │ • partners   │   │
│  │ • Поиск       │  │ • Партнёры     │  │ • categories │   │
│  │ • Отзывы      │  │ • Заявки       │  │ • favorites  │   │
│  │               │  │ • Отзывы       │  │ • reviews    │   │
│  │ polling       │  │ Port: 8081     │  │ Port: 5433   │   │
│  └───────┬───────┘  └───────┬────────┘  └──────┬───────┘   │
│          │                  │                   │           │
│          └──────────────────┴───────────────────┘           │
│                         asyncpg                              │
└─────────────────────────────────────────────────────────────────┘
```

## Telegram Bot - Архитектура

### Структура main.py

```
bot/main.py (~2000 строк)
│
├── IMPORTS & CONFIG
│   ├── aiogram (Bot, Dispatcher, Router, F)
│   ├── asyncpg (database connection pool)
│   └── Environment variables (BOT_TOKEN, DB_*, ADMIN_USER_IDS)
│
├── DATABASE FUNCTIONS
│   ├── get_categories()           # Список категорий из БД
│   ├── get_category_description() # Описание категории по id
│   ├── get_setting()              # Настройки бота из bot_settings
│   ├── get_subcategories()        # Подкатегории
│   ├── get_places_by_category()   # Места по категории
│   ├── get_place_details()        # Детали места
│   ├── save_user()                # Сохранение пользователя
│   ├── add_to_favorites()         # Добавить в избранное
│   ├── remove_from_favorites()    # Удалить из избранного
│   ├── get_favorites()            # Список избранного
│   ├── is_favorite()              # Проверка избранного
│   ├── search_places()            # Поиск мест
│   ├── save_review()              # Сохранить отзыв
│   ├── get_partners()             # Список партнёров
│   └── get_partner_offers()       # Предложения партнёра
│
├── HELPER FUNCTIONS
│   ├── build_main_keyboard()      # Главное меню (16 категорий)
│   ├── build_place_keyboard()     # Кнопки карточки места
│   ├── build_back_keyboard()      # Кнопка "Назад"
│   ├── safe_delete_and_send()     # Удаление старого + отправка нового
│   ├── send_and_track()           # Отправка с отслеживанием
│   └── escape_markdown()          # Экранирование спецсимволов
│
├── COMMAND HANDLERS
│   ├── /start                     # Приветствие + главное меню
│   ├── /help                      # Справка
│   ├── /search                    # Поиск мест
│   └── /favorites                 # Избранное
│
├── CALLBACK HANDLERS
│   │
│   ├── NAVIGATION
│   │   ├── main_menu              # Возврат в главное меню
│   │   ├── cat_*                  # Переход в категорию
│   │   └── subcat_*               # Переход в подкатегорию
│   │
│   ├── PLACES
│   │   ├── item_*                 # Показать карточку места
│   │   ├── fav_*                  # Добавить/убрать из избранного
│   │   └── visit_*                # Отметить посещённым
│   │
│   ├── PARTNERS (🔒 Только для своих)
│   │   ├── partners_list          # Список партнёров
│   │   ├── partner_*              # Карточка партнёра
│   │   ├── partner_offers_*       # Предложения партнёра
│   │   ├── offer:*:*              # Карточка предложения
│   │   ├── get_code:*:*           # Получить промокод
│   │   └── partner_apply          # Заявка на партнёрство
│   │
│   ├── REVIEWS
│   │   ├── review_*               # Начать отзыв
│   │   └── review_rating_*        # Выбор оценки
│   │
│   └── OTHER
│       ├── feedback               # Написать разработчику
│       ├── tips                   # Полезные советы
│       └── quests                 # Квесты (в разработке)
│
├── FSM STATES
│   ├── SearchState                # Состояние поиска
│   ├── ReviewState                # Состояние написания отзыва
│   ├── FeedbackState              # Состояние обратной связи
│   └── PartnerApplicationState    # Заявка на партнёрство
│
└── MAIN
    ├── on_startup()               # Создание пула БД
    ├── on_shutdown()              # Закрытие пула
    └── main()                     # Запуск polling
```

### Схема обработки callback_data

```
callback_data format:
├── Simple: "main_menu", "tips", "feedback"
├── Category: "cat_theatres", "cat_museums"
├── Subcategory: "subcat_1euro", "subcat_legal"
├── Item: "item_stadel", "item_zoo"
├── Partner: "partner_woof_tattoo"
├── Offer: "offer:partner_id:offer_id"
├── Action: "fav_stadel", "visit_zoo"
└── Review: "review_stadel", "review_rating_5_stadel"
```

### Категории главного меню (16 кнопок)

```python
MAIN_MENU = [
    ["🏛️ Музеи",        "cat_museums"],
    ["🎭 Театры",       "cat_theatres"],
    ["🏊 Бассейны",     "cat_pools"],
    ["🏋️ Спортзалы",    "cat_sports"],
    ["📚 Библиотеки",   "cat_libraries"],
    ["🌳 Парки",        "cat_parks"],
    ["🛒 Соц. магазины", "cat_social_stores"],
    ["🥫 Продуктовые банки", "cat_food_banks"],
    ["🦁 Зоопарк и сады", "cat_zoo"],
    ["💡 Консультации",  "cat_consultations"],
    ["🏠 Жильё и услуги", "city_housing"],
    ["🔒 Только для своих", "partners"],  # Партнёры
    ["🎫 Deutschland Ticket", "deutschland_ticket"],
    ["💡 Советы",       "tips"],
    ["🏆 Квесты",       "quests"],
]
```

## База данных - Схема

### Таблицы

```sql
-- Категории меню
categories (
    id VARCHAR(50) PRIMARY KEY,      -- "cat_theatres"
    name VARCHAR(100),                -- "Театры"
    display_name VARCHAR(200),        -- "🎭 Театры"
    callback_data VARCHAR(50),        -- "theaters" (для подкатегорий)
    description TEXT,                 -- Текст описания в боте
    "order" INTEGER,                  -- Порядок сортировки
    active BOOLEAN DEFAULT TRUE
)

-- Места
places (
    id VARCHAR(50) PRIMARY KEY,       -- "stadel"
    emoji VARCHAR(10),                -- "🎨"
    name VARCHAR(200),                -- "Städel Museum"
    frankfurt_pass_conditions TEXT,   -- Условия для FrankfurtPass
    description TEXT,                 -- Описание
    address TEXT,                     -- Адрес
    working_hours TEXT,               -- Часы работы
    transport TEXT,                   -- Транспорт
    phone VARCHAR(50),
    website VARCHAR(500),
    maps_link VARCHAR(500),           -- Google Maps URL
    photo_url VARCHAR(500),
    active BOOLEAN DEFAULT TRUE
)

-- Партнёры (🔒 Только для своих)
partners (
    id VARCHAR(50) PRIMARY KEY,       -- "woof_tattoo"
    name VARCHAR(200),                -- "Woof Tattoo"
    emoji VARCHAR(10),                -- "🎨"
    description TEXT,                 -- Описание
    address TEXT,
    phone VARCHAR(50),
    instagram VARCHAR(100),
    website VARCHAR(500),
    photo_url VARCHAR(500),
    active BOOLEAN DEFAULT TRUE
)

-- Предложения партнёров
partner_offers (
    id VARCHAR(50),
    partner_id VARCHAR(50) REFERENCES partners(id),
    title VARCHAR(200),               -- "-20% на первое тату"
    emoji VARCHAR(10),
    description TEXT,
    promo_code VARCHAR(50),           -- "WOOF20FIRST"
    discount_percent INTEGER,
    for_who VARCHAR(200),             -- "Новым клиентам"
    how_to TEXT,                      -- Инструкция
    active BOOLEAN DEFAULT TRUE,
    PRIMARY KEY (id, partner_id)
)

-- Заявки на партнёрство
partner_applications (
    id SERIAL PRIMARY KEY,
    user_id BIGINT,
    business_name VARCHAR(200),
    contact_info TEXT,
    description TEXT,
    status VARCHAR(20) DEFAULT 'pending',  -- pending/approved/rejected
    created_at TIMESTAMP,
    processed_at TIMESTAMP
)

-- Настройки бота
bot_settings (
    key VARCHAR(100) PRIMARY KEY,     -- "main_menu_text"
    value TEXT,                       -- Значение
    description VARCHAR(255),         -- Описание
    updated_at TIMESTAMP
)

-- Пользователи
users (
    user_id BIGINT PRIMARY KEY,
    username VARCHAR(100),
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    created_at TIMESTAMP,
    last_activity TIMESTAMP
)

-- Избранное
favorites (
    user_id BIGINT REFERENCES users(user_id),
    place_id VARCHAR(50) REFERENCES places(id),
    created_at TIMESTAMP,
    PRIMARY KEY (user_id, place_id)
)

-- Отзывы
reviews (
    id SERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(user_id),
    place_id VARCHAR(50) REFERENCES places(id),
    rating INTEGER CHECK (rating BETWEEN 1 AND 5),
    text TEXT,
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP
)

-- Посещённые места
visited_places (
    user_id BIGINT,
    place_id VARCHAR(50),
    visited_at TIMESTAMP,
    PRIMARY KEY (user_id, place_id)
)
```

## Admin Panel - Структура

### Маршруты (Routes)

```
/                    GET   - Страница логина
/login               POST  - Аутентификация
/logout              GET   - Выход
/dashboard           GET   - Дашборд со статистикой

/categories          GET   - Список категорий
/categories/{id}     GET   - Редактирование категории
/categories/{id}/update POST - Сохранение категории

/settings            GET   - Настройки бота
/settings/{key}      GET   - Редактирование настройки
/settings/{key}/update POST - Сохранение настройки

/places              GET   - Список мест
/places/{id}         GET   - Редактирование места
/places/{id}/update  POST  - Сохранение места

/partners            GET   - Список партнёров
/partners/new        GET   - Форма создания
/partners/create     POST  - Создание партнёра
/partners/{id}       GET   - Редактирование партнёра
/partners/{id}/update POST - Сохранение партнёра
/partners/{id}/delete POST - Удаление партнёра
/partners/{id}/offers/new    GET  - Форма предложения
/partners/{id}/offers/create POST - Создание предложения
/partners/{id}/offers/{oid}  GET  - Редактирование предложения
/partners/{id}/offers/{oid}/update POST
/partners/{id}/offers/{oid}/delete POST

/applications        GET   - Заявки на партнёрство
/applications/{id}/approve POST - Одобрить
/applications/{id}/reject  POST - Отклонить

/reviews             GET   - Модерация отзывов
/users               GET   - Список пользователей
```

### Шаблоны (Templates)

```
admin/templates/
├── base.html              # Базовый шаблон с навигацией
├── login.html             # Страница логина
├── dashboard.html         # Дашборд
├── categories.html        # Список категорий
├── category_detail.html   # Редактирование категории
├── settings.html          # Список настроек
├── setting_detail.html    # Редактирование настройки
├── places.html            # Список мест
├── place_detail.html      # Редактирование места
├── partners.html          # Список партнёров
├── partner_detail.html    # Редактирование партнёра
├── partner_new.html       # Создание партнёра
├── offer_detail.html      # Редактирование предложения
├── offer_new.html         # Создание предложения
├── applications.html      # Заявки на партнёрство
├── reviews.html           # Модерация отзывов
└── users.html             # Список пользователей
```

## Потоки данных

### 1. Пользователь открывает главное меню

```
User → /start
  ↓
Bot.cmd_start()
  ↓
get_setting('main_menu_text')  →  bot_settings table
get_setting('main_menu_photo') →  bot_settings table
  ↓
send_and_track(welcome_text, photo, keyboard)
  ↓
Telegram API → User sees menu
```

### 2. Пользователь выбирает категорию

```
User → clicks "🎭 Театры" button
  ↓
callback_data = "cat_theatres"
  ↓
show_category_menu()
  ↓
get_category_description("cat_theatres") → categories.description
get_places_by_category("theaters")       → places table
  ↓
Build inline keyboard with places
  ↓
safe_delete_and_send()
  ↓
User sees list of theaters
```

### 3. Партнёр и промокод

```
User → "🔒 Только для своих"
  ↓
show_partners_list()
  ↓
get_partners() → partners table
  ↓
User → clicks partner
  ↓
show_partner_card() → partner details + offers
  ↓
User → clicks offer
  ↓
show_offer_card() → offer details
  ↓
User → "Получить код"
  ↓
show_promo_code() → displays promo_code
```

## Конфигурация

### Environment Variables (.env)

```bash
# Telegram Bot
BOT_TOKEN=123456789:ABCdefGHIjklMNO...
ADMIN_USER_IDS=123456789,987654321

# Database
POSTGRES_DB=frankfurtpass
POSTGRES_USER=botuser
POSTGRES_PASSWORD=secure_password_here

# Admin Panel
ADMIN_USERNAME=admin
ADMIN_PASSWORD=secure_admin_password
```

### Docker Compose Services

```yaml
services:
  db:        # PostgreSQL 15-alpine
  bot:       # Python 3.11 + aiogram
  admin:     # Python 3.11 + FastAPI
```

## Команды управления

```bash
# Запуск
docker-compose up -d

# Перезапуск бота
docker-compose restart bot

# Просмотр логов
docker-compose logs -f bot

# Backup базы
docker-compose exec db pg_dump -U botuser frankfurtpass > backup.sql

# Выполнить SQL
docker exec frankfurtpass_db psql -U botuser -d frankfurtpass -c "SELECT * FROM users;"
```
