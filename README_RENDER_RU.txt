RENDER: ИНСТРУКЦИЯ ДЛЯ ANDROID

Этот вариант использует Telegram webhook и подходит для Render Web Service.
Это бесплатная развлекательная игра: виртуальные очки не покупаются,
не продаются, не выводятся и не обмениваются на деньги, Stars или NFT.

1) Создай репозиторий на GitHub (New repository).
2) Загрузи туда main.py и requirements.txt из этого архива.
3) Открой https://dashboard.render.com/ и войди через GitHub.
4) Нажми New + -> Web Service -> выбери свой репозиторий.
5) Настройки:
   - Runtime: Python 3
   - Build Command: pip install -r requirements.txt
   - Start Command: python main.py
   - Instance Type: Free
6) В Environment добавь:
   BOT_TOKEN = токен из BotFather
   WEBHOOK_SECRET = длинная случайная строка из латинских букв и цифр
   ADMIN_ID = твой Telegram ID (необязательно; для /stats)
   DB_PATH = game.db
   RENDER_EXTERNAL_URL Render добавляет автоматически для Web Services.
7) Нажми Create Web Service и дождись статуса Live.
8) Открой адрес сервиса Render в браузере. Должен появиться JSON:
   {"status":"ok","bot":"Missed Game Club"}
9) Открой своего Telegram-бота и отправь /start.

ВАЖНЫЕ ОГРАНИЧЕНИЯ БЕСПЛАТНОГО RENDER
- Free Web Service засыпает после 15 минут без входящего трафика.
- После пробуждения запуск может занять около минуты.
- Render может перезапустить бесплатный сервис.
- Файлы на диске сервиса временные: SQLite game.db может исчезнуть при
  перезапуске, пересборке или засыпании. Поэтому этот вариант подходит
  для тестирования, но не для надёжного хранения игрового прогресса.
- Бесплатный Background Worker недоступен; для постоянной работы Render
  предлагает платные вычислительные тарифы.
- Не пытайся обходить ограничения тарифа искусственными проверками/ping.

БЕЗОПАСНОСТЬ
Никогда не публикуй BOT_TOKEN и WEBHOOK_SECRET. Если токен утёк, отзови его
через BotFather и создай новый.
