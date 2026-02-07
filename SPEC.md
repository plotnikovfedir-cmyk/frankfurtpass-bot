# 📋 Спецификация FrankfurtPass Bot

## Общая информация

| Параметр | Значение |
|----------|----------|
| Название | FrankfurtPass Bot |
| Платформа | Telegram |
| Технологии | Python 3.11, aiogram 3.4, FastAPI, PostgreSQL 15 |
| Развёртывание | Docker Compose |
| Админ-панель | http://localhost:8081 |

## Функциональные требования

### Telegram Bot

#### Команды
| Команда | Описание |
|---------|----------|
| `/start` | Приветствие + главное меню |
| `/help` | Справка по использованию |
| `/search` | Поиск мест по названию |
| `/favorites` | Список избранных мест |

#### Главное меню (16 категорий)
| # | Название | callback_data | Тип |
|---|----------|---------------|-----|
| 1 | 🏛️ Музеи | cat_museums | Подменю (1€/50%/бесплатно) |
| 2 | 🎭 Театры | cat_theatres | Список мест |
| 3 | 🏊 Бассейны | cat_pools | Список мест |
| 4 | 🏋️ Спортзалы | cat_sports | Список мест |
| 5 | 📚 Библиотеки | cat_libraries | Список мест |
| 6 | 🌳 Парки | cat_parks | Список мест |
| 7 | 🛒 Соц. магазины | cat_social_stores | Список мест |
| 8 | 🥫 Продуктовые банки | cat_food_banks | Список мест |
| 9 | 🦁 Зоопарк и сады | cat_zoo | Список мест |
| 10 | 💡 Консультации | cat_consultations | Подменю |
| 11 | 🏠 Жильё и услуги | city_housing | Список мест |
| 12 | 🔒 Только для своих | partners | Партнёры |
| 13 | 🎫 Deutschland Ticket | deutschland_ticket | Информация |
| 14 | 💡 Советы | tips | Информация |
| 15 | 🏆 Квесты | quests | Игровая механика |
| 16 | ⭐ Избранное | favorites_btn | Список |

#### Карточка места
```
📍 [Emoji] [Название]

[Описание]

🎫 *Frankfurt-Pass:*
[Условия скидки]

📍 *Адрес:*
[Адрес]

🕐 *Часы работы:*
[Расписание]

🚇 *Как добраться:*
[Транспорт]

[Кнопки: Карта | Сайт | Избранное | Посещено | Назад]
```

#### Карточка партнёра
```
[Emoji] [Название]

[Описание]

📍 [Адрес]
📱 [Телефон]
📸 @[Instagram]

[Кнопки: Скидки | Назад]
```

#### Карточка предложения
```
[Emoji] [Заголовок]

[Описание]

👥 *Для кого:* [Для кого]
📋 *Как получить:* [Инструкция]

[Кнопки: Получить код | Назад]
```

### Админ-панель

#### Разделы
| Раздел | URL | Описание |
|--------|-----|----------|
| Дашборд | /dashboard | Статистика, графики |
| Категории | /categories | CRUD категорий |
| Настройки | /settings | Тексты и изображения бота |
| Места | /places | CRUD мест |
| Партнёры | /partners | CRUD партнёров и предложений |
| Заявки | /applications | Модерация заявок на партнёрство |
| Отзывы | /reviews | Модерация отзывов |
| Пользователи | /users | Список пользователей |

#### Настройки бота
| Ключ | Описание |
|------|----------|
| main_menu_text | Текст главного меню |
| main_menu_photo | URL картинки главного меню |

## База данных

### Таблицы

#### categories
| Поле | Тип | Описание |
|------|-----|----------|
| id | VARCHAR(50) PK | Идентификатор (cat_theatres) |
| name | VARCHAR(100) | Название |
| display_name | VARCHAR(200) | Отображаемое имя с эмодзи |
| callback_data | VARCHAR(50) | Callback для подкатегорий |
| description | TEXT | Описание в боте |
| order | INTEGER | Порядок сортировки |
| active | BOOLEAN | Активность |

#### places
| Поле | Тип | Описание |
|------|-----|----------|
| id | VARCHAR(50) PK | Идентификатор (stadel) |
| emoji | VARCHAR(10) | Эмодзи |
| name | VARCHAR(200) | Название |
| frankfurt_pass_conditions | TEXT | Условия FrankfurtPass |
| description | TEXT | Описание |
| address | TEXT | Адрес |
| working_hours | TEXT | Часы работы |
| transport | TEXT | Транспорт |
| phone | VARCHAR(50) | Телефон |
| website | VARCHAR(500) | Сайт |
| maps_link | VARCHAR(500) | Google Maps |
| photo_url | VARCHAR(500) | Фото |
| active | BOOLEAN | Активность |

#### partners
| Поле | Тип | Описание |
|------|-----|----------|
| id | VARCHAR(50) PK | Идентификатор |
| name | VARCHAR(200) | Название |
| emoji | VARCHAR(10) | Эмодзи |
| description | TEXT | Описание |
| address | TEXT | Адрес |
| phone | VARCHAR(50) | Телефон |
| instagram | VARCHAR(100) | Instagram |
| website | VARCHAR(500) | Сайт |
| photo_url | VARCHAR(500) | Фото |
| active | BOOLEAN | Активность |

#### partner_offers
| Поле | Тип | Описание |
|------|-----|----------|
| id | VARCHAR(50) | Идентификатор |
| partner_id | VARCHAR(50) FK | Партнёр |
| title | VARCHAR(200) | Заголовок |
| emoji | VARCHAR(10) | Эмодзи |
| description | TEXT | Описание |
| promo_code | VARCHAR(50) | Промокод |
| discount_percent | INTEGER | Процент скидки |
| for_who | VARCHAR(200) | Для кого |
| how_to | TEXT | Как получить |
| is_new | BOOLEAN | Метка "Новое" |
| is_top | BOOLEAN | Топ недели |
| active | BOOLEAN | Активность |

#### bot_settings
| Поле | Тип | Описание |
|------|-----|----------|
| key | VARCHAR(100) PK | Ключ настройки |
| value | TEXT | Значение |
| description | VARCHAR(255) | Описание |
| updated_at | TIMESTAMP | Дата обновления |

#### users
| Поле | Тип | Описание |
|------|-----|----------|
| user_id | BIGINT PK | Telegram ID |
| username | VARCHAR(100) | Username |
| first_name | VARCHAR(100) | Имя |
| last_name | VARCHAR(100) | Фамилия |
| created_at | TIMESTAMP | Регистрация |
| last_activity | TIMESTAMP | Последняя активность |

#### favorites
| Поле | Тип | Описание |
|------|-----|----------|
| user_id | BIGINT FK | Пользователь |
| place_id | VARCHAR(50) FK | Место |
| created_at | TIMESTAMP | Дата добавления |

#### reviews
| Поле | Тип | Описание |
|------|-----|----------|
| id | SERIAL PK | ID |
| user_id | BIGINT FK | Пользователь |
| place_id | VARCHAR(50) FK | Место |
| rating | INTEGER (1-5) | Оценка |
| text | TEXT | Текст отзыва |
| status | VARCHAR(20) | pending/approved/rejected |
| created_at | TIMESTAMP | Дата создания |

## API Endpoints (Admin)

### Аутентификация
```
POST /login
  Form: username, password
  Response: Cookie "authenticated"

GET /logout
  Response: Redirect to /
```

### Категории
```
GET /categories
  Response: HTML список категорий

GET /categories/{id}
  Response: HTML форма редактирования

POST /categories/{id}/update
  Form: name, display_name, description, order, active
  Response: Redirect to /categories
```

### Настройки
```
GET /settings
  Response: HTML список настроек

GET /settings/{key}
  Response: HTML форма редактирования

POST /settings/{key}/update
  Form: value
  Response: Redirect to /settings
```

### Партнёры
```
GET /partners
POST /partners/create
GET /partners/{id}
POST /partners/{id}/update
POST /partners/{id}/delete
GET /partners/{id}/offers/new
POST /partners/{id}/offers/create
GET /partners/{id}/offers/{oid}
POST /partners/{id}/offers/{oid}/update
POST /partners/{id}/offers/{oid}/delete
```

## Конфигурация

### Environment Variables
```bash
# Bot
BOT_TOKEN=           # Telegram Bot Token
ADMIN_USER_IDS=      # ID администраторов (через запятую)

# Database
POSTGRES_DB=frankfurtpass
POSTGRES_USER=botuser
POSTGRES_PASSWORD=   # Пароль БД

# Admin Panel
ADMIN_USERNAME=admin
ADMIN_PASSWORD=      # Пароль админки
```

### Docker Ports
| Service | Internal | External |
|---------|----------|----------|
| db | 5432 | 5433 |
| admin | 8000 | 8081 |
| bot | - | - (polling) |

## Версионность

### v1.0
- Базовые команды (/start, /help, /search, /favorites)
- 12 категорий мест
- Избранное
- Базовая админ-панель

### v1.1
- Партнёры (🔒 Только для своих)
- Промокоды
- Заявки на партнёрство
- Расширенная админ-панель

### v1.2 (текущая)
- 16 категорий меню
- Настройки бота (тексты, изображения)
- Google Maps ссылки
- Улучшенная навигация админки
