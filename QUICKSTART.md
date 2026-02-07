# 🚀 Быстрый старт - 5 минут

## Шаг 1: Получите Bot Token
1. Напишите [@BotFather](https://t.me/botfather) в Telegram
2. Отправьте `/newbot`
3. Следуйте инструкциям
4. Скопируйте полученный токен

## Шаг 2: Узнайте свой Telegram ID
1. Напишите [@userinfobot](https://t.me/userinfobot)
2. Скопируйте ваш User ID (число)

## Шаг 3: Настройте .env
```bash
cp .env.example .env
nano .env
```

Вставьте:
- `BOT_TOKEN` - токен от BotFather
- `ADMIN_USER_IDS` - ваш Telegram ID
- Смените все пароли на свои

## Шаг 4: Запустите!
```bash
# Запуск всех сервисов
docker-compose up -d

# Импорт данных (ВАЖНО - один раз)
docker-compose run --rm data_importer

# Проверьте логи
docker-compose logs -f bot
```

## Шаг 5: Проверьте работу
1. Найдите вашего бота в Telegram
2. Отправьте `/start`
3. Откройте админ-панель: `http://your-server-ip:8080`
   - Логин: `admin`
   - Пароль: из `.env`

## ✅ Готово!

### Полезные команды:
```bash
# Остановка
docker-compose down

# Перезапуск
docker-compose restart

# Логи
docker-compose logs -f

# Резервная копия БД
docker-compose exec db pg_dump -U botuser frankfurtpass > backup.sql
```

### 🆘 Что-то не работает?
1. Проверьте логи: `docker-compose logs bot`
2. Убедитесь что все сервисы запущены: `docker-compose ps`
3. Проверьте `.env` файл
4. Смотрите подробную документацию в README.md

---

**📞 Важно**: Не забудьте закрыть порт PostgreSQL (5432) в firewall!
```bash
sudo ufw deny 5432
sudo ufw allow 8080
```
