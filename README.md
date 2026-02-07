# 🏢 FrankfurtPass Telegram Bot

Telegram-бот для помощи владельцам Frankfurt-Pass с информацией о скидках и льготах во Франкфурте-на-Майне.

## 📋 Возможности

### Для пользователей:
- 🏛️ Музеи со скидками и бесплатным входом
- 🎭 Театры и кино
- 📚 Библиотеки и образовательные программы
- 🛒 Социальные магазины
- 🥫 Продуктовые банки (Tafel)
- 🏢 Городские услуги (зоопарк, бассейны и т.д.)
- 💡 Консультации и помощь
- ⭐ Избранные места
- 🔍 Поиск по названию

### Для администраторов:
- 📊 Панель управления с статистикой
- 📍 Редактирование информации о местах
- 👥 Управление пользователями
- 📈 Аналитика использования

## 🚀 Быстрый старт

### Требования
- VPS/сервер с Linux (Ubuntu 20.04+ или Debian 11+)
- Docker и Docker Compose
- Telegram Bot Token от @BotFather

### 1. Подготовка

```bash
# Установите Docker (если еще не установлен)
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Установите Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Проверьте установку
docker --version
docker-compose --version
```

### 2. Клонирование проекта

```bash
# Загрузите все файлы проекта на ваш сервер
cd /opt
git clone <your-repo> frankfurtpass-bot
cd frankfurtpass-bot

# ИЛИ скопируйте файлы вручную через scp/sftp
```

### 3. Настройка

```bash
# Скопируйте пример конфигурации
cp .env.example .env

# Отредактируйте .env файл
nano .env
```

Заполните следующие параметры:

```env
# Получите токен у @BotFather в Telegram
BOT_TOKEN=your_bot_token_here

# Смените пароли от базы данных
POSTGRES_PASSWORD=your_strong_password_here

# Узнайте свой Telegram ID у бота @userinfobot
ADMIN_USER_IDS=123456789

# Данные для входа в админ-панель
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your_admin_password_here
```

### 4. Загрузка данных

Убедитесь, что файл `Копия_FrankfurtPassBot.xlsx` находится в корне проекта.

### 5. Запуск

```bash
# Запуск всех сервисов
docker-compose up -d

# Импорт данных из Excel (один раз)
docker-compose run --rm data_importer

# Проверка логов
docker-compose logs -f bot
docker-compose logs -f admin
```

## 📁 Структура проекта

```
frankfurtpass-bot/
├── docker-compose.yml       # Главная конфигурация Docker
├── .env                      # Переменные окружения (создайте из .env.example)
├── Копия_FrankfurtPassBot.xlsx  # Данные для импорта
│
├── bot/                      # Telegram бот
│   ├── Dockerfile
│   ├── requirements.txt
│   └── main.py
│
├── admin/                    # Админ-панель
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py
│   └── templates/           # HTML шаблоны
│
└── database/                 # База данных
    ├── init.sql             # SQL схема
    ├── import_data.py       # Скрипт импорта
    └── Dockerfile.importer
```

## 🔧 Управление

### Основные команды

```bash
# Запуск сервисов
docker-compose up -d

# Остановка
docker-compose down

# Перезапуск
docker-compose restart

# Просмотр логов
docker-compose logs -f bot
docker-compose logs -f admin
docker-compose logs -f db

# Обновление данных из Excel
docker-compose run --rm data_importer

# Резервное копирование БД
docker-compose exec db pg_dump -U botuser frankfurtpass > backup.sql

# Восстановление БД
docker-compose exec -T db psql -U botuser frankfurtpass < backup.sql
```

### Обновление бота

```bash
# Остановить бота
docker-compose stop bot

# Внести изменения в код
nano bot/main.py

# Пересобрать и запустить
docker-compose build bot
docker-compose up -d bot
```

## 🌐 Доступ к сервисам

После запуска:

- **Telegram Bot**: Найдите вашего бота в Telegram по имени
- **Админ-панель**: `http://your-server-ip:8080`
- **PostgreSQL**: `your-server-ip:5432` (порт закройте в firewall!)

## 🔒 Безопасность

### Важно!

1. **Смените все пароли** в `.env` файле
2. **Закройте порт PostgreSQL** (5432) в firewall:
   ```bash
   sudo ufw deny 5432
   sudo ufw allow 8080
   ```
3. **Используйте HTTPS** для админ-панели (настройте nginx с Let's Encrypt)
4. **Регулярно делайте резервные копии** базы данных

### Настройка HTTPS (рекомендуется)

```bash
# Установите nginx
sudo apt install nginx certbot python3-certbot-nginx

# Создайте конфиг nginx
sudo nano /etc/nginx/sites-available/frankfurtpass-admin

# Добавьте:
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}

# Активируйте
sudo ln -s /etc/nginx/sites-available/frankfurtpass-admin /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx

# Получите SSL сертификат
sudo certbot --nginx -d your-domain.com
```

## 📊 Мониторинг

### Проверка работы

```bash
# Статус контейнеров
docker-compose ps

# Использование ресурсов
docker stats

# Здоровье БД
docker-compose exec db pg_isready -U botuser
```

### Логирование

Логи хранятся в Docker и доступны через:
```bash
docker-compose logs -f --tail=100 bot
```

Для постоянного хранения настройте volume для логов.

## 🆘 Решение проблем

### Бот не отвечает
```bash
# Проверьте логи
docker-compose logs bot

# Перезапустите
docker-compose restart bot
```

### Ошибка подключения к БД
```bash
# Проверьте статус БД
docker-compose ps db
docker-compose logs db

# Проверьте соединение
docker-compose exec db pg_isready -U botuser
```

### Данные не импортировались
```bash
# Запустите импорт с выводом
docker-compose run --rm data_importer

# Проверьте данные в БД
docker-compose exec db psql -U botuser -d frankfurtpass -c "SELECT COUNT(*) FROM places;"
```

### Админ-панель недоступна
```bash
# Проверьте логи
docker-compose logs admin

# Проверьте порт
sudo netstat -tulpn | grep 8080

# Проверьте firewall
sudo ufw status
```

## 📝 Разработка

### Локальная разработка

```bash
# Установите зависимости локально
cd bot
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или venv\Scripts\activate  # Windows
pip install -r requirements.txt

# Запустите только БД
docker-compose up -d db

# Запустите бота локально
python main.py
```

### Добавление новых функций

1. Внесите изменения в код
2. Протестируйте локально
3. Пересоберите Docker образ
4. Обновите на сервере

## 🔄 Обновление данных

Для обновления информации о местах:

1. Отредактируйте Excel файл
2. Загрузите его на сервер
3. Запустите импорт:
   ```bash
   docker-compose run --rm data_importer
   ```

Данные обновятся без перезапуска бота.

## 📞 Поддержка

При возникновении проблем:
1. Проверьте логи: `docker-compose logs`
2. Изучите раздел "Решение проблем"
3. Проверьте конфигурацию в `.env`

## 📜 Лицензия

MIT License

## 🙏 Благодарности

Создано для помощи владельцам Frankfurt-Pass во Франкфурте-на-Майне.
