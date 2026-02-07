import os
import uuid
import shutil
from fastapi import FastAPI, Request, HTTPException, Depends, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import asyncpg
from datetime import datetime
from typing import Optional

app = FastAPI(title="FrankfurtPass Bot Admin")
templates = Jinja2Templates(directory="templates")

# Создаём папку для загрузок
UPLOAD_DIR = "/app/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Монтируем статические файлы
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# Конфигурация БД
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'db'),
    'port': int(os.getenv('DB_PORT', 5432)),
    'database': os.getenv('DB_NAME', 'frankfurtpass'),
    'user': os.getenv('DB_USER', 'botuser'),
    'password': os.getenv('DB_PASSWORD', 'changeme123')
}

ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'changeme123')

db_pool = None

# === Database ===

@app.on_event("startup")
async def startup():
    global db_pool
    db_pool = await asyncpg.create_pool(**DB_CONFIG, min_size=2, max_size=10)

@app.on_event("shutdown")
async def shutdown():
    if db_pool:
        await db_pool.close()

# === Auth ===

def check_auth(username: str = Form(...), password: str = Form(...)):
    if username != ADMIN_USERNAME or password != ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="Неверные учетные данные")
    return username

# === Routes ===

@app.get("/", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
async def login(username: str = Depends(check_auth)):
    response = RedirectResponse(url="/dashboard", status_code=303)
    response.set_cookie("authenticated", "true", httponly=True)
    return response

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    # Простая проверка авторизации
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")
    
    async with db_pool.acquire() as conn:
        # Статистика
        total_users = await conn.fetchval("SELECT COUNT(*) FROM users")
        total_places = await conn.fetchval("SELECT COUNT(*) FROM places WHERE active = TRUE")
        total_interactions = await conn.fetchval("SELECT COUNT(*) FROM user_interactions")
        
        # Последние пользователи
        recent_users = await conn.fetch("""
            SELECT user_id, username, first_name, last_name, created_at, last_active
            FROM users
            ORDER BY last_active DESC
            LIMIT 10
        """)
        
        # Популярные места
        popular_places = await conn.fetch("""
            SELECT p.name, COUNT(*) as views
            FROM user_interactions ui
            JOIN places p ON ui.place_id = p.id
            WHERE ui.action_type = 'view'
            GROUP BY p.id, p.name
            ORDER BY views DESC
            LIMIT 10
        """)
    
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "total_users": total_users,
        "total_places": total_places,
        "total_interactions": total_interactions,
        "recent_users": recent_users,
        "popular_places": popular_places
    })

@app.get("/users", response_class=HTMLResponse)
async def users_list(request: Request):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")
    
    async with db_pool.acquire() as conn:
        users = await conn.fetch("""
            SELECT user_id, username, first_name, last_name, 
                   created_at, last_active, is_blocked
            FROM users
            ORDER BY last_active DESC
            LIMIT 100
        """)
    
    return templates.TemplateResponse("users.html", {
        "request": request,
        "users": users
    })

@app.get("/stats", response_class=HTMLResponse)
async def stats_page(request: Request):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")
    
    async with db_pool.acquire() as conn:
        # Статистика по дням
        daily_stats = await conn.fetch("""
            SELECT DATE(created_at) as date, COUNT(*) as count
            FROM user_interactions
            GROUP BY DATE(created_at)
            ORDER BY date DESC
            LIMIT 30
        """)
        
        # Топ мест
        top_places = await conn.fetch("""
            SELECT p.name, p.emoji, COUNT(*) as views
            FROM user_interactions ui
            JOIN places p ON ui.place_id = p.id
            WHERE ui.action_type = 'view'
            GROUP BY p.id, p.name, p.emoji
            ORDER BY views DESC
            LIMIT 20
        """)
    
    return templates.TemplateResponse("stats.html", {
        "request": request,
        "daily_stats": daily_stats,
        "top_places": top_places
    })

@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/")
    response.delete_cookie("authenticated")
    return response

# === Categories Management ===

@app.get("/categories", response_class=HTMLResponse)
async def categories_list(request: Request):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        categories = await conn.fetch("""
            SELECT id, name, display_name, callback_data, active, "order"
            FROM categories
            ORDER BY "order", name
        """)

    return templates.TemplateResponse("categories.html", {
        "request": request,
        "categories": categories
    })

@app.get("/categories/{cat_id}", response_class=HTMLResponse)
async def category_detail(request: Request, cat_id: str):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        category = await conn.fetchrow("""
            SELECT * FROM categories WHERE id = $1
        """, cat_id)

        if not category:
            raise HTTPException(status_code=404, detail="Категория не найдена")

    return templates.TemplateResponse("category_detail.html", {
        "request": request,
        "category": dict(category)
    })

@app.post("/categories/{cat_id}/update")
async def update_category(
    request: Request,
    cat_id: str,
    name: str = Form(...),
    display_name: str = Form(...),
    description: str = Form(None),
    active: bool = Form(False),
    order: int = Form(0)
):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE categories SET
                name = $1,
                display_name = $2,
                description = $3,
                active = $4,
                "order" = $5,
                updated_at = $6
            WHERE id = $7
        """, name, display_name, description, active, order, datetime.now(), cat_id)

    return RedirectResponse(url=f"/categories/{cat_id}", status_code=303)

# === Subcategories (Menu Items) Management ===

@app.get("/menu", response_class=HTMLResponse)
async def menu_list(request: Request):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        subcategories = await conn.fetch("""
            SELECT id, name, display_name, callback_data, category, active, "order"
            FROM subcategories
            ORDER BY category, "order", name
        """)

    return templates.TemplateResponse("menu.html", {
        "request": request,
        "subcategories": subcategories
    })

@app.get("/menu/{item_id}", response_class=HTMLResponse)
async def menu_item_detail(request: Request, item_id: str):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        item = await conn.fetchrow("""
            SELECT * FROM subcategories WHERE id = $1
        """, item_id)

        if not item:
            raise HTTPException(status_code=404, detail="Пункт меню не найден")

        categories_list = await conn.fetch("""
            SELECT DISTINCT category FROM subcategories ORDER BY category
        """)

    return templates.TemplateResponse("menu_detail.html", {
        "request": request,
        "item": dict(item),
        "categories_list": [r['category'] for r in categories_list]
    })

@app.post("/menu/{item_id}/update")
async def update_menu_item(
    request: Request,
    item_id: str,
    name: str = Form(...),
    display_name: str = Form(...),
    category: str = Form(...),
    active: bool = Form(False),
    order: int = Form(0)
):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE subcategories SET
                name = $1,
                display_name = $2,
                category = $3,
                active = $4,
                "order" = $5,
                updated_at = $6
            WHERE id = $7
        """, name, display_name, category, active, order, datetime.now(), item_id)

    return RedirectResponse(url=f"/menu/{item_id}", status_code=303)

# === Places Management ===

@app.get("/places", response_class=HTMLResponse)
async def places_list(request: Request):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        places = await conn.fetch("""
            SELECT id, name, emoji, active, website, maps_link
            FROM places
            ORDER BY name
        """)

    return templates.TemplateResponse("places.html", {
        "request": request,
        "places": places
    })

@app.get("/places/{place_id}", response_class=HTMLResponse)
async def place_detail(request: Request, place_id: str):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        place = await conn.fetchrow("""
            SELECT * FROM places WHERE id = $1
        """, place_id)

        if not place:
            raise HTTPException(status_code=404, detail="Место не найдено")

        # Получаем все фото из галереи
        photos = await conn.fetch("""
            SELECT id, photo_url, sort_order, created_at
            FROM place_photos
            WHERE place_id = $1
            ORDER BY sort_order
        """, place_id)

    return templates.TemplateResponse("place_detail.html", {
        "request": request,
        "place": dict(place),
        "photos": [dict(p) for p in photos]
    })

@app.post("/places/{place_id}/update")
async def update_place(
    request: Request,
    place_id: str,
    name: str = Form(...),
    description: str = Form(None),
    address: str = Form(None),
    website: str = Form(None),
    maps_link: str = Form(None),
    phone: str = Form(None),
    working_hours: str = Form(None),
    frankfurt_pass_conditions: str = Form(None),
    photo_url: str = Form(None),
    active: str = Form(None)
):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    # Чекбокс отправляет "true" как строку когда отмечен, или None когда не отмечен
    is_active = active == "true"

    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE places SET
                name = $1,
                description = $2,
                address = $3,
                website = $4,
                maps_link = $5,
                phone = $6,
                working_hours = $7,
                frankfurt_pass_conditions = $8,
                photo_url = $9,
                active = $10,
                updated_at = $11
            WHERE id = $12
        """, name, description, address, website, maps_link, phone, working_hours, frankfurt_pass_conditions, photo_url, is_active, datetime.now(), place_id)

    return RedirectResponse(url=f"/places/{place_id}", status_code=303)

@app.post("/places/{place_id}/delete-photo")
async def delete_place_photo(request: Request, place_id: str):
    """Удалить основное фото (из поля photo_url)"""
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        old_photo = await conn.fetchval("SELECT photo_url FROM places WHERE id = $1", place_id)
        if old_photo and old_photo.startswith("/uploads/"):
            try:
                file_path = f"/app{old_photo}"
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception:
                pass

        await conn.execute("""
            UPDATE places SET photo_url = NULL, updated_at = $1 WHERE id = $2
        """, datetime.now(), place_id)

    return RedirectResponse(url=f"/places/{place_id}", status_code=303)

@app.post("/places/{place_id}/upload-photo")
async def upload_place_photo(request: Request, place_id: str, photo: UploadFile = File(...)):
    """Загрузить новое фото в галерею"""
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    allowed_types = ["image/jpeg", "image/png", "image/webp", "image/gif"]
    if photo.content_type not in allowed_types:
        return RedirectResponse(url=f"/places/{place_id}?error=invalid_type", status_code=303)

    ext = photo.filename.split(".")[-1] if "." in photo.filename else "jpg"
    filename = f"{place_id}_{uuid.uuid4().hex[:8]}.{ext}"
    file_path = os.path.join(UPLOAD_DIR, filename)

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(photo.file, buffer)
    except Exception as e:
        return RedirectResponse(url=f"/places/{place_id}?error=upload_failed", status_code=303)

    photo_url = f"/uploads/{filename}"
    async with db_pool.acquire() as conn:
        # Получаем максимальный sort_order
        max_order = await conn.fetchval(
            "SELECT COALESCE(MAX(sort_order), -1) FROM place_photos WHERE place_id = $1", place_id
        )
        # Добавляем в таблицу place_photos
        await conn.execute("""
            INSERT INTO place_photos (place_id, photo_url, sort_order, created_at)
            VALUES ($1, $2, $3, $4)
        """, place_id, photo_url, max_order + 1, datetime.now())

        # Также обновляем основное фото если его нет
        current_main = await conn.fetchval("SELECT photo_url FROM places WHERE id = $1", place_id)
        if not current_main:
            await conn.execute(
                "UPDATE places SET photo_url = $1, updated_at = $2 WHERE id = $3",
                photo_url, datetime.now(), place_id
            )

    return RedirectResponse(url=f"/places/{place_id}", status_code=303)

@app.post("/places/{place_id}/photos/{photo_id}/delete")
async def delete_gallery_photo(request: Request, place_id: str, photo_id: int):
    """Удалить фото из галереи"""
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        photo = await conn.fetchrow(
            "SELECT photo_url FROM place_photos WHERE id = $1 AND place_id = $2", photo_id, place_id
        )
        if photo and photo['photo_url'].startswith("/uploads/"):
            try:
                file_path = f"/app{photo['photo_url']}"
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception:
                pass

        await conn.execute("DELETE FROM place_photos WHERE id = $1", photo_id)

        # Если это было основное фото, обновляем на следующее
        main_photo = await conn.fetchval("SELECT photo_url FROM places WHERE id = $1", place_id)
        if photo and main_photo == photo['photo_url']:
            next_photo = await conn.fetchval(
                "SELECT photo_url FROM place_photos WHERE place_id = $1 ORDER BY sort_order LIMIT 1", place_id
            )
            await conn.execute(
                "UPDATE places SET photo_url = $1, updated_at = $2 WHERE id = $3",
                next_photo, datetime.now(), place_id
            )

    return RedirectResponse(url=f"/places/{place_id}", status_code=303)

@app.post("/places/{place_id}/photos/{photo_id}/set-main")
async def set_main_photo(request: Request, place_id: str, photo_id: int):
    """Установить фото как основное"""
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        photo = await conn.fetchrow(
            "SELECT photo_url FROM place_photos WHERE id = $1 AND place_id = $2", photo_id, place_id
        )
        if photo:
            await conn.execute(
                "UPDATE places SET photo_url = $1, updated_at = $2 WHERE id = $3",
                photo['photo_url'], datetime.now(), place_id
            )

    return RedirectResponse(url=f"/places/{place_id}", status_code=303)

@app.post("/places/{place_id}/photos/{photo_id}/move")
async def move_photo(request: Request, place_id: str, photo_id: int, direction: str = Form(...)):
    """Переместить фото вверх или вниз"""
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        current = await conn.fetchrow(
            "SELECT id, sort_order FROM place_photos WHERE id = $1 AND place_id = $2", photo_id, place_id
        )
        if not current:
            return RedirectResponse(url=f"/places/{place_id}", status_code=303)

        if direction == "up":
            neighbor = await conn.fetchrow("""
                SELECT id, sort_order FROM place_photos
                WHERE place_id = $1 AND sort_order < $2
                ORDER BY sort_order DESC LIMIT 1
            """, place_id, current['sort_order'])
        else:
            neighbor = await conn.fetchrow("""
                SELECT id, sort_order FROM place_photos
                WHERE place_id = $1 AND sort_order > $2
                ORDER BY sort_order ASC LIMIT 1
            """, place_id, current['sort_order'])

        if neighbor:
            # Меняем местами
            await conn.execute(
                "UPDATE place_photos SET sort_order = $1 WHERE id = $2",
                neighbor['sort_order'], current['id']
            )
            await conn.execute(
                "UPDATE place_photos SET sort_order = $1 WHERE id = $2",
                current['sort_order'], neighbor['id']
            )

    return RedirectResponse(url=f"/places/{place_id}", status_code=303)

# === Reviews Moderation ===

@app.get("/reviews", response_class=HTMLResponse)
async def reviews_list(request: Request, status: str = "pending"):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        reviews = await conn.fetch("""
            SELECT r.id, r.text, r.rating, r.status, r.created_at, r.moderated_at, r.admin_comment,
                   u.user_id, u.username, u.first_name,
                   p.name as place_name, p.id as place_id
            FROM reviews r
            JOIN users u ON r.user_id = u.user_id
            JOIN places p ON r.place_id = p.id
            WHERE r.status = $1
            ORDER BY r.created_at DESC
        """, status)

        stats = await conn.fetchrow("""
            SELECT
                COUNT(*) FILTER (WHERE status = 'pending') as pending,
                COUNT(*) FILTER (WHERE status = 'approved') as approved,
                COUNT(*) FILTER (WHERE status = 'rejected') as rejected
            FROM reviews
        """)

    return templates.TemplateResponse("reviews.html", {
        "request": request,
        "reviews": reviews,
        "current_status": status,
        "stats": dict(stats)
    })

@app.post("/reviews/{review_id}/approve")
async def approve_review(request: Request, review_id: int):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE reviews SET status = 'approved', moderated_at = $1 WHERE id = $2
        """, datetime.now(), review_id)

    return RedirectResponse(url="/reviews?status=pending", status_code=303)

@app.post("/reviews/{review_id}/reject")
async def reject_review(request: Request, review_id: int, admin_comment: str = Form(None)):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE reviews SET status = 'rejected', moderated_at = $1, admin_comment = $2 WHERE id = $3
        """, datetime.now(), admin_comment, review_id)

    return RedirectResponse(url="/reviews?status=pending", status_code=303)

# === Partners Management ===

@app.get("/partners", response_class=HTMLResponse)
async def partners_list(request: Request):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        partners = await conn.fetch("""
            SELECT id, name, short_name, emoji, category, rating, active, featured, created_at
            FROM partners
            ORDER BY featured DESC, name
        """)

        # Получаем количество предложений для каждого партнёра
        for i, partner in enumerate(partners):
            offers_count = await conn.fetchval(
                "SELECT COUNT(*) FROM partner_offers WHERE partner_id = $1", partner['id']
            )
            partners[i] = dict(partner)
            partners[i]['offers_count'] = offers_count

    return templates.TemplateResponse("partners.html", {
        "request": request,
        "partners": partners
    })

@app.get("/partners/new", response_class=HTMLResponse)
async def new_partner_form(request: Request):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    return templates.TemplateResponse("partner_new.html", {
        "request": request
    })

@app.post("/partners/create")
async def create_partner(
    request: Request,
    id: str = Form(...),
    name: str = Form(...),
    short_name: str = Form(None),
    emoji: str = Form("🏪"),
    category: str = Form(None),
    rating: float = Form(5.0),
    address: str = Form(None),
    phone: str = Form(None),
    website: str = Form(None),
    instagram: str = Form(None),
    description: str = Form(None),
    team_info: str = Form(None),
    working_hours: str = Form(None),
    photo_url: str = Form(None),
    active: str = Form(None),
    featured: str = Form(None)
):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    is_active = active == "true"
    is_featured = featured == "true"

    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO partners (id, name, short_name, emoji, category, rating, address, phone, website, instagram, description, team_info, working_hours, photo_url, active, featured, created_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17)
        """, id, name, short_name, emoji, category, rating, address, phone, website, instagram, description, team_info, working_hours, photo_url, is_active, is_featured, datetime.now())

    return RedirectResponse(url=f"/partners/{id}", status_code=303)

@app.get("/partners/{partner_id}", response_class=HTMLResponse)
async def partner_detail(request: Request, partner_id: str):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        partner = await conn.fetchrow("""
            SELECT * FROM partners WHERE id = $1
        """, partner_id)

        if not partner:
            raise HTTPException(status_code=404, detail="Партнёр не найден")

        offers = await conn.fetch("""
            SELECT * FROM partner_offers WHERE partner_id = $1 ORDER BY sort_order
        """, partner_id)

    return templates.TemplateResponse("partner_detail.html", {
        "request": request,
        "partner": dict(partner),
        "offers": [dict(o) for o in offers]
    })

@app.post("/partners/{partner_id}/update")
async def update_partner(
    request: Request,
    partner_id: str,
    name: str = Form(...),
    short_name: str = Form(None),
    emoji: str = Form("🏪"),
    category: str = Form(None),
    rating: float = Form(5.0),
    address: str = Form(None),
    phone: str = Form(None),
    website: str = Form(None),
    instagram: str = Form(None),
    description: str = Form(None),
    team_info: str = Form(None),
    working_hours: str = Form(None),
    photo_url: str = Form(None),
    active: str = Form(None),
    featured: str = Form(None)
):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    is_active = active == "true"
    is_featured = featured == "true"

    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE partners SET
                name = $1, short_name = $2, emoji = $3, category = $4, rating = $5,
                address = $6, phone = $7, website = $8, instagram = $9, description = $10,
                team_info = $11, working_hours = $12, photo_url = $13, active = $14, featured = $15,
                updated_at = $16
            WHERE id = $17
        """, name, short_name, emoji, category, rating, address, phone, website, instagram, description, team_info, working_hours, photo_url, is_active, is_featured, datetime.now(), partner_id)

    return RedirectResponse(url=f"/partners/{partner_id}", status_code=303)

@app.post("/partners/{partner_id}/delete")
async def delete_partner(request: Request, partner_id: str):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        await conn.execute("DELETE FROM partners WHERE id = $1", partner_id)

    return RedirectResponse(url="/partners", status_code=303)

# === Partner Offers Management ===

@app.get("/partners/{partner_id}/offers/new", response_class=HTMLResponse)
async def new_offer_form(request: Request, partner_id: str):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        partner = await conn.fetchrow("SELECT id, name FROM partners WHERE id = $1", partner_id)
        if not partner:
            raise HTTPException(status_code=404, detail="Партнёр не найден")

    return templates.TemplateResponse("offer_new.html", {
        "request": request,
        "partner": dict(partner)
    })

@app.post("/partners/{partner_id}/offers/create")
async def create_offer(
    request: Request,
    partner_id: str,
    id: str = Form(...),
    title: str = Form(...),
    emoji: str = Form("🎁"),
    description: str = Form(None),
    for_who: str = Form(None),
    how_to: str = Form(None),
    promo_code: str = Form(None),
    badge: str = Form(None),
    discount_percent: int = Form(None),
    is_top: str = Form(None),
    is_new: str = Form(None),
    active: str = Form(None),
    sort_order: int = Form(0)
):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO partner_offers (id, partner_id, title, emoji, description, for_who, how_to, promo_code, badge, discount_percent, is_top, is_new, active, sort_order, created_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
        """, id, partner_id, title, emoji, description, for_who, how_to, promo_code, badge, discount_percent, is_top == "true", is_new == "true", active == "true", sort_order, datetime.now())

    return RedirectResponse(url=f"/partners/{partner_id}", status_code=303)

@app.get("/partners/{partner_id}/offers/{offer_id}", response_class=HTMLResponse)
async def offer_detail(request: Request, partner_id: str, offer_id: str):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        partner = await conn.fetchrow("SELECT id, name FROM partners WHERE id = $1", partner_id)
        if not partner:
            raise HTTPException(status_code=404, detail="Партнёр не найден")

        offer = await conn.fetchrow("SELECT * FROM partner_offers WHERE id = $1 AND partner_id = $2", offer_id, partner_id)
        if not offer:
            raise HTTPException(status_code=404, detail="Предложение не найдено")

    return templates.TemplateResponse("offer_detail.html", {
        "request": request,
        "partner": dict(partner),
        "offer": dict(offer)
    })

@app.post("/partners/{partner_id}/offers/{offer_id}/update")
async def update_offer(
    request: Request,
    partner_id: str,
    offer_id: str,
    title: str = Form(...),
    emoji: str = Form("🎁"),
    description: str = Form(None),
    for_who: str = Form(None),
    how_to: str = Form(None),
    promo_code: str = Form(None),
    badge: str = Form(None),
    discount_percent: int = Form(None),
    is_top: str = Form(None),
    is_new: str = Form(None),
    active: str = Form(None),
    sort_order: int = Form(0)
):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE partner_offers SET
                title = $1, emoji = $2, description = $3, for_who = $4, how_to = $5,
                promo_code = $6, badge = $7, discount_percent = $8, is_top = $9, is_new = $10,
                active = $11, sort_order = $12, updated_at = $13
            WHERE id = $14 AND partner_id = $15
        """, title, emoji, description, for_who, how_to, promo_code, badge, discount_percent, is_top == "true", is_new == "true", active == "true", sort_order, datetime.now(), offer_id, partner_id)

    return RedirectResponse(url=f"/partners/{partner_id}/offers/{offer_id}", status_code=303)

@app.post("/partners/{partner_id}/offers/{offer_id}/delete")
async def delete_offer(request: Request, partner_id: str, offer_id: str):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        await conn.execute("DELETE FROM partner_offers WHERE id = $1 AND partner_id = $2", offer_id, partner_id)

    return RedirectResponse(url=f"/partners/{partner_id}", status_code=303)

# === Partner Applications ===

@app.get("/applications", response_class=HTMLResponse)
async def applications_list(request: Request, status: str = "pending"):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        applications = await conn.fetch("""
            SELECT id, user_id, username, first_name, business_name, category,
                   offer_description, contact_info, status, admin_comment, created_at, processed_at
            FROM partner_applications
            WHERE status = $1
            ORDER BY created_at DESC
        """, status)

        stats = await conn.fetchrow("""
            SELECT
                COUNT(*) FILTER (WHERE status = 'pending') as pending,
                COUNT(*) FILTER (WHERE status = 'approved') as approved,
                COUNT(*) FILTER (WHERE status = 'rejected') as rejected
            FROM partner_applications
        """)

    return templates.TemplateResponse("applications.html", {
        "request": request,
        "applications": applications,
        "current_status": status,
        "stats": dict(stats)
    })

@app.post("/applications/{app_id}/approve")
async def approve_application(request: Request, app_id: int):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE partner_applications SET status = 'approved', processed_at = $1 WHERE id = $2
        """, datetime.now(), app_id)

    return RedirectResponse(url="/applications?status=pending", status_code=303)

@app.post("/applications/{app_id}/reject")
async def reject_application(request: Request, app_id: int, admin_comment: str = Form(None)):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE partner_applications SET status = 'rejected', processed_at = $1, admin_comment = $2 WHERE id = $3
        """, datetime.now(), admin_comment, app_id)

    return RedirectResponse(url="/applications?status=pending", status_code=303)

# === Settings Routes ===

@app.get("/settings", response_class=HTMLResponse)
async def settings_page(request: Request):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        rows = await conn.fetch("SELECT key, value, description, updated_at FROM bot_settings ORDER BY key")
        settings = [dict(row) for row in rows]

    return templates.TemplateResponse("settings.html", {
        "request": request,
        "settings": settings
    })

@app.get("/settings/{key}", response_class=HTMLResponse)
async def setting_detail(request: Request, key: str):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("SELECT key, value, description, updated_at FROM bot_settings WHERE key = $1", key)
        if not row:
            raise HTTPException(status_code=404, detail="Настройка не найдена")
        setting = dict(row)

    return templates.TemplateResponse("setting_detail.html", {
        "request": request,
        "setting": setting
    })

@app.post("/settings/{key}/update")
async def update_setting(request: Request, key: str, value: str = Form(...)):
    if not request.cookies.get("authenticated"):
        return RedirectResponse(url="/")

    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE bot_settings SET value = $1, updated_at = $2 WHERE key = $3
        """, value, datetime.now(), key)

    return RedirectResponse(url="/settings", status_code=303)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
