import pandas as pd
import psycopg2
import os
import sys
from datetime import datetime

# Настройки подключения к БД
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'db'),
    'port': os.getenv('DB_PORT', '5432'),
    'database': os.getenv('DB_NAME', 'frankfurtpass'),
    'user': os.getenv('DB_USER', 'botuser'),
    'password': os.getenv('DB_PASSWORD', 'changeme123')
}

EXCEL_FILE = '/data/import.xlsx'

def connect_db():
    """Подключение к БД с повторными попытками"""
    import time
    max_retries = 10
    for attempt in range(max_retries):
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            print(f"✓ Подключение к БД успешно установлено")
            return conn
        except psycopg2.OperationalError as e:
            if attempt < max_retries - 1:
                print(f"Попытка {attempt + 1}/{max_retries}: БД недоступна, ожидание 3 сек...")
                time.sleep(3)
            else:
                print(f"✗ Не удалось подключиться к БД после {max_retries} попыток")
                raise

def import_categories(conn, df):
    """Импорт категорий"""
    cursor = conn.cursor()
    imported = 0
    
    for _, row in df.iterrows():
        try:
            cursor.execute("""
                INSERT INTO categories (id, name, display_name, callback_data, description, active, "order")
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    name = EXCLUDED.name,
                    display_name = EXCLUDED.display_name,
                    callback_data = EXCLUDED.callback_data,
                    description = EXCLUDED.description,
                    active = EXCLUDED.active,
                    "order" = EXCLUDED."order"
            """, (
                row['id'],
                row['name'],
                row['display_name'],
                row['callback_data'],
                row.get('description'),
                row.get('active', True),
                row.get('order', 0)
            ))
            imported += 1
        except Exception as e:
            print(f"Ошибка при импорте категории {row.get('id')}: {e}")
    
    conn.commit()
    cursor.close()
    print(f"✓ Импортировано категорий: {imported}")

def import_subcategories(conn, sheet_name, df, category_id=None):
    """Импорт подкатегорий"""
    cursor = conn.cursor()
    imported = 0
    
    for _, row in df.iterrows():
        try:
            cursor.execute("""
                INSERT INTO subcategories (id, name, display_name, callback_data, category, active, "order")
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    name = EXCLUDED.name,
                    display_name = EXCLUDED.display_name,
                    callback_data = EXCLUDED.callback_data,
                    category = EXCLUDED.category,
                    active = EXCLUDED.active,
                    "order" = EXCLUDED."order"
            """, (
                row['id'],
                row['name'],
                row['display_name'],
                row['callback_data'],
                row.get('category', category_id),
                row.get('active', True),
                row.get('order', 0)
            ))
            imported += 1
        except Exception as e:
            print(f"Ошибка при импорте подкатегории {row.get('id')}: {e}")
    
    conn.commit()
    cursor.close()
    print(f"✓ Импортировано подкатегорий из '{sheet_name}': {imported}")

def import_places(conn, df):
    """Импорт мест с подробной информацией"""
    cursor = conn.cursor()
    imported = 0
    
    for _, row in df.iterrows():
        if pd.isna(row.get('id')):
            continue
            
        try:
            cursor.execute("""
                INSERT INTO places (
                    id, emoji, name, frankfurt_pass_conditions, description,
                    address, working_hours, transport, phone, website,
                    maps_link, photo_url, additional_info, full_text, active
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    emoji = EXCLUDED.emoji,
                    name = EXCLUDED.name,
                    frankfurt_pass_conditions = EXCLUDED.frankfurt_pass_conditions,
                    description = EXCLUDED.description,
                    address = EXCLUDED.address,
                    working_hours = EXCLUDED.working_hours,
                    transport = EXCLUDED.transport,
                    phone = EXCLUDED.phone,
                    website = EXCLUDED.website,
                    maps_link = EXCLUDED.maps_link,
                    photo_url = EXCLUDED.photo_url,
                    additional_info = EXCLUDED.additional_info,
                    full_text = EXCLUDED.full_text,
                    active = EXCLUDED.active
            """, (
                row['id'],
                row.get('emoji'),
                row['name'],
                row.get('frankfurt_pass_conditions'),
                row.get('description'),
                row.get('address'),
                row.get('working_hours'),
                row.get('transport'),
                row.get('phone'),
                row.get('website'),
                row.get('maps_link'),
                row.get('photo_url'),
                row.get('additional_info'),
                row.get('full_text'),
                True
            ))
            imported += 1
        except Exception as e:
            print(f"Ошибка при импорте места {row.get('id')}: {e}")
    
    conn.commit()
    cursor.close()
    print(f"✓ Импортировано мест: {imported}")

def main():
    print("=" * 60)
    print("ИМПОРТ ДАННЫХ FRANKFURTPASS BOT")
    print("=" * 60)
    
    if not os.path.exists(EXCEL_FILE):
        print(f"✗ Файл {EXCEL_FILE} не найден!")
        sys.exit(1)
    
    print(f"✓ Файл найден: {EXCEL_FILE}")
    
    # Подключение к БД
    conn = connect_db()
    
    try:
        # Чтение всех листов Excel
        print("\n📊 Чтение данных из Excel...")
        all_sheets = pd.read_excel(EXCEL_FILE, sheet_name=None)
        
        # Импорт категорий
        if 'Категории' in all_sheets:
            print("\n1️⃣ Импорт категорий...")
            import_categories(conn, all_sheets['Категории'])
        
        # Импорт подкатегорий из разных листов
        subcategory_sheets = {
            'Музеи': 'museums',
            'Театры': 'theaters',
            'Библиотеки': 'libraries',
            'Соц.магазины': 'social_shops',
            'Продукт.банки': 'food_banks',
            'Гор.услуги': 'city_services',
            'Консультации': 'consultations'
        }
        
        print("\n2️⃣ Импорт подкатегорий...")
        for sheet_name, category_id in subcategory_sheets.items():
            if sheet_name in all_sheets:
                import_subcategories(conn, sheet_name, all_sheets[sheet_name], category_id)
        
        # Импорт подробной информации о местах
        if 'Подробная информация' in all_sheets:
            print("\n3️⃣ Импорт подробной информации о местах...")
            import_places(conn, all_sheets['Подробная информация'])
        
        print("\n" + "=" * 60)
        print("✓ ИМПОРТ ЗАВЕРШЕН УСПЕШНО!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Ошибка при импорте: {e}")
        conn.rollback()
        sys.exit(1)
    finally:
        conn.close()

if __name__ == '__main__':
    main()
