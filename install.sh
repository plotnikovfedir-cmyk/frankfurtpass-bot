#!/bin/bash
# Скрипт автоматической установки FrankfurtPass Bot на чистый сервер Ubuntu/Debian

set -e  # Остановка при ошибке

echo "=================================================="
echo "🚀 Установка FrankfurtPass Bot"
echo "=================================================="
echo ""

# Проверка прав root
if [ "$EUID" -ne 0 ]; then 
    echo "❌ Запустите скрипт с правами root: sudo bash install.sh"
    exit 1
fi

# Обновление системы
echo "📦 Обновление системы..."
apt-get update -qq
apt-get upgrade -y -qq

# Установка необходимых пакетов
echo "📦 Установка необходимых пакетов..."
apt-get install -y -qq \
    apt-transport-https \
    ca-certificates \
    curl \
    gnupg \
    lsb-release \
    git \
    ufw

# Установка Docker
echo "🐳 Установка Docker..."
if ! command -v docker &> /dev/null; then
    curl -fsSL https://get.docker.com -o get-docker.sh
    sh get-docker.sh
    rm get-docker.sh
    echo "✓ Docker установлен"
else
    echo "✓ Docker уже установлен"
fi

# Установка Docker Compose
echo "🐳 Установка Docker Compose..."
if ! command -v docker-compose &> /dev/null; then
    curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" \
        -o /usr/local/bin/docker-compose
    chmod +x /usr/local/bin/docker-compose
    echo "✓ Docker Compose установлен"
else
    echo "✓ Docker Compose уже установлен"
fi

# Проверка версий
echo ""
echo "📋 Версии установленного ПО:"
docker --version
docker-compose --version

# Настройка firewall
echo ""
echo "🔒 Настройка firewall..."
ufw --force enable
ufw allow OpenSSH
ufw allow 8080/tcp
ufw deny 5432/tcp
echo "✓ Firewall настроен (открыт порт 8080, закрыт порт 5432)"

# Создание директории проекта
PROJECT_DIR="/opt/frankfurtpass-bot"
echo ""
echo "📁 Создание директории проекта: $PROJECT_DIR"
mkdir -p $PROJECT_DIR
cd $PROJECT_DIR

# Проверка наличия .env
if [ ! -f ".env" ]; then
    echo ""
    echo "⚙️  Настройка переменных окружения..."
    echo ""
    
    # Запрос Bot Token
    read -p "🤖 Введите Bot Token от @BotFather: " BOT_TOKEN
    
    # Запрос Telegram ID
    read -p "👤 Введите ваш Telegram ID (узнать у @userinfobot): " ADMIN_ID
    
    # Генерация случайных паролей
    DB_PASSWORD=$(openssl rand -base64 32 | tr -d "=+/" | cut -c1-25)
    ADMIN_PASSWORD=$(openssl rand -base64 16 | tr -d "=+/" | cut -c1-16)
    
    # Создание .env файла
    cat > .env << EOF
# Telegram Bot
BOT_TOKEN=$BOT_TOKEN

# Database
POSTGRES_DB=frankfurtpass
POSTGRES_USER=botuser
POSTGRES_PASSWORD=$DB_PASSWORD

# Admin
ADMIN_USER_IDS=$ADMIN_ID
ADMIN_USERNAME=admin
ADMIN_PASSWORD=$ADMIN_PASSWORD
EOF
    
    echo ""
    echo "✓ Файл .env создан"
    echo ""
    echo "📝 ВАЖНО! Сохраните эти данные:"
    echo "   Админ-панель:"
    echo "   - Логин: admin"
    echo "   - Пароль: $ADMIN_PASSWORD"
    echo ""
    echo "   БД:"
    echo "   - Пароль: $DB_PASSWORD"
    echo ""
else
    echo "✓ Файл .env уже существует"
fi

# Проверка наличия Excel файла
if [ ! -f "Копия_FrankfurtPassBot.xlsx" ]; then
    echo ""
    echo "⚠️  ВНИМАНИЕ: Файл 'Копия_FrankfurtPassBot.xlsx' не найден!"
    echo "   Загрузите его в директорию $PROJECT_DIR"
    echo "   Например: scp Копия_FrankfurtPassBot.xlsx user@server:$PROJECT_DIR/"
    echo ""
    read -p "Нажмите Enter после загрузки файла..."
fi

# Запуск контейнеров
echo ""
echo "🚀 Запуск сервисов..."
docker-compose up -d

# Ожидание запуска БД
echo "⏳ Ожидание запуска базы данных..."
sleep 10

# Импорт данных
if [ -f "Копия_FrankfurtPassBot.xlsx" ]; then
    echo ""
    echo "📊 Импорт данных из Excel..."
    docker-compose run --rm data_importer
else
    echo "⚠️  Пропущен импорт данных (файл не найден)"
fi

# Проверка статуса
echo ""
echo "📊 Статус контейнеров:"
docker-compose ps

# Получение IP сервера
SERVER_IP=$(curl -s ifconfig.me)

echo ""
echo "=================================================="
echo "✅ Установка завершена!"
echo "=================================================="
echo ""
echo "🤖 Telegram Bot запущен"
echo "   Найдите вашего бота в Telegram и напишите /start"
echo ""
echo "🌐 Админ-панель доступна по адресу:"
echo "   http://$SERVER_IP:8080"
echo ""
echo "📋 Полезные команды:"
echo "   docker-compose logs -f bot       # Логи бота"
echo "   docker-compose logs -f admin     # Логи админки"
echo "   docker-compose restart           # Перезапуск"
echo "   docker-compose down              # Остановка"
echo ""
echo "📖 Документация: README.md, QUICKSTART.md, ARCHITECTURE.md"
echo ""
echo "🔒 Не забудьте настроить HTTPS для админ-панели!"
echo "   См. раздел 'Настройка HTTPS' в README.md"
echo ""
echo "=================================================="
