# 📝 Шпаргалка по командам

## Установка

```bash
# Быстрая установка на чистый сервер
sudo bash install.sh

# Ручная установка
cp .env.example .env
nano .env  # Настройте переменные
docker-compose up -d
docker-compose run --rm data_importer
```

## Управление сервисами

```bash
# Запуск всех сервисов
docker-compose up -d

# Остановка всех сервисов
docker-compose down

# Перезапуск всех сервисов
docker-compose restart

# Перезапуск конкретного сервиса
docker-compose restart bot
docker-compose restart admin

# Остановка конкретного сервиса
docker-compose stop bot

# Запуск остановленного сервиса
docker-compose start bot
```

## Просмотр логов

```bash
# Логи всех сервисов
docker-compose logs -f

# Логи конкретного сервиса
docker-compose logs -f bot
docker-compose logs -f admin
docker-compose logs -f db

# Последние 100 строк
docker-compose logs --tail=100 bot

# Логи за последний час
docker-compose logs --since 1h bot
```

## Статус и мониторинг

```bash
# Статус всех контейнеров
docker-compose ps

# Использование ресурсов
docker stats

# Проверка здоровья БД
docker-compose exec db pg_isready -U botuser

# Подключение к БД
docker-compose exec db psql -U botuser -d frankfurtpass
```

## Работа с данными

```bash
# Импорт данных из Excel
docker-compose run --rm data_importer

# Экспорт данных в SQL
docker-compose exec db pg_dump -U botuser frankfurtpass > backup.sql

# Восстановление из SQL
docker-compose exec -T db psql -U botuser frankfurtpass < backup.sql

# Просмотр таблиц
docker-compose exec db psql -U botuser -d frankfurtpass -c "\dt"

# Подсчет записей
docker-compose exec db psql -U botuser -d frankfurtpass -c "SELECT COUNT(*) FROM places;"
```

## Обновление

```bash
# Обновить код бота
docker-compose stop bot
# Внести изменения в bot/main.py
docker-compose build bot
docker-compose up -d bot

# Обновить админку
docker-compose stop admin
# Внести изменения
docker-compose build admin
docker-compose up -d admin

# Пересобрать все
docker-compose build
docker-compose up -d
```

## Резервное копирование

```bash
# Полный бэкап БД с датой
docker-compose exec db pg_dump -U botuser frankfurtpass > \
    backup_$(date +%Y%m%d_%H%M%S).sql

# Бэкап только данных (без схемы)
docker-compose exec db pg_dump -U botuser --data-only frankfurtpass > data_backup.sql

# Бэкап только схемы
docker-compose exec db pg_dump -U botuser --schema-only frankfurtpass > schema_backup.sql

# Автоматический ежедневный бэкап (добавить в crontab)
0 3 * * * cd /opt/frankfurtpass-bot && \
    docker-compose exec -T db pg_dump -U botuser frankfurtpass > \
    /opt/backups/db_$(date +\%Y\%m\%d).sql
```

## Очистка

```bash
# Остановить и удалить контейнеры
docker-compose down

# Удалить все (включая volumes - ОСТОРОЖНО!)
docker-compose down -v

# Очистить неиспользуемые Docker образы
docker system prune -a

# Очистить логи Docker
truncate -s 0 /var/lib/docker/containers/*/*-json.log
```

## Отладка

```bash
# Войти в контейнер бота
docker-compose exec bot /bin/bash

# Войти в контейнер БД
docker-compose exec db /bin/bash

# Запустить бота в режиме отладки
docker-compose stop bot
docker-compose run --rm bot python main.py

# Проверить переменные окружения
docker-compose exec bot env

# Проверить подключение к БД из бота
docker-compose exec bot python -c "import asyncpg; print('asyncpg работает')"
```

## Безопасность

```bash
# Проверить открытые порты
sudo netstat -tulpn | grep LISTEN

# Проверить firewall
sudo ufw status

# Закрыть порт БД
sudo ufw deny 5432

# Открыть порт админки
sudo ufw allow 8080

# Сменить пароли в .env
nano .env
docker-compose down
docker-compose up -d
```

## SQL запросы

```bash
# Количество пользователей
docker-compose exec db psql -U botuser -d frankfurtpass -c \
    "SELECT COUNT(*) FROM users;"

# Последние 10 пользователей
docker-compose exec db psql -U botuser -d frankfurtpass -c \
    "SELECT user_id, first_name, last_name, created_at FROM users ORDER BY created_at DESC LIMIT 10;"

# Популярные места
docker-compose exec db psql -U botuser -d frankfurtpass -c \
    "SELECT p.name, COUNT(*) as views FROM user_interactions ui 
     JOIN places p ON ui.place_id = p.id 
     WHERE ui.action_type = 'view' 
     GROUP BY p.name ORDER BY views DESC LIMIT 10;"

# Статистика по дням
docker-compose exec db psql -U botuser -d frankfurtpass -c \
    "SELECT DATE(created_at) as date, COUNT(*) as interactions 
     FROM user_interactions 
     GROUP BY DATE(created_at) 
     ORDER BY date DESC LIMIT 7;"
```

## Автозапуск при перезагрузке

```bash
# Docker уже настроен на автозапуск, но можно добавить в crontab
crontab -e

# Добавить строку:
@reboot cd /opt/frankfurtpass-bot && docker-compose up -d
```

## Производительность

```bash
# Просмотр использования ресурсов
docker stats --no-stream

# Ограничить ресурсы контейнера (добавить в docker-compose.yml)
services:
  bot:
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 512M

# Увеличить connection pool БД (в bot/main.py)
db_pool = await asyncpg.create_pool(..., min_size=5, max_size=20)
```

## Мониторинг

```bash
# Установить мониторинг (опционально)
# Prometheus + Grafana
docker-compose -f docker-compose.monitoring.yml up -d

# Проверить alive
curl http://localhost:8080
curl http://your-bot-url/healthz  # если настроен endpoint
```

## Частые проблемы

```bash
# Бот не отвечает
docker-compose logs bot | tail -50
docker-compose restart bot

# БД не запускается
docker-compose logs db
docker-compose down -v  # ОСТОРОЖНО: удалит данные!
docker-compose up -d

# Админка недоступна
docker-compose logs admin
sudo ufw status  # проверить firewall
netstat -tulpn | grep 8080

# Данные не импортировались
ls -la Копия_FrankfurtPassBot.xlsx
docker-compose run --rm data_importer
docker-compose exec db psql -U botuser -d frankfurtpass -c "SELECT COUNT(*) FROM places;"
```

## Полезные алиасы

Добавьте в `~/.bashrc`:

```bash
alias dcup='docker-compose up -d'
alias dcdown='docker-compose down'
alias dclogs='docker-compose logs -f'
alias dcps='docker-compose ps'
alias dcrestart='docker-compose restart'

alias botlogs='docker-compose logs -f bot'
alias adminlogs='docker-compose logs -f admin'
alias dblogs='docker-compose logs -f db'

alias dbconnect='docker-compose exec db psql -U botuser -d frankfurtpass'
alias dbbackup='docker-compose exec db pg_dump -U botuser frankfurtpass > backup_$(date +%Y%m%d).sql'
```

После добавления: `source ~/.bashrc`
