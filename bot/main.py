import asyncio
import logging
import os
from datetime import datetime
from urllib.parse import quote
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import asyncpg

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Конфигурация
BOT_TOKEN = os.getenv('BOT_TOKEN')
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'db'),
    'port': int(os.getenv('DB_PORT', 5432)),
    'database': os.getenv('DB_NAME', 'frankfurtpass'),
    'user': os.getenv('DB_USER', 'botuser'),
    'password': os.getenv('DB_PASSWORD', 'changeme123')
}

ADMIN_IDS = [int(x.strip()) for x in os.getenv('ADMIN_USER_IDS', '').split(',') if x.strip()]

# Инициализация
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()
db_pool = None

# Хранение ID сообщений бота для каждого пользователя (список для media_group)
user_last_bot_messages = {}

# FSM States
class SearchState(StatesGroup):
    waiting_for_search = State()

class ReviewState(StatesGroup):
    waiting_for_text = State()
    waiting_for_rating = State()

class FeedbackState(StatesGroup):
    waiting_for_feedback = State()

class PartnerApplicationState(StatesGroup):
    waiting_for_application = State()

# === DATABASE FUNCTIONS ===

async def init_db():
    """Инициализация пула подключений к БД"""
    global db_pool
    try:
        db_pool = await asyncpg.create_pool(**DB_CONFIG, min_size=2, max_size=10)
        logger.info("✓ Пул подключений к БД создан успешно")
    except Exception as e:
        logger.error(f"✗ Ошибка подключения к БД: {e}")
        raise

async def close_db():
    """Закрытие пула подключений"""
    global db_pool
    if db_pool:
        await db_pool.close()
        logger.info("✓ Пул подключений к БД закрыт")

async def save_user(user_id: int, username: str = None, first_name: str = None, 
                   last_name: str = None, language_code: str = 'de'):
    """Сохранение/обновление пользователя"""
    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO users (user_id, username, first_name, last_name, language_code, last_active)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (user_id) DO UPDATE SET
                username = EXCLUDED.username,
                first_name = EXCLUDED.first_name,
                last_name = EXCLUDED.last_name,
                last_active = EXCLUDED.last_active
        """, user_id, username, first_name, last_name, language_code, datetime.now())

async def log_interaction(user_id: int, place_id: str = None, action_type: str = 'view'):
    """Логирование взаимодействия пользователя"""
    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO user_interactions (user_id, place_id, action_type)
            VALUES ($1, $2, $3)
        """, user_id, place_id, action_type)

async def get_categories():
    """Получение всех активных категорий"""
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, display_name, callback_data, description
            FROM categories
            WHERE active = TRUE
            ORDER BY "order"
        """)
        return [dict(row) for row in rows]

async def get_category_description(category_id: str):
    """Получение описания категории по id категории"""
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT description FROM categories WHERE id = $1
        """, category_id)
        if row and row['description']:
            return row['description']
        return "👇 Выберите место:"

async def get_setting(key: str, default: str = None):
    """Получение настройки из базы данных"""
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT value FROM bot_settings WHERE key = $1
        """, key)
        if row and row['value']:
            return row['value']
        return default

async def save_to_history(user_id: int, place_id: str):
    """Сохранение места в историю просмотров"""
    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO user_history (user_id, place_id, viewed_at)
            VALUES ($1, $2, NOW())
            ON CONFLICT (user_id, place_id)
            DO UPDATE SET viewed_at = NOW()
        """, user_id, place_id)

async def get_user_history(user_id: int, limit: int = 10):
    """Получение истории просмотров пользователя"""
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT p.id, p.emoji, p.name, h.viewed_at
            FROM user_history h
            JOIN places p ON h.place_id = p.id
            WHERE h.user_id = $1
            ORDER BY h.viewed_at DESC
            LIMIT $2
        """, user_id, limit)
        return [dict(row) for row in rows]

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Вычисление расстояния между двумя точками по формуле Haversine (в км)"""
    from math import radians, cos, sin, asin, sqrt
    R = 6371  # Радиус Земли в км
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    return 2 * R * asin(sqrt(a))

async def get_nearby_places(lat: float, lon: float, radius_km: float = 3, limit: int = 10):
    """Получение мест рядом с указанной точкой"""
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, emoji, name, latitude, longitude, address
            FROM places
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL AND active = TRUE
        """)

        places_with_distance = []
        for row in rows:
            dist = haversine_distance(lat, lon, float(row['latitude']), float(row['longitude']))
            if dist <= radius_km:
                place = dict(row)
                place['distance'] = dist
                places_with_distance.append(place)

        # Сортируем по расстоянию
        places_with_distance.sort(key=lambda x: x['distance'])
        return places_with_distance[:limit]

async def get_subcategories(category: str):
    """Получение подкатегорий для категории"""
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, display_name, callback_data, category
            FROM subcategories
            WHERE category = $1 AND active = TRUE
            ORDER BY "order"
        """, category)
        return [dict(row) for row in rows]

async def get_places_by_category(category: str):
    """Получение мест по категории (из подкатегорий)"""
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, display_name, callback_data
            FROM subcategories
            WHERE category = $1 AND active = TRUE
            ORDER BY "order"
        """, category)
        return [dict(row) for row in rows]

async def get_place_info(place_id: str):
    """Получение полной информации о месте"""
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT * FROM places WHERE id = $1 AND active = TRUE
        """, place_id)
        return dict(row) if row else None

async def get_place_photos(place_id: str):
    """Получение всех фото места из галереи"""
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT photo_url FROM place_photos
            WHERE place_id = $1
            ORDER BY sort_order
        """, place_id)
        return [row['photo_url'] for row in rows]

async def get_place_category(place_id: str):
    """Получение категории места для навигации назад"""
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT category FROM subcategories WHERE id = $1
        """, place_id)
        return row['category'] if row else None

async def search_places(query: str):
    """Поиск мест по названию"""
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, emoji, name, description
            FROM places
            WHERE active = TRUE
              AND (LOWER(name) LIKE LOWER($1) 
                   OR LOWER(description) LIKE LOWER($1))
            LIMIT 10
        """, f'%{query}%')
        return [dict(row) for row in rows]

async def toggle_favorite(user_id: int, place_id: str):
    """Добавление/удаление из избранного"""
    async with db_pool.acquire() as conn:
        exists = await conn.fetchval("""
            SELECT COUNT(*) FROM favorites
            WHERE user_id = $1 AND place_id = $2
        """, user_id, place_id)
        
        if exists:
            await conn.execute("""
                DELETE FROM favorites WHERE user_id = $1 AND place_id = $2
            """, user_id, place_id)
            return False
        else:
            await conn.execute("""
                INSERT INTO favorites (user_id, place_id)
                VALUES ($1, $2)
            """, user_id, place_id)
            return True

async def get_favorites(user_id: int):
    """Получение избранных мест пользователя"""
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT p.id, p.emoji, p.name, p.description
            FROM favorites f
            JOIN places p ON f.place_id = p.id
            WHERE f.user_id = $1 AND p.active = TRUE
            ORDER BY f.created_at DESC
        """, user_id)
        return [dict(row) for row in rows]

async def is_favorite(user_id: int, place_id: str):
    """Проверка, находится ли место в избранном"""
    async with db_pool.acquire() as conn:
        count = await conn.fetchval("""
            SELECT COUNT(*) FROM favorites
            WHERE user_id = $1 AND place_id = $2
        """, user_id, place_id)
        return count > 0

# === QUEST FUNCTIONS ===

async def mark_place_visited(user_id: int, place_id: str):
    """Отметить место как посещённое"""
    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO user_visits (user_id, place_id)
            VALUES ($1, $2)
            ON CONFLICT (user_id, place_id) DO NOTHING
        """, user_id, place_id)

async def get_user_visits_count(user_id: int):
    """Получить количество посещённых мест"""
    async with db_pool.acquire() as conn:
        return await conn.fetchval("""
            SELECT COUNT(DISTINCT place_id) FROM user_visits WHERE user_id = $1
        """, user_id)

async def get_quest_progress(user_id: int):
    """Получить прогресс по квестам (только подтверждённые посещения)"""
    async with db_pool.acquire() as conn:
        quests = await conn.fetch("SELECT * FROM quests ORDER BY id")
        result = []

        for quest in quests:
            quest = dict(quest)
            # Считаем только ПОДТВЕРЖДЁННЫЕ посещения
            if quest['id'] == 'museums_explorer':
                visited = await conn.fetchval("""
                    SELECT COUNT(DISTINCT uv.place_id) FROM user_visits uv
                    JOIN subcategories s ON uv.place_id = s.id
                    WHERE uv.user_id = $1 AND uv.confirmed = TRUE AND s.category = '1euro'
                """, user_id)
            elif quest['id'] == 'pool_master':
                visited = await conn.fetchval("""
                    SELECT COUNT(DISTINCT uv.place_id) FROM user_visits uv
                    WHERE uv.user_id = $1 AND uv.confirmed = TRUE
                    AND uv.place_id IN ('swimming', 'baeder_panorama', 'baeder_titus', 'baeder_rebstock', 'baeder_hausen')
                """, user_id)
            elif quest['id'] == 'zoo_botanist':
                visited = await conn.fetchval("""
                    SELECT COUNT(DISTINCT uv.place_id) FROM user_visits uv
                    WHERE uv.user_id = $1 AND uv.confirmed = TRUE
                    AND uv.place_id IN ('zoo', 'palmengarten')
                """, user_id)
            elif quest['id'] == 'theater_lover':
                visited = await conn.fetchval("""
                    SELECT COUNT(DISTINCT uv.place_id) FROM user_visits uv
                    JOIN subcategories s ON uv.place_id = s.id
                    WHERE uv.user_id = $1 AND uv.confirmed = TRUE AND s.category = 'theaters'
                """, user_id)
            elif quest['id'] == 'culture_king':
                visited = await conn.fetchval("""
                    SELECT COUNT(DISTINCT place_id) FROM user_visits
                    WHERE user_id = $1 AND confirmed = TRUE
                """, user_id)
            else:
                visited = 0

            quest['visited'] = visited or 0
            quest['completed'] = visited >= quest['required_visits']
            result.append(quest)

        return result

async def check_and_award_achievements(user_id: int):
    """Проверить и наградить за выполненные квесты"""
    progress = await get_quest_progress(user_id)
    new_achievements = []

    async with db_pool.acquire() as conn:
        for quest in progress:
            if quest['completed']:
                # Проверяем, не получено ли уже достижение
                exists = await conn.fetchval("""
                    SELECT COUNT(*) FROM user_achievements
                    WHERE user_id = $1 AND quest_id = $2
                """, user_id, quest['id'])

                if not exists:
                    await conn.execute("""
                        INSERT INTO user_achievements (user_id, quest_id)
                        VALUES ($1, $2)
                    """, user_id, quest['id'])
                    new_achievements.append(quest)

    return new_achievements

# === VISIT CONFIRMATION FUNCTIONS ===

async def confirm_visit(user_id: int, place_id: str):
    """Подтвердить посещение места (ручная отметка)"""
    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO user_visits (user_id, place_id, confirmed, confirmed_at)
            VALUES ($1, $2, TRUE, NOW())
            ON CONFLICT (user_id, place_id) DO UPDATE SET
                confirmed = TRUE,
                confirmed_at = NOW()
        """, user_id, place_id)

async def is_place_visited(user_id: int, place_id: str):
    """Проверить, посещено ли место пользователем"""
    async with db_pool.acquire() as conn:
        count = await conn.fetchval("""
            SELECT COUNT(*) FROM user_visits
            WHERE user_id = $1 AND place_id = $2 AND confirmed = TRUE
        """, user_id, place_id)
        return count > 0

async def get_visited_places(user_id: int):
    """Получить список посещённых мест пользователя"""
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT p.id, p.emoji, p.name, p.description, uv.confirmed_at
            FROM user_visits uv
            JOIN places p ON uv.place_id = p.id
            WHERE uv.user_id = $1 AND uv.confirmed = TRUE AND p.active = TRUE
            ORDER BY uv.confirmed_at DESC
        """, user_id)
        return [dict(row) for row in rows]

# === REVIEW FUNCTIONS ===

async def add_review(user_id: int, place_id: str, text: str, rating: int):
    """Добавить отзыв на модерацию"""
    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO reviews (user_id, place_id, text, rating, status)
            VALUES ($1, $2, $3, $4, 'pending')
        """, user_id, place_id, text, rating)

async def get_approved_reviews(place_id: str, limit: int = 5):
    """Получить одобренные отзывы для места"""
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT r.id, r.text, r.rating, r.created_at, u.first_name, u.username
            FROM reviews r
            JOIN users u ON r.user_id = u.user_id
            WHERE r.place_id = $1 AND r.status = 'approved'
            ORDER BY r.created_at DESC
            LIMIT $2
        """, place_id, limit)
        return [dict(row) for row in rows]

async def get_reviews_count(place_id: str):
    """Получить количество одобренных отзывов"""
    async with db_pool.acquire() as conn:
        return await conn.fetchval("""
            SELECT COUNT(*) FROM reviews
            WHERE place_id = $1 AND status = 'approved'
        """, place_id)

async def get_average_rating(place_id: str):
    """Получить средний рейтинг места"""
    async with db_pool.acquire() as conn:
        return await conn.fetchval("""
            SELECT ROUND(AVG(rating)::numeric, 1) FROM reviews
            WHERE place_id = $1 AND status = 'approved'
        """, place_id)

# === KEYBOARD BUILDERS ===

def build_main_keyboard():
    """Главное меню"""
    buttons = [
        # Быстрые действия
        [
            InlineKeyboardButton(text="🔍 Поиск", callback_data="search"),
            InlineKeyboardButton(text="🕐 Недавние", callback_data="recent_history"),
            InlineKeyboardButton(text="📍 Рядом", callback_data="nearby")
        ],
        # Категории
        [InlineKeyboardButton(text="🏛️ Музеи", callback_data="cat_museums")],
        [InlineKeyboardButton(text="🎭 Театры", callback_data="cat_theatres")],
        [InlineKeyboardButton(text="🏊 Бассейны", callback_data="cat_pools")],
        [InlineKeyboardButton(text="🏋️ Спортзалы", callback_data="cat_sports")],
        [InlineKeyboardButton(text="📚 Библиотеки", callback_data="cat_libraries")],
        [InlineKeyboardButton(text="🌳 Парки", callback_data="cat_parks")],
        [InlineKeyboardButton(text="🛒 Соц. магазины", callback_data="cat_social_stores")],
        [InlineKeyboardButton(text="🥫 Продуктовые банки", callback_data="cat_food_banks")],
        [InlineKeyboardButton(text="🎢 Зоопарк и сады", callback_data="cat_attractions")],
        [InlineKeyboardButton(text="💡 Консультации", callback_data="cat_consultations")],
        [InlineKeyboardButton(text="🏠 Жильё и услуги", callback_data="cat_housing")],
        [InlineKeyboardButton(text="🔒 Только для своих", callback_data="partners")],
        [InlineKeyboardButton(text="🎫 Deutschland Ticket", callback_data="deutschland_ticket")],
        [
            InlineKeyboardButton(text="💡 Советы", callback_data="tips"),
            InlineKeyboardButton(text="🏆 Квесты", callback_data="quests")
        ],
        [
            InlineKeyboardButton(text="⭐ Избранное", callback_data="favorites"),
            InlineKeyboardButton(text="📍 Посещённые", callback_data="my_visits")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

async def build_category_keyboard(category: str):
    """Меню категории с подкатегориями"""
    subcats = await get_subcategories(category)
    buttons = []
    
    for subcat in subcats:
        buttons.append([InlineKeyboardButton(
            text=subcat['display_name'],
            callback_data=subcat['callback_data']
        )])
    
    buttons.append([InlineKeyboardButton(text="« Назад »", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def build_place_keyboard(place_id: str, is_fav: bool = False, maps_link: str = None, back_to: str = "main_menu", is_visited: bool = False):
    """Клавиатура для карточки места"""
    fav_text = "❤️ Убрать из избранного" if is_fav else "⭐ В избранное"
    visit_text = "✅ Посещено" if is_visited else "📍 Я посетил это место"

    buttons = [
        [InlineKeyboardButton(text=fav_text, callback_data=f"fav_{place_id}")]
    ]

    # Кнопка "Я посетил" только если ещё не отмечено
    if not is_visited:
        buttons.append([InlineKeyboardButton(text=visit_text, callback_data=f"visit_{place_id}")])
    else:
        buttons.append([InlineKeyboardButton(text="✅ Место посещено", callback_data="already_visited")])

    # Кнопки для отзывов - каждая на своей строке
    buttons.append([InlineKeyboardButton(text="💬 Отзывы", callback_data=f"reviews_{place_id}")])
    buttons.append([InlineKeyboardButton(text="✏️ Оставить отзыв", callback_data=f"write_review_{place_id}")])

    # Добавляем кнопку карты только если есть ссылка
    if maps_link:
        buttons.append([InlineKeyboardButton(text="🗺️ Открыть на карте", url=maps_link)])

    buttons.append([InlineKeyboardButton(text="« Назад »", callback_data=back_to)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def build_back_keyboard():
    """Простая кнопка назад"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="« В меню »", callback_data="main_menu")]
    ])

async def delete_all_bot_messages(chat_id: int, user_id: int):
    """Удаляет все предыдущие сообщения бота для пользователя"""
    if user_id in user_last_bot_messages:
        for msg_id in user_last_bot_messages[user_id]:
            try:
                await bot.delete_message(chat_id, msg_id)
            except Exception:
                pass
        user_last_bot_messages[user_id] = []

async def safe_delete_and_send(callback: CallbackQuery, text: str, keyboard, parse_mode: str = "Markdown"):
    """Удаляет все старые сообщения и отправляет новое"""
    user_id = callback.from_user.id
    chat_id = callback.message.chat.id

    # Удаляем все предыдущие сообщения бота
    await delete_all_bot_messages(chat_id, user_id)

    # Удаляем текущее сообщение
    try:
        await callback.message.delete()
    except Exception:
        pass

    try:
        sent_msg = await callback.message.answer(text, reply_markup=keyboard, parse_mode=parse_mode)
        user_last_bot_messages[user_id] = [sent_msg.message_id]
    except Exception as e:
        logger.error(f"Ошибка отправки сообщения с Markdown: {e}")
        # Пробуем без Markdown
        try:
            clean_text = text.replace('*', '').replace('_', '').replace('`', '')
            sent_msg = await callback.message.answer(clean_text, reply_markup=keyboard)
            user_last_bot_messages[user_id] = [sent_msg.message_id]
        except Exception as e2:
            logger.error(f"Ошибка отправки сообщения без Markdown: {e2}")

async def delete_previous_bot_message(chat_id: int, user_id: int):
    """Удаляет предыдущие сообщения бота для пользователя"""
    await delete_all_bot_messages(chat_id, user_id)

async def send_and_track(message: Message, text: str, keyboard, parse_mode: str = "Markdown", photo: str = None):
    """Удаляет предыдущие сообщения бота, отправляет новое и сохраняет его ID"""
    user_id = message.from_user.id
    chat_id = message.chat.id

    # Удаляем предыдущие сообщения бота
    await delete_previous_bot_message(chat_id, user_id)

    # Удаляем сообщение пользователя (команду)
    try:
        await message.delete()
    except Exception:
        pass

    # Отправляем новое сообщение
    try:
        if photo:
            sent_msg = await message.answer_photo(photo=photo, caption=text, reply_markup=keyboard, parse_mode=parse_mode)
        else:
            sent_msg = await message.answer(text, reply_markup=keyboard, parse_mode=parse_mode)
        user_last_bot_messages[user_id] = [sent_msg.message_id]
    except Exception:
        pass

# === HANDLERS ===

# Фото для приветствия по умолчанию
DEFAULT_WELCOME_PHOTO = "https://images.unsplash.com/photo-1467269204594-9661b134dd2b?w=800&q=80"
DEFAULT_MENU_TEXT = """🎫 *Frankfurt Pass — город с выгодой*

🎭 12 театров · 🏊 9 бассейнов · 🏛 25+ музеев
Скидки, бонусы и полезные места — в одном боте.

👇 *Выберите раздел:*"""

@router.message(CommandStart())
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    user = message.from_user
    await save_user(user.id, user.username, user.first_name, user.last_name)

    # Получаем текст и фото из настроек
    menu_text = await get_setting('main_menu_text', DEFAULT_MENU_TEXT)
    welcome_photo = await get_setting('main_menu_photo', DEFAULT_WELCOME_PHOTO)

    welcome_text = f"👋 Привет, *{user.first_name}*!\n\n{menu_text}"

    await send_and_track(message, welcome_text, build_main_keyboard(), photo=welcome_photo)

@router.message(Command("help"))
async def cmd_help(message: Message):
    """Помощь"""
    help_text = (
        "📖 *Как пользоваться ботом:*\n\n"
        "1. Выберите интересующую категорию\n"
        "2. Изучите информацию о местах\n"
        "3. Добавляйте места в ⭐ Избранное\n"
        "4. Используйте 🔍 Поиск для быстрого доступа\n\n"
        "📱 *Команды:*\n"
        "/start - Главное меню\n"
        "/help - Эта справка\n"
        "/favorites - Избранные места\n"
        "/search - Поиск\n"
        "/feedback - Обратная связь\n\n"
        "🎫 *Как получить Frankfurt-Pass:*\n\n"
        "📍 *Где подать заявку:*\n"
        "• Онлайн: frankfurtpass.de\n"
        "• В Sozialrathaus вашего района\n\n"
        "📋 *Необходимые документы:*\n"
        "• Удостоверение личности\n"
        "• Справка о доходах или\n"
        "  подтверждение получения пособия\n"
        "• Meldebescheinigung (регистрация)\n\n"
        "💰 *Лимиты дохода (2026):*\n"
        "• 1 чел: 1.381 €/мес\n"
        "• 2 чел: 1.887 €/мес\n"
        "• 3 чел: 2.393 €/мес\n"
        "• +506 € за каждого члена семьи\n\n"
        "❓ Вопросы? Напишите /feedback"
    )

    buttons = [
        [InlineKeyboardButton(text="📝 Подать заявку онлайн", url="https://www.frankfurtpass.de")],
        [InlineKeyboardButton(text="« В меню »", callback_data="main_menu")]
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await send_and_track(message, help_text, keyboard)

@router.message(Command("testadmin"))
async def cmd_test_admin(message: Message):
    """Тест отправки сообщений админам (только для админов)"""
    user_id = message.from_user.id

    if user_id not in ADMIN_IDS:
        await message.answer("⛔ Эта команда доступна только администраторам.")
        return

    logger.info(f"🧪 Тест уведомлений для админа {user_id}")

    test_text = (
        f"🧪 ТЕСТ УВЕДОМЛЕНИЙ\n\n"
        f"Если вы видите это сообщение, значит уведомления работают!\n\n"
        f"Ваш ID: {user_id}\n"
        f"Время: {datetime.now().strftime('%H:%M:%S')}"
    )

    success_count = 0
    for admin_id in ADMIN_IDS:
        try:
            result = await bot.send_message(admin_id, test_text)
            logger.info(f"✅ Тест отправлен админу {admin_id}, message_id={result.message_id}")
            success_count += 1
        except Exception as e:
            logger.error(f"❌ Ошибка отправки тестового сообщения админу {admin_id}: {e}")

    await message.answer(f"✅ Тестовое сообщение отправлено {success_count}/{len(ADMIN_IDS)} админам.\n\nПроверьте, получили ли вы его.")

@router.message(Command("feedback"))
async def cmd_feedback(message: Message, state: FSMContext):
    """Начать отправку отзыва"""
    await state.set_state(FeedbackState.waiting_for_feedback)

    text = (
        "📝 *Обратная связь*\n\n"
        "Напишите ваш вопрос, предложение или сообщите о проблеме.\n\n"
        "Ваше сообщение будет отправлено администраторам бота."
    )

    buttons = [[InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_feedback")]]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await send_and_track(message, text, keyboard)

@router.message(FeedbackState.waiting_for_feedback)
async def process_feedback(message: Message, state: FSMContext):
    """Обработка обратной связи"""
    feedback_text = message.text.strip()
    user = message.from_user
    user_id = message.from_user.id
    chat_id = message.chat.id

    # Удаляем сообщение пользователя
    try:
        await message.delete()
    except Exception:
        pass

    # Удаляем предыдущее сообщение бота
    await delete_previous_bot_message(chat_id, user_id)

    if len(feedback_text) < 5:
        sent = await message.answer("❌ Сообщение слишком короткое. Напишите минимум 5 символов.")
        user_last_bot_messages[user_id] = [sent.message_id]
        return

    # Сохраняем фидбек в базу
    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO feedback (user_id, username, first_name, text)
            VALUES ($1, $2, $3, $4)
        """, user.id, user.username, user.first_name, feedback_text)

    # Отправляем уведомление админам (без Markdown чтобы избежать ошибок парсинга)
    admin_text = (
        f"📬 Новое сообщение\n\n"
        f"👤 От: {user.first_name or ''} (@{user.username or 'без username'})\n"
        f"🆔 ID: {user.id}\n\n"
        f"💬 Сообщение:\n{feedback_text}"
    )

    logger.info(f"📬 Отправка уведомления {len(ADMIN_IDS)} админам: {ADMIN_IDS}")
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(admin_id, admin_text)
            logger.info(f"✅ Уведомление отправлено админу {admin_id}")
        except Exception as e:
            logger.error(f"❌ Ошибка отправки админу {admin_id}: {e}")

    await state.clear()

    text = (
        "✅ *Спасибо за обратную связь!*\n\n"
        "Ваше сообщение отправлено администраторам.\n"
        "Мы постараемся ответить как можно скорее."
    )

    sent = await message.answer(text, reply_markup=build_back_keyboard(), parse_mode="Markdown")
    user_last_bot_messages[user_id] = [sent.message_id]

@router.callback_query(F.data == "cancel_feedback")
async def cancel_feedback(callback: CallbackQuery, state: FSMContext):
    """Отмена обратной связи"""
    await state.clear()
    await callback.answer("Отменено")
    await safe_delete_and_send(callback, "🏠 *Главное меню*\n\nВыберите интересующий раздел:", build_main_keyboard())

@router.callback_query(F.data == "feedback")
async def start_feedback_callback(callback: CallbackQuery, state: FSMContext):
    """Начать обратную связь через callback"""
    await state.set_state(FeedbackState.waiting_for_feedback)

    text = (
        "📝 *Обратная связь*\n\n"
        "Напишите ваш вопрос, предложение или сообщите о проблеме.\n\n"
        "Ваше сообщение будет отправлено администраторам бота."
    )

    buttons = [[InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_feedback")]]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await safe_delete_and_send(callback, text, keyboard)
    await callback.answer()

@router.callback_query(F.data == "partner_apply")
async def start_partner_application(callback: CallbackQuery, state: FSMContext):
    """Начать заявку на партнёрство"""
    await state.set_state(PartnerApplicationState.waiting_for_application)

    text = (
        "🤝 *Заявка на партнёрство*\n\n"
        "Напишите одним сообщением:\n\n"
        "• Название вашего бизнеса\n"
        "• Категория (кафе, салон, магазин...)\n"
        "• Какую скидку или бонус предлагаете\n"
        "• Контакт для связи (телефон, инстаграм)\n\n"
        "_Мы свяжемся с вами в течение 24 часов_"
    )

    buttons = [[InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_partner_apply")]]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await safe_delete_and_send(callback, text, keyboard)
    await callback.answer()

@router.message(PartnerApplicationState.waiting_for_application)
async def process_partner_application(message: Message, state: FSMContext):
    """Обработка заявки на партнёрство"""
    application_text = message.text.strip()
    user = message.from_user
    user_id = message.from_user.id
    chat_id = message.chat.id

    # Удаляем сообщение пользователя
    try:
        await message.delete()
    except Exception:
        pass

    # Удаляем предыдущее сообщение бота
    await delete_previous_bot_message(chat_id, user_id)

    if len(application_text) < 10:
        sent = await message.answer("❌ Сообщение слишком короткое. Напишите минимум 10 символов с информацией о вашем бизнесе.")
        user_last_bot_messages[user_id] = [sent.message_id]
        return

    # Сохраняем заявку в базу
    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO partner_applications (user_id, username, first_name, offer_description, contact_info)
            VALUES ($1, $2, $3, $4, $5)
        """, user.id, user.username, user.first_name, application_text, f"@{user.username}" if user.username else str(user.id))

    await state.clear()

    # Отправляем уведомление админам
    admin_text = (
        f"🤝 Новая заявка на партнёрство\n\n"
        f"👤 От: {user.first_name or ''} (@{user.username or 'без username'})\n"
        f"🆔 ID: {user.id}\n\n"
        f"📝 Заявка:\n{application_text}"
    )

    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(admin_id, admin_text)
        except Exception as e:
            logger.error(f"Ошибка отправки уведомления админу {admin_id}: {e}")

    # Подтверждение пользователю
    text = (
        "✅ *Заявка отправлена!*\n\n"
        "Спасибо за интерес к партнёрству.\n"
        "Мы рассмотрим вашу заявку и свяжемся с вами в течение 24 часов.\n\n"
        "_Размещение для партнёров — бесплатно_"
    )

    buttons = [[InlineKeyboardButton(text="« В меню »", callback_data="main_menu")]]
    sent = await message.answer(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons), parse_mode="Markdown")
    user_last_bot_messages[user_id] = [sent.message_id]

@router.callback_query(F.data == "cancel_partner_apply")
async def cancel_partner_application(callback: CallbackQuery, state: FSMContext):
    """Отмена заявки на партнёрство"""
    await state.clear()
    await callback.answer("Отменено")
    await safe_delete_and_send(callback, "🔒 *Только для своих*\n\nЭксклюзивные предложения от партнёров бота.", InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏪 Наши партнёры", callback_data="partners_list")],
        [InlineKeyboardButton(text="🎁 Активные скидки", callback_data="partners_offers")],
        [InlineKeyboardButton(text="🤝 Стать партнёром", callback_data="partners_join")],
        [InlineKeyboardButton(text="« Назад »", callback_data="main_menu")]
    ]))

@router.callback_query(F.data == "main_menu")
async def show_main_menu(callback: CallbackQuery):
    """Показать главное меню"""
    menu_text = await get_setting('main_menu_text', DEFAULT_MENU_TEXT)
    await safe_delete_and_send(callback, menu_text, build_main_keyboard())
    await callback.answer()

@router.callback_query(F.data == "tips")
async def show_tips(callback: CallbackQuery):
    """Показать полезные советы"""
    tips_info = await get_place_info('tips')
    if tips_info and tips_info.get('full_text'):
        await safe_delete_and_send(callback, tips_info['full_text'], build_back_keyboard(), parse_mode="HTML")
    else:
        await safe_delete_and_send(callback, "💡 Информация временно недоступна", build_back_keyboard())
    await callback.answer()

@router.callback_query(F.data == "quests")
async def show_quests(callback: CallbackQuery):
    """Показать прогресс квестов с посещёнными местами"""
    user_id = callback.from_user.id
    progress = await get_quest_progress(user_id)
    visited_places = await get_visited_places(user_id)

    text = "🏆 *Ваши квесты*\n\n"

    # Показываем посещённые места
    if visited_places:
        text += f"❤️ *Посещено мест:* {len(visited_places)}\n\n"
        # Показываем последние 5 посещённых мест
        recent = visited_places[:5]
        for place in recent:
            text += f"  ❤️ {place['name']}\n"
        if len(visited_places) > 5:
            text += f"  _...и ещё {len(visited_places) - 5}_\n"
        text += "\n"
    else:
        text += "📍 _Вы ещё не посетили ни одного места_\n\n"

    text += "━━━━━━━━━━━━━━━━━━━━\n\n"

    for quest in progress:
        if quest['completed']:
            status = "✅ Выполнено!"
        else:
            # Прогресс-бар с галочками
            filled = quest['visited']
            total = quest['required_visits']
            bar = "✅" * filled + "⬜" * (total - filled)
            status = f"{bar}  {filled}/{total}"

        text += f"{quest['emoji']} *{quest['name']}*\n"
        text += f"     {status}\n"
        text += f"     _{quest['description']}_\n\n"

    text += "━━━━━━━━━━━━━━━━━━━━\n"
    text += "💡 _Нажмите «📍 Я посетил» в карточке места!_"

    await safe_delete_and_send(callback, text, build_back_keyboard())
    await callback.answer()

@router.callback_query(F.data == "deutschland_ticket")
async def show_deutschland_ticket(callback: CallbackQuery):
    """Информация о Deutschland Ticket с Frankfurt Pass"""
    text = (
        "🎫 *Deutschland Ticket с Frankfurt Pass*\n\n"
        "💰 *Цены с Frankfurt-Pass mobil (2026):*\n\n"
        "🚇 *Deutschland Ticket (Abo):* 31,50 €/мес\n"
        "_(вместо 63 €/мес — экономия 50%!)_\n\n"
        "🎓 *Schülerticket Hessen:* 13,50 €/мес\n"
        "👴 *Seniorenticket Hessen:* 13,50 €/мес\n\n"
        "📋 *Как получить:*\n"
        "1️⃣ Получите Frankfurt-Pass в Sozialrathaus\n"
        "2️⃣ Запросите Frankfurt-Pass *mobil*\n"
        "3️⃣ Оформите билет на meine.vgf-ffm.de\n\n"
        "📍 *Где оформить:*\n"
        "• Онлайн: frankfurtpass.de\n"
        "• В вашем Sozialrathaus\n\n"
        "⚠️ _Frankfurt-Pass mobil выдаётся отдельно!_"
    )

    buttons = [
        [InlineKeyboardButton(text="🌐 VGF - Оформить билет", url="https://meine.vgf-ffm.de")],
        [InlineKeyboardButton(text="📝 Подать заявку", url="https://www.frankfurtpass.de")],
        [InlineKeyboardButton(text="« В меню »", callback_data="main_menu")]
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    # Фото проездного
    photo_url = "https://images.unsplash.com/photo-1544620347-c4fd4a3d5957?w=800&q=80"
    user_id = callback.from_user.id
    try:
        await callback.message.delete()
        sent_msg = await callback.message.answer_photo(
            photo=photo_url,
            caption=text,
            reply_markup=keyboard,
            parse_mode="Markdown"
        )
        user_last_bot_messages[user_id] = [sent_msg.message_id]
    except Exception:
        await safe_delete_and_send(callback, text, keyboard)
    await callback.answer()

# === ПАРТНЁРСКИЙ РАЗДЕЛ ===

# Данные партнёров (можно позже перенести в БД)
PARTNERS_DATA = {
    'woof_tattoo': {
        'name': 'Woof Tattoo & Custom Art Studio Frankfurt',
        'short_name': 'Woof Tattoo',
        'emoji': '🎨',
        'rating': '4.9',
        'category': 'Tattoo shop',
        'status': 'Открыто',
        'address': 'Brückenstraße 54, 60594 Frankfurt am Main, Hessen, Германия',
        'phone': '+49 69 30076498',
        'website': 'wooftattoo.com',
        'instagram': 'woof_tattoo',
        'maps_link': 'https://maps.app.goo.gl/woof_tattoo_frankfurt',
        'description': 'Уютная тату-студия с художественной атмосферой и разными стилями: fine-line, микро-реализм, lettering, traditional и др.',
        'team': 'Международный коллектив мастеров, говорящих на нескольких языках и создающих уникальные дизайны.',
        'working_hours': 'Пн-Сб 11:00-20:00',
        'photo': 'https://images.unsplash.com/photo-1598371839696-5c5bb00bdc28?w=800&q=80',
        'offers': [
            {
                'id': 'woof_first_tattoo',
                'title': '−20% на первое тату',
                'emoji': '🔥',
                'description': 'Скидка 20% на первую татуировку',
                'for_who': 'Новым клиентам',
                'how_to': 'Нажми «Получить код» и покажи при записи/в студии',
                'code': 'WOOF20FIRST',
                'badge': '🔥 Хит'
            },
            {
                'id': 'woof_birthday',
                'title': '−20% в день рождения',
                'emoji': '🎉',
                'description': 'Скидка 20% на любое тату или услугу в твой день рождения',
                'for_who': 'Именинникам',
                'how_to': 'Нажми «Получить код», укажи дату рождения, покажи на месте',
                'code': 'WOOFBDAY20',
                'badge': '🎉 Личное'
            },
            {
                'id': 'woof_piercing',
                'title': '−30% на первый пирсинг',
                'emoji': '💎',
                'description': 'Скидка 30% на первую процедуру пирсинга',
                'for_who': 'Новым клиентам',
                'how_to': 'Нажми «Получить код» и предъяви в салоне',
                'code': 'WOOF30PIERCE',
                'badge': '💎 Топ недели'
            }
        ]
    }
}

@router.callback_query(F.data == "partners")
async def show_partners(callback: CallbackQuery):
    """Раздел партнёров - Только для своих"""
    text = (
        "🔒 *Эксклюзив для пользователей Frankfurt Pass*\n\n"
        "🎁 5 партнёров · 💸 скидки до −30% · обновляется регулярно\n\n"
        "Здесь собраны специальные предложения от проверенных партнёров — "
        "только для нашего комьюнити!\n\n"
        "👇 Выберите раздел:"
    )

    buttons = [
        [InlineKeyboardButton(text="🏪 Наши партнёры", callback_data="partners_list")],
        [InlineKeyboardButton(text="🎁 Активные скидки", callback_data="partners_offers")],
        [InlineKeyboardButton(text="🆕 Новые предложения", callback_data="partners_new")],
        [InlineKeyboardButton(text="⭐ Топ недели", callback_data="partners_top")],
        [InlineKeyboardButton(text="❓ Как получить скидку", callback_data="partners_howto")],
        [InlineKeyboardButton(text="🤝 Стать партнёром", callback_data="partners_join")],
        [InlineKeyboardButton(text="« Назад »", callback_data="main_menu")]
    ]

    await safe_delete_and_send(callback, text, InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data == "partners_list")
async def show_partners_list(callback: CallbackQuery):
    """Список партнёров"""
    text = (
        "🏪 *Наши партнёры*\n\n"
        "Проверенные места с эксклюзивными скидками:\n\n"
    )

    # Добавляем краткое описание каждого партнёра
    for partner_id, partner in PARTNERS_DATA.items():
        text += (
            f"{partner['emoji']} *{partner.get('short_name', partner['name'])}*\n"
            f"   ⭐ {partner['rating']} · {partner['category']}\n"
            f"   🎁 {len(partner['offers'])} скидок доступно\n\n"
        )

    buttons = []
    for partner_id, partner in PARTNERS_DATA.items():
        buttons.append([InlineKeyboardButton(
            text=f"{partner['emoji']} {partner.get('short_name', partner['name'])} →",
            callback_data=f"partner_{partner_id}"
        )])

    buttons.append([InlineKeyboardButton(text="« Назад »", callback_data="partners")])

    await safe_delete_and_send(callback, text, InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data.startswith("partner_") & ~F.data.startswith("partner_offers_") & (F.data != "partner_apply"))
async def show_partner_card(callback: CallbackQuery):
    """Карточка партнёра"""
    partner_id = callback.data.replace("partner_", "")
    partner = PARTNERS_DATA.get(partner_id)

    if not partner:
        await callback.answer("Партнёр не найден", show_alert=True)
        return

    # Формируем карточку партнёра
    status = partner.get('status', 'Открыто')
    instagram_safe = partner['instagram'].replace('_', '\\_')
    text = (
        f"{partner['emoji']} *{partner['name']}*\n"
        f"⭐ {partner['rating']} · {partner['category']} · {status}\n\n"
        f"💡 *Что это:*\n{partner['description']}\n\n"
        f"🎨 *Команда:*\n{partner['team']}\n\n"
        f"📍 *Адрес:*\n{partner['address']}\n\n"
        f"📞 *Телефон:* {partner['phone']}\n"
        f"🕒 *Часы работы:* {partner.get('working_hours', 'Уточняйте')}\n\n"
        f"🌐 *Сайт:* {partner['website']}\n"
        f"📸 *Instagram:* @{instagram_safe}\n\n"
        f"🎁 *Эксклюзивные скидки:* {len(partner['offers'])} предложения"
    )

    buttons = [
        [InlineKeyboardButton(text="🎁 Смотреть все скидки", callback_data=f"partner_offers_{partner_id}")],
    ]

    # Добавляем кнопки скидок
    for offer in partner['offers'][:3]:
        buttons.append([InlineKeyboardButton(
            text=f"{offer['emoji']} {offer['title']}",
            callback_data=f"offer:{partner_id}:{offer['id']}"
        )])

    buttons.append([InlineKeyboardButton(text="🌐 Открыть сайт", url=f"https://{partner['website']}")])
    buttons.append([InlineKeyboardButton(text="📸 Instagram", url=f"https://instagram.com/{partner['instagram']}")])

    # Кнопка "Поделиться" для партнёра
    share_text = (
        f"{partner['emoji']} {partner['name']}\n"
        f"⭐ {partner['rating']} · {partner['category']}\n\n"
        f"💡 {partner['description']}\n\n"
        f"🎨 Команда: {partner['team']}\n\n"
        f"📍 {partner['address']}\n"
        f"📞 {partner['phone']}\n"
        f"🕒 {partner.get('working_hours', 'Уточняйте')}\n\n"
        f"🌐 {partner['website']}\n"
        f"📸 @{partner['instagram']}\n\n"
        f"🎁 {len(partner['offers'])} эксклюзивных скидок!\n\n"
        f"👉 @FrankfurtPassBot"
    )
    share_url = f"https://t.me/share/url?text={quote(share_text)}"
    buttons.append([InlineKeyboardButton(text="📤 Поделиться", url=share_url)])

    buttons.append([InlineKeyboardButton(text="« Назад »", callback_data="partners_list")])

    user_id = callback.from_user.id
    try:
        await delete_all_bot_messages(callback.message.chat.id, user_id)
        try:
            await callback.message.delete()
        except Exception:
            pass
        sent_msg = await callback.message.answer_photo(
            photo=partner['photo'],
            caption=text,
            reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
            parse_mode="Markdown"
        )
        user_last_bot_messages[user_id] = [sent_msg.message_id]
    except Exception as e:
        logger.error(f"Ошибка отправки карточки партнёра: {e}")
        # Пробуем отправить без фото
        try:
            sent_msg = await callback.message.answer(
                text,
                reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
                parse_mode="Markdown"
            )
            user_last_bot_messages[user_id] = [sent_msg.message_id]
        except Exception as e2:
            logger.error(f"Ошибка отправки текста: {e2}")
            # Без Markdown
            await callback.message.answer(
                text.replace('*', '').replace('_', ''),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
            )
    await callback.answer()

@router.callback_query(F.data.startswith("partner_offers_"))
async def show_partner_offers(callback: CallbackQuery):
    """Скидки конкретного партнёра"""
    partner_id = callback.data.replace("partner_offers_", "")
    partner = PARTNERS_DATA.get(partner_id)

    if not partner:
        await callback.answer("Партнёр не найден", show_alert=True)
        return

    text = f"🎁 *Скидки от {partner['name']}*\n\n"

    buttons = []
    for offer in partner['offers']:
        badge = offer.get('badge', '')
        buttons.append([InlineKeyboardButton(
            text=f"{badge} {offer['title']}",
            callback_data=f"offer:{partner_id}:{offer['id']}"
        )])

    buttons.append([InlineKeyboardButton(text="« К партнёру »", callback_data=f"partner_{partner_id}")])
    buttons.append([InlineKeyboardButton(text="« В меню партнёров »", callback_data="partners")])

    await safe_delete_and_send(callback, text, InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data.startswith("offer:"))
async def show_offer_details(callback: CallbackQuery):
    """Детали конкретной скидки"""
    parts = callback.data.split(":")
    if len(parts) < 3:
        await callback.answer("Ошибка", show_alert=True)
        return

    partner_id = parts[1]
    offer_id = parts[2]
    partner = PARTNERS_DATA.get(partner_id)

    if not partner:
        await callback.answer("Партнёр не найден", show_alert=True)
        return

    offer = None
    for o in partner['offers']:
        if o['id'] == offer_id:
            offer = o
            break

    if not offer:
        await callback.answer("Скидка не найдена", show_alert=True)
        return

    how_to = offer.get('how_to', 'Покажите код при записи или в студии')

    text = (
        f"{offer.get('emoji', '🎁')} *{offer['title']}*\n\n"
        f"🏪 *Партнёр:* {partner.get('short_name', partner['name'])}\n"
        f"📍 {partner['address']}\n\n"
        f"📌 *Что даём:* {offer['description']}\n"
        f"👤 *Для кого:* {offer['for_who']}\n"
        f"👉 *Как получить:* {how_to}\n\n"
        f"🎟 *ВАШ ПРОМОКОД:*\n\n"
        f"   `{offer['code']}`\n\n"
        f"☝️ _Нажмите на код чтобы скопировать_\n\n"
        f"📞 *Телефон:* {partner['phone']}\n"
        f"🕒 *Часы работы:* {partner.get('working_hours', 'Уточняйте')}"
    )

    # Кнопка "Поделиться" для скидки
    share_text = (
        f"{offer.get('emoji', '🎁')} {offer['title']}\n\n"
        f"🏪 {partner.get('short_name', partner['name'])}\n"
        f"📍 {partner['address']}\n\n"
        f"📌 {offer['description']}\n"
        f"👤 Для кого: {offer['for_who']}\n"
        f"👉 Как получить: {how_to}\n\n"
        f"📞 {partner['phone']}\n"
        f"🕒 {partner.get('working_hours', 'Уточняйте')}\n\n"
        f"👉 @FrankfurtPassBot"
    )
    share_url = f"https://t.me/share/url?text={quote(share_text)}"

    buttons = [
        [InlineKeyboardButton(text="🌐 Открыть сайт", url=f"https://{partner['website']}")],
        [InlineKeyboardButton(text="📸 Instagram", url=f"https://instagram.com/{partner['instagram']}")],
        [InlineKeyboardButton(text="📤 Поделиться", url=share_url)],
        [InlineKeyboardButton(text=f"« К {partner.get('short_name', 'партнёру')}", callback_data=f"partner_{partner_id}")],
        [InlineKeyboardButton(text="« В меню »", callback_data="partners")]
    ]

    await safe_delete_and_send(callback, text, InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data == "partners_offers")
async def show_all_offers(callback: CallbackQuery):
    """Все активные скидки"""
    text = (
        "🎁 *Активные скидки*\n\n"
        "Все доступные предложения от наших партнёров:\n"
    )

    buttons = []
    for partner_id, partner in PARTNERS_DATA.items():
        short_name = partner.get('short_name', partner['name'][:12])
        for offer in partner['offers']:
            badge = offer.get('emoji', '🎁')
            buttons.append([InlineKeyboardButton(
                text=f"{badge} {offer['title']}",
                callback_data=f"offer:{partner_id}:{offer['id']}"
            )])

    buttons.append([InlineKeyboardButton(text="« Назад »", callback_data="partners")])

    await safe_delete_and_send(callback, text, InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data == "partners_new")
async def show_new_offers(callback: CallbackQuery):
    """Новые предложения"""
    text = (
        "🆕 *Новые предложения*\n\n"
        "Свежие скидки от партнёров:\n\n"
        "🔹 *Woof Tattoo* — 3 новых предложения!\n"
        "   −20% на тату, −20% в ДР, −30% на пирсинг\n\n"
        "_Скоро: акции от новых партнёров_"
    )

    buttons = [
        [InlineKeyboardButton(text="🎨 Смотреть Woof Tattoo", callback_data="partner_woof_tattoo")],
        [InlineKeyboardButton(text="« Назад »", callback_data="partners")]
    ]

    await safe_delete_and_send(callback, text, InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data == "partners_top")
async def show_top_offers(callback: CallbackQuery):
    """Топ недели"""
    text = (
        "⭐ *Топ недели*\n\n"
        "Лучшие предложения, выбранные редакцией:\n\n"
        "🏆 *−30% на первый пирсинг*\n"
        "   Woof Tattoo — лучшее предложение недели\n\n"
        "🥈 *−20% на первое тату*\n"
        "   Woof Tattoo — быстрый старт\n\n"
        "🥉 *−20% в день рождения*\n"
        "   Woof Tattoo — персональная выгода"
    )

    buttons = [
        [InlineKeyboardButton(text="💎 −30% пирсинг", callback_data="offer_woof_tattoo_woof_piercing")],
        [InlineKeyboardButton(text="🔥 −20% тату", callback_data="offer_woof_tattoo_woof_first_tattoo")],
        [InlineKeyboardButton(text="🎉 −20% в ДР", callback_data="offer_woof_tattoo_woof_birthday")],
        [InlineKeyboardButton(text="« Назад »", callback_data="partners")]
    ]

    await safe_delete_and_send(callback, text, InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data == "partners_howto")
async def show_howto(callback: CallbackQuery):
    """Как получить скидку"""
    text = (
        "❓ *Как получить скидку*\n\n"
        "Всё очень просто:\n\n"
        "1️⃣ Откройте понравившееся предложение\n\n"
        "2️⃣ Скопируйте промокод\n"
        "   _(нажмите на код в сообщении)_\n\n"
        "3️⃣ Покажите код при записи или визите\n\n"
        "4️⃣ Получите скидку! 🎉\n\n"
        "━━━━━━━━━━━━━━━━\n\n"
        "💡 *Важно:*\n"
        "• Скидки действуют для пользователей бота\n"
        "• Некоторые акции ограничены по времени\n"
        "• При вопросах — пишите партнёру напрямую"
    )

    buttons = [
        [InlineKeyboardButton(text="🎁 Смотреть скидки", callback_data="partners_offers")],
        [InlineKeyboardButton(text="« Назад »", callback_data="partners")]
    ]

    await safe_delete_and_send(callback, text, InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data == "partners_join")
async def show_join_partner(callback: CallbackQuery):
    """Стать партнёром"""
    text = (
        "🤝 *Стать партнёром*\n\n"
        "Хотите разместить своё предложение в боте?\n\n"
        "Отправьте нам информацию:\n\n"
        "📌 *Название* вашего бизнеса\n"
        "📌 *Категория* (кафе, салон, магазин...)\n"
        "📌 *Что даёте* (скидка/бонус)\n"
        "📌 *Контакт* (телефон / инста / сайт)\n\n"
        "Нажмите кнопку ниже и напишите нам!\n\n"
        "_Размещение для партнёров — бесплатно_"
    )

    buttons = [
        [InlineKeyboardButton(text="✉️ Написать нам", callback_data="partner_apply")],
        [InlineKeyboardButton(text="« Назад »", callback_data="partners")]
    ]

    await safe_delete_and_send(callback, text, InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data.startswith("cat_"))
async def show_category(callback: CallbackQuery):
    """Показать подкатегории или места"""
    # Категории с подменю
    submenu_categories = {
        'cat_museums': 'submenu',
        'cat_consultations': 'submenu'
    }

    # Категории где сразу показываем места
    direct_categories = {
        'cat_theatres': 'theaters',
        'cat_pools': 'pools',
        'cat_sports': 'sports',
        'cat_libraries': 'libraries',
        'cat_social_stores': 'clothes',
        'cat_food_banks': 'food_banks',
        'cat_attractions': 'attractions',
        'cat_parks': 'parks',
        'cat_housing': 'city_housing'
    }

    if callback.data in submenu_categories:
        if callback.data == 'cat_museums':
            # Кнопки типов скидок
            buttons = [
                [InlineKeyboardButton(text="💰 Вход за 1 €", callback_data="subcat_1euro")],
                [InlineKeyboardButton(text="🎫 Скидка 50%", callback_data="subcat_50percent")],
                [InlineKeyboardButton(text="🆓 Бесплатный вход", callback_data="subcat_free")],
            ]

            # Захардкоженный список всех музеев
            all_museums = [
                # 1 Euro
                {'display_name': '🎨 Städel Museum', 'callback_data': 'item_stadel'},
                {'display_name': '🖼️ Schirn Kunsthalle', 'callback_data': 'item_schirn'},
                {'display_name': '🦖 Senckenberg Museum', 'callback_data': 'item_senckenberg'},
                {'display_name': '🗿 Liebieghaus', 'callback_data': 'item_liebieghaus'},
                {'display_name': '💰 Geldmuseum', 'callback_data': 'item_geldmuseum'},
                # 50%
                {'display_name': '📡 Museum für Kommunikation', 'callback_data': 'item_kommunikation'},
                {'display_name': '🔬 Explora Museum', 'callback_data': 'item_explora'},
                {'display_name': '🎬 Deutsches Filmmuseum', 'callback_data': 'item_filmmuseum'},
                # Free
                {'display_name': '🕍 Museum Judengasse', 'callback_data': 'item_judengasse'},
                {'display_name': '📜 Stoltze Museum', 'callback_data': 'item_stoltze'},
                {'display_name': '🏛️ Portikus', 'callback_data': 'item_portikus'},
                {'display_name': '🎭 Frankfurter Kunstverein', 'callback_data': 'item_kunstverein'},
            ]

            # Добавляем кнопки всех музеев
            for place in all_museums:
                buttons.append([InlineKeyboardButton(
                    text=place['display_name'],
                    callback_data=place['callback_data']
                )])

            buttons.append([InlineKeyboardButton(text="« Назад »", callback_data="main_menu")])
            text = (
                "🏛 *Культура без переплат* 🎨\n\n"
                "🏛 25 музеев · 💰 вход от 1 € · 🎟 скидки до 50%\n\n"
                "👇 Выберите тип скидки или музей:"
            )
            await safe_delete_and_send(callback, text, InlineKeyboardMarkup(inline_keyboard=buttons))
        elif callback.data == 'cat_consultations':
            buttons = [
                [InlineKeyboardButton(text="👨‍⚖️ Юридическая помощь", callback_data="subcat_legal")],
                [InlineKeyboardButton(text="❤️ Психологическая помощь", callback_data="subcat_psychological")],
                [InlineKeyboardButton(text="🌍 Для мигрантов и семей", callback_data="subcat_migrant")],
                [InlineKeyboardButton(text="« Назад »", callback_data="main_menu")]
            ]
            text = (
                "💡 *Полезная информация и помощь* 🧠\n\n"
                "💡 10+ сервисов · консультации · советы\n\n"
                "👇 Выберите тип:"
            )
            await safe_delete_and_send(callback, text, InlineKeyboardMarkup(inline_keyboard=buttons))
    elif callback.data in direct_categories:
        category = direct_categories[callback.data]
        places = await get_places_by_category(category)

        if places:
            buttons = []
            for place in places:
                buttons.append([InlineKeyboardButton(
                    text=place['display_name'],
                    callback_data=place['callback_data']
                )])
            buttons.append([InlineKeyboardButton(text="« Назад »", callback_data="main_menu")])
            # Получаем описание из БД
            text = await get_category_description(callback.data)
            await safe_delete_and_send(callback, text, InlineKeyboardMarkup(inline_keyboard=buttons))
        else:
            await safe_delete_and_send(callback, "Информация временно недоступна", build_back_keyboard())

    await callback.answer()

@router.callback_query(F.data.startswith("subcat_"))
async def show_subcategory_places(callback: CallbackQuery):
    """Показать места подкатегории"""

    # Захардкоженные списки музеев по подкатегориям
    hardcoded_museums = {
        '1euro': [
            {'display_name': '🎨 Städel Museum', 'callback_data': 'item_stadel'},
            {'display_name': '🖼️ Schirn Kunsthalle', 'callback_data': 'item_schirn'},
            {'display_name': '🦖 Senckenberg Museum', 'callback_data': 'item_senckenberg'},
            {'display_name': '🗿 Liebieghaus', 'callback_data': 'item_liebieghaus'},
            {'display_name': '💰 Geldmuseum', 'callback_data': 'item_geldmuseum'},
        ],
        '50percent': [
            {'display_name': '📡 Museum für Kommunikation', 'callback_data': 'item_kommunikation'},
            {'display_name': '🔬 Explora Museum', 'callback_data': 'item_explora'},
            {'display_name': '🎬 Deutsches Filmmuseum', 'callback_data': 'item_filmmuseum'},
        ],
        'free': [
            {'display_name': '🕍 Museum Judengasse', 'callback_data': 'item_judengasse'},
            {'display_name': '📜 Stoltze Museum', 'callback_data': 'item_stoltze'},
            {'display_name': '🏛️ Portikus', 'callback_data': 'item_portikus'},
            {'display_name': '🎭 Frankfurter Kunstverein', 'callback_data': 'item_kunstverein'},
        ]
    }

    subcat_map = {
        'subcat_1euro': '1euro',
        'subcat_50percent': '50percent',
        'subcat_free': 'free',
        'subcat_legal': 'legal',
        'subcat_psychological': 'psychological',
        'subcat_migrant': 'migrant'
    }

    # Маппинг подкатегории на родительскую категорию для кнопки "Назад"
    parent_category_map = {
        'subcat_1euro': 'cat_museums',
        'subcat_50percent': 'cat_museums',
        'subcat_free': 'cat_museums',
        'subcat_legal': 'cat_consultations',
        'subcat_psychological': 'cat_consultations',
        'subcat_migrant': 'cat_consultations'
    }

    category = subcat_map.get(callback.data)
    parent = parent_category_map.get(callback.data, 'main_menu')

    # Описания для подкатегорий музеев
    subcat_descriptions = {
        'subcat_1euro': (
            "💰 *Вход за 1 €*\n\n"
            "11 музеев · действует в определённые дни\n\n"
            "👇 Выберите музей:"
        ),
        'subcat_50percent': (
            "🎟 *Скидка 50%*\n\n"
            "14 музеев · экономия на каждом билете\n\n"
            "👇 Выберите музей:"
        ),
        'subcat_free': (
            "🆓 *Бесплатный вход*\n\n"
            "Музеи с бесплатным входом по Frankfurt-Pass\n\n"
            "👇 Выберите музей:"
        )
    }

    if category:
        # Используем захардкоженный список для музеев, иначе из БД
        if category in hardcoded_museums:
            places = hardcoded_museums[category]
        else:
            places = await get_places_by_category(category)

        if places:
            buttons = []
            for place in places:
                buttons.append([InlineKeyboardButton(
                    text=place['display_name'],
                    callback_data=place['callback_data']
                )])
            buttons.append([InlineKeyboardButton(text="« Назад »", callback_data=parent)])
            text = subcat_descriptions.get(callback.data, "👇 Выберите место:")
            await safe_delete_and_send(callback, text, InlineKeyboardMarkup(inline_keyboard=buttons))
        else:
            await safe_delete_and_send(callback, "Информация временно недоступна", build_back_keyboard())

    await callback.answer()

# Фото по умолчанию для мест без фото (прямые URL с Unsplash)
DEFAULT_PLACE_PHOTOS = {
    'museums': 'https://images.unsplash.com/photo-1554907984-15263bfd63bd?w=800&q=80',
    'theaters': 'https://images.unsplash.com/photo-1503095396549-807759245b35?w=800&q=80',
    'libraries': 'https://images.unsplash.com/photo-1521587760476-6c12a4b040da?w=800&q=80',
    'city': 'https://images.unsplash.com/photo-1467269204594-9661b134dd2b?w=800&q=80',
    'default': 'https://images.unsplash.com/photo-1467269204594-9661b134dd2b?w=800&q=80'
}

# Реальные фото для известных мест (прямые URL с Unsplash и других источников)
PLACE_PHOTOS = {
    # Музеи - фото музеев и искусства
    'stadel': 'https://images.unsplash.com/photo-1554907984-15263bfd63bd?w=800&q=80',
    'schirn': 'https://images.unsplash.com/photo-1554907984-15263bfd63bd?w=800&q=80',
    'senckenberg': 'https://images.unsplash.com/photo-1605106702842-01a887a31122?w=800&q=80',
    'liebieghaus': 'https://images.unsplash.com/photo-1554907984-15263bfd63bd?w=800&q=80',
    'geldmuseum': 'https://images.unsplash.com/photo-1580519542036-c47de6196ba5?w=800&q=80',
    'kommunikation': 'https://images.unsplash.com/photo-1554907984-15263bfd63bd?w=800&q=80',
    'explora': 'https://images.unsplash.com/photo-1554907984-15263bfd63bd?w=800&q=80',
    'judengasse': 'https://images.unsplash.com/photo-1554907984-15263bfd63bd?w=800&q=80',
    'stoltze': 'https://images.unsplash.com/photo-1554907984-15263bfd63bd?w=800&q=80',
    'portikus': 'https://images.unsplash.com/photo-1554907984-15263bfd63bd?w=800&q=80',
    'kunstverein': 'https://images.unsplash.com/photo-1554907984-15263bfd63bd?w=800&q=80',
    # Театры и кино
    'filmmuseum': 'https://images.unsplash.com/photo-1478720568477-152d9b164e26?w=800&q=80',
    'oper': 'https://images.unsplash.com/photo-1503095396549-807759245b35?w=800&q=80',
    'schauspiel': 'https://images.unsplash.com/photo-1503095396549-807759245b35?w=800&q=80',
    'english_theatre': 'https://images.unsplash.com/photo-1503095396549-807759245b35?w=800&q=80',
    'caligari': 'https://images.unsplash.com/photo-1478720568477-152d9b164e26?w=800&q=80',
    'drehleier': 'https://images.unsplash.com/photo-1503095396549-807759245b35?w=800&q=80',
    # Городские услуги
    'zoo': 'https://images.unsplash.com/photo-1534567153574-2b12153a87f0?w=800&q=80',
    'palmengarten': 'https://images.unsplash.com/photo-1585320806297-9794b3e4eeae?w=800&q=80',
    'swimming': 'https://images.unsplash.com/photo-1576013551627-0cc20b96c2a7?w=800&q=80',
    'baeder_panorama': 'https://images.unsplash.com/photo-1576013551627-0cc20b96c2a7?w=800&q=80',
    'baeder_titus': 'https://images.unsplash.com/photo-1576013551627-0cc20b96c2a7?w=800&q=80',
    'baeder_rebstock': 'https://images.unsplash.com/photo-1576013551627-0cc20b96c2a7?w=800&q=80',
    'baeder_hausen': 'https://images.unsplash.com/photo-1576013551627-0cc20b96c2a7?w=800&q=80',
    'ice_skating': 'https://images.unsplash.com/photo-1551698618-1dfe5d97d256?w=800&q=80',
    # Библиотеки
    'stadtbuecherei': 'https://images.unsplash.com/photo-1521587760476-6c12a4b040da?w=800&q=80',
    'zentral_bib': 'https://images.unsplash.com/photo-1521587760476-6c12a4b040da?w=800&q=80',
    'uni_bib': 'https://images.unsplash.com/photo-1521587760476-6c12a4b040da?w=800&q=80',
    'vhs': 'https://images.unsplash.com/photo-1521587760476-6c12a4b040da?w=800&q=80',
    # Соц. магазины - фото одежды/магазинов
    'caritas_kleider': 'https://images.unsplash.com/photo-1567401893414-76b7b1e5a7a5?w=800&q=80',
    'diakonie_samt': 'https://images.unsplash.com/photo-1567401893414-76b7b1e5a7a5?w=800&q=80',
    'drk_kreuz': 'https://images.unsplash.com/photo-1567401893414-76b7b1e5a7a5?w=800&q=80',
    'drk_atelier': 'https://images.unsplash.com/photo-1567401893414-76b7b1e5a7a5?w=800&q=80',
    'neufundland': 'https://images.unsplash.com/photo-1567401893414-76b7b1e5a7a5?w=800&q=80',
    'awo_kleider': 'https://images.unsplash.com/photo-1567401893414-76b7b1e5a7a5?w=800&q=80',
    'oxfam': 'https://images.unsplash.com/photo-1567401893414-76b7b1e5a7a5?w=800&q=80',
    # Tafel - фото продуктов/еды
    'tafel_main': 'https://images.unsplash.com/photo-1542838132-92c53300491e?w=800&q=80',
    'tafel_gallus': 'https://images.unsplash.com/photo-1542838132-92c53300491e?w=800&q=80',
    'tafel_bornheim': 'https://images.unsplash.com/photo-1542838132-92c53300491e?w=800&q=80',
    'tafel_roedelheim': 'https://images.unsplash.com/photo-1542838132-92c53300491e?w=800&q=80',
    'tafel_hoechst': 'https://images.unsplash.com/photo-1542838132-92c53300491e?w=800&q=80',
    # Бассейны и бани
    'titus_thermen': 'https://images.unsplash.com/photo-1576013551627-0cc20b96c2a7?w=800&q=80',
    'panoramabad': 'https://images.unsplash.com/photo-1576013551627-0cc20b96c2a7?w=800&q=80',
    'rebstockbad': 'https://images.unsplash.com/photo-1576013551627-0cc20b96c2a7?w=800&q=80',
    'brentanobad': 'https://images.unsplash.com/photo-1575429198097-0414ec08e8cd?w=800&q=80',
    'stadionbad': 'https://images.unsplash.com/photo-1575429198097-0414ec08e8cd?w=800&q=80',
    'hallenbad_hoechst': 'https://images.unsplash.com/photo-1576013551627-0cc20b96c2a7?w=800&q=80',
    'freibad_hausen': 'https://images.unsplash.com/photo-1575429198097-0414ec08e8cd?w=800&q=80',
    'textorbad': 'https://images.unsplash.com/photo-1576013551627-0cc20b96c2a7?w=800&q=80',
    # Парки - фото парков и природы
    'grueneburg_park': 'https://images.unsplash.com/photo-1519331379826-f10be5486c6f?w=800&q=80',
    'bethmann_park': 'https://images.unsplash.com/photo-1588714477688-cf28a50e94f7?w=800&q=80',
    'lohr_park': 'https://images.unsplash.com/photo-1441974231531-c6227db76b6e?w=800&q=80',
    'nizza_park': 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=800&q=80',
    'holzhausen_park': 'https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=800&q=80',
    'guenthersburg_park': 'https://images.unsplash.com/photo-1473448912268-2022ce9509d8?w=800&q=80',
    'ostpark': 'https://images.unsplash.com/photo-1551632811-561732d1e306?w=800&q=80',
    'hafenpark': 'https://images.unsplash.com/photo-1564429238535-2707d7bd8dc8?w=800&q=80',
}

def get_place_photo(place_id: str, place_data: dict = None) -> str:
    """Получить URL фото для места"""
    # Сначала проверяем фото из базы данных
    if place_data and place_data.get('photo_url'):
        return place_data['photo_url']
    # Затем проверяем предустановленные фото
    if place_id in PLACE_PHOTOS:
        return PLACE_PHOTOS[place_id]
    # Определяем тип по префиксу
    if 'museum' in place_id or place_id in ['stadel', 'schirn', 'senckenberg', 'liebieghaus', 'explora', 'kunstverein', 'judengasse', 'stoltze', 'portikus']:
        return DEFAULT_PLACE_PHOTOS['museums']
    elif 'theater' in place_id or 'oper' in place_id or 'film' in place_id or 'caligari' in place_id:
        return DEFAULT_PLACE_PHOTOS['theaters']
    elif 'bib' in place_id or 'vhs' in place_id:
        return DEFAULT_PLACE_PHOTOS['libraries']
    elif 'baeder' in place_id or 'zoo' in place_id or 'swimming' in place_id or 'bad' in place_id or 'thermen' in place_id:
        return DEFAULT_PLACE_PHOTOS['city']
    elif 'park' in place_id:
        return 'https://images.unsplash.com/photo-1519331379826-f10be5486c6f?w=800&q=80'
    return DEFAULT_PLACE_PHOTOS['default']

def is_valid(value) -> bool:
    """Проверка что значение не пустое и не NaN"""
    if value is None:
        return False
    if isinstance(value, str):
        val = value.strip().lower()
        if val == '' or val == 'nan' or val == 'none' or val == 'null':
            return False
        # Проверка на невалидные URL
        if 'nan' in val or 'null' in val or 'undefined' in val:
            return False
        return True
    return True

def is_valid_url(url: str) -> bool:
    """Проверка что URL валидный для Google Maps"""
    if not url or not isinstance(url, str):
        return False
    url = url.strip()
    if not url.startswith('https://'):
        return False
    if 'nan' in url.lower() or 'null' in url.lower():
        return False
    # Проверяем что это реальная ссылка на карты
    valid_prefixes = [
        'https://maps.app.goo.gl/',
        'https://goo.gl/maps/',
        'https://www.google.com/maps/',
        'https://maps.google.com/'
    ]
    return any(url.startswith(prefix) for prefix in valid_prefixes)

@router.callback_query(F.data.startswith("item_"))
async def show_place(callback: CallbackQuery):
    """Показать информацию о месте с фото"""
    # Показываем индикатор загрузки
    await callback.answer()
    try:
        await callback.message.chat.do(action="upload_photo")
    except Exception:
        pass

    place_id = callback.data.replace("item_", "")
    place = await get_place_info(place_id)

    if not place:
        await callback.answer("Информация не найдена", show_alert=True)
        return

    # Сохраняем в историю просмотров
    await save_to_history(callback.from_user.id, place_id)

    # Формирование текста
    emoji = place.get('emoji') or '📍'
    text = f"{emoji} *{place['name']}*\n\n"

    if is_valid(place.get('frankfurt_pass_conditions')):
        text += f"\n🎫 *Frankfurt-Pass:*\n{place['frankfurt_pass_conditions']}\n"

    if is_valid(place.get('description')):
        text += f"\nℹ️ {place['description']}\n"

    if is_valid(place.get('address')):
        text += f"\n📍 *Адрес:* {place['address']}"

    if is_valid(place.get('working_hours')):
        text += f"\n🕒 *Часы работы:* {place['working_hours']}"

    if is_valid(place.get('phone')):
        text += f"\n📞 *Телефон:* {place['phone']}"

    if is_valid(place.get('website')):
        text += f"\n🌐 {place['website']}"

    if is_valid(place.get('additional_info')):
        text += f"\n\n💡 {place['additional_info']}"

    # Логируем просмотр
    await log_interaction(callback.from_user.id, place_id, 'view')

    # Проверяем избранное и посещение
    is_fav = await is_favorite(callback.from_user.id, place_id)
    is_visited = await is_place_visited(callback.from_user.id, place_id)

    # Добавляем информацию об отзывах
    reviews_count = await get_reviews_count(place_id)
    avg_rating = await get_average_rating(place_id)
    if reviews_count > 0:
        stars = "⭐" * int(avg_rating) if avg_rating else ""
        text += f"\n\n💬 *Отзывы:* {reviews_count} {stars}"

    # Получаем категорию для навигации назад
    category = await get_place_category(place_id)
    # Маппинг категорий на callback_data
    category_callbacks = {
        '1euro': 'subcat_1euro',
        '50percent': 'subcat_50percent',
        'free': 'subcat_free',
        'theaters': 'cat_theatres',
        'pools': 'cat_pools',
        'sports': 'cat_sports',
        'libraries': 'cat_libraries',
        'clothes': 'cat_social_stores',
        'food_banks': 'cat_food_banks',
        'attractions': 'cat_attractions',
        'parks': 'cat_parks',
        'city_housing': 'cat_housing',
        'legal': 'subcat_legal',
        'psychological': 'subcat_psychological',
        'migrant': 'subcat_migrant',
    }
    back_to = category_callbacks.get(category, 'main_menu')

    # Создаем клавиатуру с кнопкой карты если есть ссылка
    maps_link = place.get('maps_link') if is_valid_url(place.get('maps_link')) else None
    keyboard = build_place_keyboard(place_id, is_fav, maps_link, back_to, is_visited)

    # Получаем фото из галереи (если есть)
    gallery_photos = await get_place_photos(place_id)

    user_id = callback.from_user.id
    chat_id = callback.message.chat.id

    try:
        # Удаляем ВСЕ предыдущие сообщения бота
        await delete_all_bot_messages(chat_id, user_id)

        # Удаляем текущее сообщение
        try:
            await callback.message.delete()
        except Exception:
            pass

        sent_message_ids = []

        # Если есть несколько фото в галерее - отправляем как медиа-группу
        if len(gallery_photos) > 1:
            media_group = []
            for i, photo_url in enumerate(gallery_photos[:10]):  # Telegram max 10 photos
                # Определяем тип фото (локальный файл или URL)
                if photo_url.startswith('/uploads/'):
                    local_path = f"/app{photo_url}"
                    if os.path.exists(local_path):
                        photo = FSInputFile(local_path)
                    else:
                        continue  # Пропускаем отсутствующие файлы
                else:
                    photo = photo_url

                # Только первое фото получает подпись
                if i == 0:
                    media_group.append(InputMediaPhoto(media=photo, caption=text, parse_mode="Markdown"))
                else:
                    media_group.append(InputMediaPhoto(media=photo))

            if media_group:
                # Отправляем медиа-группу и сохраняем ID всех сообщений
                media_messages = await callback.message.answer_media_group(media=media_group)
                for msg in media_messages:
                    sent_message_ids.append(msg.message_id)

                # Клавиатуру отправляем отдельным сообщением
                keyboard_msg = await callback.message.answer("👆 Используйте кнопки ниже:", reply_markup=keyboard)
                sent_message_ids.append(keyboard_msg.message_id)
            else:
                # Если все фото недоступны, используем fallback
                photo_url = get_place_photo(place_id, place)
                sent_msg = await callback.message.answer_photo(photo=photo_url, caption=text, reply_markup=keyboard, parse_mode="Markdown")
                sent_message_ids.append(sent_msg.message_id)
        else:
            # Одно фото или нет фото в галерее - используем обычную логику
            if gallery_photos:
                photo_url = gallery_photos[0]
            else:
                photo_url = get_place_photo(place_id, place)

            # Проверяем, является ли фото локальным файлом
            if photo_url and photo_url.startswith('/uploads/'):
                local_path = f"/app{photo_url}"
                if os.path.exists(local_path):
                    photo = FSInputFile(local_path)
                    sent_msg = await callback.message.answer_photo(
                        photo=photo,
                        caption=text,
                        reply_markup=keyboard,
                        parse_mode="Markdown"
                    )
                    sent_message_ids.append(sent_msg.message_id)
                else:
                    logger.warning(f"Локальный файл не найден: {local_path}")
                    sent_msg = await callback.message.answer_photo(
                        photo=DEFAULT_PLACE_PHOTOS['default'],
                        caption=text,
                        reply_markup=keyboard,
                        parse_mode="Markdown"
                    )
                    sent_message_ids.append(sent_msg.message_id)
            else:
                sent_msg = await callback.message.answer_photo(
                    photo=photo_url,
                    caption=text,
                    reply_markup=keyboard,
                    parse_mode="Markdown"
                )
                sent_message_ids.append(sent_msg.message_id)

        # Сохраняем все ID сообщений для последующего удаления
        user_last_bot_messages[user_id] = sent_message_ids
    except Exception as e:
        logger.warning(f"Не удалось отправить фото: {e}")
        try:
            await callback.message.answer(text, reply_markup=keyboard, parse_mode="Markdown")
        except Exception:
            pass

@router.callback_query(F.data.startswith("fav_"))
async def toggle_fav(callback: CallbackQuery):
    """Добавить/удалить из избранного"""
    place_id = callback.data.replace("fav_", "")
    added = await toggle_favorite(callback.from_user.id, place_id)

    # Получаем информацию о месте для maps_link
    place = await get_place_info(place_id)
    maps_link = place.get('maps_link') if place and is_valid_url(place.get('maps_link')) else None

    # Обновляем клавиатуру
    is_fav = await is_favorite(callback.from_user.id, place_id)
    new_keyboard = build_place_keyboard(place_id, is_fav, maps_link)

    try:
        await callback.message.edit_reply_markup(reply_markup=new_keyboard)
    except Exception:
        pass

    if added:
        await callback.answer("⭐ Добавлено в избранное!", show_alert=False)
    else:
        await callback.answer("❌ Удалено из избранного", show_alert=False)

@router.callback_query(F.data == "favorites")
@router.message(Command("favorites"))
async def show_favorites(event):
    """Показать избранное"""
    if isinstance(event, CallbackQuery):
        user_id = event.from_user.id
        is_callback = True
    else:
        user_id = event.from_user.id
        is_callback = False

    favs = await get_favorites(user_id)

    if not favs:
        text = (
            "⭐ *Избранное пусто*\n\n"
            "Добавляйте места в избранное,\n"
            "чтобы быстро находить их здесь!"
        )
        keyboard = build_back_keyboard()
    else:
        text = f"⭐ *Ваше избранное* ({len(favs)}):\n\n"
        buttons = []
        for fav in favs:
            emoji = fav.get('emoji') or '📍'
            buttons.append([InlineKeyboardButton(
                text=f"{emoji} {fav['name']}",
                callback_data=f"item_{fav['id']}"
            )])
        buttons.append([InlineKeyboardButton(text="« В меню »", callback_data="main_menu")])
        keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    if is_callback:
        await safe_delete_and_send(event, text, keyboard)
        await event.answer()
    else:
        await send_and_track(event, text, keyboard)

@router.callback_query(F.data == "recent_history")
async def show_recent_history(callback: CallbackQuery):
    """Показать недавно просмотренные места"""
    user_id = callback.from_user.id
    history = await get_user_history(user_id, limit=10)

    if not history:
        text = (
            "🕐 *История просмотров пуста*\n\n"
            "Здесь будут отображаться места,\n"
            "которые вы недавно просматривали."
        )
        keyboard = build_back_keyboard()
    else:
        text = f"🕐 *Недавно просмотренные* ({len(history)}):\n\n"
        buttons = []
        for item in history:
            emoji = item.get('emoji') or '📍'
            buttons.append([InlineKeyboardButton(
                text=f"{emoji} {item['name']}",
                callback_data=f"item_{item['id']}"
            )])
        buttons.append([InlineKeyboardButton(text="« В меню »", callback_data="main_menu")])
        keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await safe_delete_and_send(callback, text, keyboard)
    await callback.answer()

@router.callback_query(F.data == "nearby")
async def request_location(callback: CallbackQuery):
    """Запросить геолокацию для поиска мест рядом"""
    text = (
        "📍 *Места рядом*\n\n"
        "Отправьте свою геолокацию, чтобы найти\n"
        "ближайшие места с FrankfurtPass скидками.\n\n"
        "_Нажмите кнопку 📎 → Геопозиция_"
    )

    buttons = [[InlineKeyboardButton(text="« В меню »", callback_data="main_menu")]]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await safe_delete_and_send(callback, text, keyboard)
    await callback.answer()

@router.message(F.location)
async def handle_location(message: Message):
    """Обработка полученной геолокации"""
    user_id = message.from_user.id
    lat = message.location.latitude
    lon = message.location.longitude

    nearby = await get_nearby_places(lat, lon, radius_km=5, limit=15)

    if not nearby:
        text = (
            "📍 *Места рядом*\n\n"
            "К сожалению, в радиусе 5 км\n"
            "не найдено мест с координатами.\n\n"
            "Попробуйте поиск по названию."
        )
        buttons = [[InlineKeyboardButton(text="« В меню »", callback_data="main_menu")]]
    else:
        text = f"📍 *Места рядом* ({len(nearby)}):\n\n"
        buttons = []
        for place in nearby:
            emoji = place.get('emoji') or '📍'
            dist = place['distance']
            if dist < 1:
                dist_str = f"{int(dist * 1000)} м"
            else:
                dist_str = f"{dist:.1f} км"
            buttons.append([InlineKeyboardButton(
                text=f"{emoji} {place['name']} ({dist_str})",
                callback_data=f"item_{place['id']}"
            )])
        buttons.append([InlineKeyboardButton(text="« В меню »", callback_data="main_menu")])

    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    sent = await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")
    user_last_bot_messages[user_id] = [sent.message_id]

@router.callback_query(F.data == "search")
@router.message(Command("search"))
async def start_search(event, state: FSMContext):
    """Начать поиск"""
    text = "🔍 *Поиск*\n\nВведите название места или ключевое слово:"

    if isinstance(event, CallbackQuery):
        await safe_delete_and_send(event, text, build_back_keyboard())
        await event.answer()
    else:
        await send_and_track(event, text, build_back_keyboard())

    await state.set_state(SearchState.waiting_for_search)

@router.message(SearchState.waiting_for_search)
async def process_search(message: Message, state: FSMContext):
    """Обработка поискового запроса"""
    query = message.text.strip()
    results = await search_places(query)
    
    if not results:
        await message.answer(
            f"❌ По запросу «{query}» ничего не найдено.\n\nПопробуйте другие слова.",
            reply_markup=build_back_keyboard()
        )
    else:
        text = f"🔍 **Результаты поиска:** «{query}»\n\n"
        buttons = []
        for result in results:
            buttons.append([InlineKeyboardButton(
                text=f"{result['emoji']} {result['name']}",
                callback_data=f"item_{result['id']}"
            )])
        buttons.append([InlineKeyboardButton(text="« В меню »", callback_data="main_menu")])
        keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
        
        await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")
    
    await state.clear()

@router.callback_query(F.data.startswith("map_"))
async def show_map(callback: CallbackQuery):
    """Открыть карту"""
    place_id = callback.data.replace("map_", "")
    place = await get_place_info(place_id)

    if place and place.get('maps_link'):
        await callback.answer(url=place['maps_link'])
    else:
        await callback.answer("Ссылка на карту недоступна", show_alert=True)

# === VISIT HANDLERS ===

@router.callback_query(F.data == "already_visited")
async def already_visited(callback: CallbackQuery):
    """Место уже посещено"""
    await callback.answer("✅ Вы уже отметили это место как посещённое!", show_alert=False)

@router.callback_query(F.data.startswith("visit_"))
async def confirm_visit_handler(callback: CallbackQuery):
    """Подтвердить посещение места"""
    place_id = callback.data.replace("visit_", "")
    user_id = callback.from_user.id

    # Подтверждаем посещение
    await confirm_visit(user_id, place_id)

    # Проверяем новые достижения
    new_achievements = await check_and_award_achievements(user_id)

    # Обновляем карточку места
    place = await get_place_info(place_id)
    if place:
        is_fav = await is_favorite(user_id, place_id)
        maps_link = place.get('maps_link') if is_valid_url(place.get('maps_link')) else None
        category = await get_place_category(place_id)
        category_callbacks = {
            '1euro': 'subcat_1euro',
            '50percent': 'subcat_50percent',
            'free': 'subcat_free',
            'theaters': 'cat_theatres',
            'pools': 'cat_pools',
            'sports': 'cat_sports',
            'libraries': 'cat_libraries',
            'clothes': 'cat_social_stores',
            'food_banks': 'cat_food_banks',
            'attractions': 'cat_attractions',
            'parks': 'cat_parks',
            'city_housing': 'cat_housing',
            'legal': 'subcat_legal',
            'psychological': 'subcat_psychological',
            'migrant': 'subcat_migrant',
        }
        back_to = category_callbacks.get(category, 'main_menu')
        keyboard = build_place_keyboard(place_id, is_fav, maps_link, back_to, is_visited=True)

        try:
            await callback.message.edit_reply_markup(reply_markup=keyboard)
        except Exception:
            pass

    # Показываем уведомление
    if new_achievements:
        achievement = new_achievements[0]
        await callback.answer(f"🎉 Место отмечено! Достижение: {achievement['emoji']} {achievement['name']}", show_alert=True)
    else:
        await callback.answer("✅ Место отмечено как посещённое!", show_alert=False)

@router.callback_query(F.data == "my_visits")
async def show_my_visits(callback: CallbackQuery):
    """Показать посещённые места"""
    user_id = callback.from_user.id
    visits = await get_visited_places(user_id)

    if not visits:
        text = (
            "📍 *Посещённые места*\n\n"
            "Вы ещё не отметили ни одного места.\n\n"
            "Откройте карточку любого места и нажмите\n"
            "«📍 Я посетил это место»"
        )
        keyboard = build_back_keyboard()
    else:
        text = f"📍 *Посещённые места* ({len(visits)}):\n\n"
        buttons = []
        for visit in visits:
            emoji = visit.get('emoji') or '📍'
            buttons.append([InlineKeyboardButton(
                text=f"{emoji} {visit['name']}",
                callback_data=f"item_{visit['id']}"
            )])
        buttons.append([InlineKeyboardButton(text="« В меню »", callback_data="main_menu")])
        keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await safe_delete_and_send(callback, text, keyboard)
    await callback.answer()

# === REVIEW HANDLERS ===

@router.callback_query(F.data.startswith("reviews_"))
async def show_reviews(callback: CallbackQuery):
    """Показать отзывы о месте"""
    place_id = callback.data.replace("reviews_", "")
    place = await get_place_info(place_id)

    if not place:
        await callback.answer("Место не найдено", show_alert=True)
        return

    reviews = await get_approved_reviews(place_id)
    avg_rating = await get_average_rating(place_id)

    if not reviews:
        text = f"💬 *Отзывы: {place['name']}*\n\nОтзывов пока нет.\nБудьте первым!"
    else:
        stars = "⭐" * int(avg_rating) if avg_rating else ""
        text = f"💬 *Отзывы: {place['name']}*\n"
        text += f"📊 Средний рейтинг: {avg_rating} {stars}\n\n"

        for review in reviews:
            reviewer = review['first_name'] or review['username'] or 'Пользователь'
            stars_review = "⭐" * review['rating']
            date = review['created_at'].strftime('%d.%m.%Y')
            text += f"👤 *{reviewer}* {stars_review}\n"
            text += f"_{review['text']}_\n"
            text += f"📅 {date}\n\n"

    buttons = [
        [InlineKeyboardButton(text="✏️ Написать отзыв", callback_data=f"write_review_{place_id}")],
        [InlineKeyboardButton(text="« К месту »", callback_data=f"item_{place_id}")]
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await safe_delete_and_send(callback, text, keyboard)
    await callback.answer()

@router.callback_query(F.data.startswith("write_review_"))
async def start_write_review(callback: CallbackQuery, state: FSMContext):
    """Начать написание отзыва"""
    place_id = callback.data.replace("write_review_", "")
    place = await get_place_info(place_id)

    if not place:
        await callback.answer("Место не найдено", show_alert=True)
        return

    await state.update_data(review_place_id=place_id)
    await state.set_state(ReviewState.waiting_for_text)

    text = (
        f"✏️ *Отзыв о: {place['name']}*\n\n"
        "Напишите ваш отзыв (максимум 500 символов):\n\n"
        "_Отзыв будет опубликован после проверки модератором_"
    )

    buttons = [[InlineKeyboardButton(text="❌ Отмена", callback_data=f"item_{place_id}")]]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await safe_delete_and_send(callback, text, keyboard)
    await callback.answer()

@router.message(ReviewState.waiting_for_text)
async def process_review_text(message: Message, state: FSMContext):
    """Обработка текста отзыва"""
    review_text = message.text.strip()
    user_id = message.from_user.id
    chat_id = message.chat.id

    # Удаляем сообщение пользователя
    try:
        await message.delete()
    except Exception:
        pass

    # Удаляем предыдущее сообщение бота
    await delete_previous_bot_message(chat_id, user_id)

    if len(review_text) < 10:
        sent = await message.answer("❌ Отзыв слишком короткий. Напишите минимум 10 символов.")
        user_last_bot_messages[user_id] = [sent.message_id]
        return

    if len(review_text) > 500:
        sent = await message.answer("❌ Отзыв слишком длинный. Максимум 500 символов.")
        user_last_bot_messages[user_id] = [sent.message_id]
        return

    await state.update_data(review_text=review_text)
    await state.set_state(ReviewState.waiting_for_rating)

    text = (
        "⭐ *Оцените место от 1 до 5:*\n\n"
        "Выберите оценку:"
    )

    buttons = [
        [
            InlineKeyboardButton(text="1⭐", callback_data="rating_1"),
            InlineKeyboardButton(text="2⭐", callback_data="rating_2"),
            InlineKeyboardButton(text="3⭐", callback_data="rating_3"),
            InlineKeyboardButton(text="4⭐", callback_data="rating_4"),
            InlineKeyboardButton(text="5⭐", callback_data="rating_5")
        ],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_review")]
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    sent = await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")
    user_last_bot_messages[user_id] = [sent.message_id]

@router.callback_query(F.data.startswith("rating_"), ReviewState.waiting_for_rating)
async def process_rating(callback: CallbackQuery, state: FSMContext):
    """Обработка оценки"""
    rating = int(callback.data.replace("rating_", ""))
    data = await state.get_data()

    place_id = data.get('review_place_id')
    review_text = data.get('review_text')
    user_id = callback.from_user.id

    # Сохраняем отзыв
    await add_review(user_id, place_id, review_text, rating)

    await state.clear()

    text = (
        "✅ *Спасибо за отзыв!*\n\n"
        "Ваш отзыв отправлен на модерацию.\n"
        "После проверки он появится на странице места."
    )

    buttons = [[InlineKeyboardButton(text="« Вернуться к месту", callback_data=f"item_{place_id}")]]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await safe_delete_and_send(callback, text, keyboard)
    await callback.answer()

@router.callback_query(F.data == "cancel_review")
async def cancel_review(callback: CallbackQuery, state: FSMContext):
    """Отмена написания отзыва"""
    data = await state.get_data()
    place_id = data.get('review_place_id', '')
    await state.clear()

    if place_id:
        await callback.answer("Отзыв отменён")
        # Возвращаемся к месту
        place = await get_place_info(place_id)
        if place:
            is_fav = await is_favorite(callback.from_user.id, place_id)
            is_visited = await is_place_visited(callback.from_user.id, place_id)
            maps_link = place.get('maps_link') if is_valid_url(place.get('maps_link')) else None
            keyboard = build_place_keyboard(place_id, is_fav, maps_link, "main_menu", is_visited)
            text = f"{place.get('emoji', '📍')} *{place['name']}*"
            await safe_delete_and_send(callback, text, keyboard)
    else:
        await callback.answer("Отменено")
        await safe_delete_and_send(callback, "🏠 *Главное меню*", build_main_keyboard())

# === MAIN ===

async def set_bot_commands():
    """Установка команд меню бота"""
    from aiogram.types import BotCommand
    commands = [
        BotCommand(command="start", description="🏠 Главное меню"),
        BotCommand(command="help", description="❓ Помощь"),
        BotCommand(command="favorites", description="⭐ Избранное"),
        BotCommand(command="search", description="🔍 Поиск"),
        BotCommand(command="feedback", description="📝 Обратная связь")
    ]
    await bot.set_my_commands(commands)
    logger.info("✓ Команды меню установлены")

async def main():
    """Запуск бота"""
    logger.info("🤖 Запуск FrankfurtPass Bot...")

    try:
        # Инициализация БД
        await init_db()

        # Регистрация роутеров
        dp.include_router(router)

        # Установка команд меню
        await set_bot_commands()

        # Удаление вебхуков
        await bot.delete_webhook(drop_pending_updates=True)

        logger.info("✓ Бот запущен и готов к работе!")
        
        # Запуск polling
        await dp.start_polling(bot)
        
    except Exception as e:
        logger.error(f"✗ Критическая ошибка: {e}")
    finally:
        await close_db()
        await bot.session.close()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Бот остановлен")
