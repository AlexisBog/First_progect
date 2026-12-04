# 💰 Expense & Budget Tracker

Застосунок для обліку доходів, витрат і бюджетів: консольний трекер (CLI), веб-застосунок на Django та захищений REST API.

## Структура репозиторію

```text
main.py, expense_tracker/   CLI-застосунок (ООП, файли, SQLite, логування)
config.ini, .env            налаштування CLI (спільний .env із Django)
config/, transactions/      Django-проєкт: веб-застосунок + REST API
templates/, static/         шаблони та статика Django
tests/                      тести CLI
tests/web/                  тести Django / REST API
```

## CLI-версія

```bash
python main.py --help
python main.py add income --amount 1000 --category Salary
python main.py add expense --amount 250 --category Food --desc "Обід" --date 2026-12-04
python main.py list --type expense --month 2026-12
python main.py balance
python main.py report --month 2026-12
python main.py budget set --category Food --limit 5000
python main.py budget show
python main.py export --format csv
```

Доступні команди: `add`, `list`, `balance`, `report`, `delete`, `budget` (`set`/`show`), `export`. Дані CLI зберігаються в SQLite (`expense_tracker.db`, у git не потрапляє).

## Django-версія (web + REST API)

Веб-застосунок та захищений REST API для обліку доходів, видатків, категорій і місячних бюджетів із JWT-автентифікацією, Swagger-документацією, автоматизованими тестами `pytest` та Production-конфігурацією.

---

## Моделі проєкту

1. **`Category`** (`transactions/models.py`) — категорія транзакцій (`name`, `description`, `icon`, `created_at`).
2. **`Transaction`** (`transactions/models.py`) — фінансова операція користувача (`user`, `category`, `amount`, `transaction_type` [`income`/`expense`], `date`, `description`, `created_at`).
3. **`Budget`** (`transactions/models.py`) — місячний ліміт видатків за категорією (`user`, `category`, `month`, `year`, `limit`, `created_at`) з обчисленням витрат (`spent`), залишку (`remaining`) та перевищення (`is_exceeded`).

---

## Встановлення та локальний запуск

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
copy .env.example .env          # або cp .env.example .env (на Linux/macOS)
# Якщо .env уже є (його використовує й CLI), додайте в нього SECRET_KEY та ALLOWED_HOSTS.
# Для локальної розробки встановіть DEBUG=true

python manage.py migrate
python manage.py setup_demo     # створює демо-користувачів та тестові дані
python manage.py runserver
```

- Веб-застосунок: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/api/docs/`
- OpenAPI схема: `http://127.0.0.1:8000/api/schema/`

---

## Доступні API-маршрути

Усі основні маршрути зареєстровано через `DefaultRouter` у `transactions/api_urls.py` та підключено за префіксом `/api/` у `config/urls.py`:

| Метод | Маршрут | Опис | Доступ |
|---|---|---|---|
| `POST` | `/api/token/` | Отримання JWT (`access` + `refresh`) | Публічний |
| `POST` | `/api/token/refresh/` | Оновлення `access` токена | Публічний |
| `GET` | `/api/categories/` | Список категорій | Автентифіковані |
| `POST` | `/api/categories/` | Створити категорію | Лише персонал (`is_staff`) |
| `GET / PUT / PATCH / DELETE` | `/api/categories/{id}/` | Деталі / оновлення / видалення категорії | Читання: всі; зміна: `is_staff` |
| `GET` | `/api/categories/{id}/transactions/` | Вкладений API: транзакції користувача у категорії | Власні транзакції |
| `GET / POST` | `/api/transactions/` | Список власних транзакцій / створення (`user` встановлюється автоматично) | Власник |
| `GET / PUT / PATCH / DELETE` | `/api/transactions/{id}/` | Повний CRUD однієї транзакції | Власник |
| `GET` | `/api/transactions/monthly-report/` | Власний `@action`: місячний звіт (`?month=12&year=2026`) | Власник |
| `GET` | `/api/transactions/export-csv/` | Власний `@action`: експорт транзакцій у CSV | Власник |
| `GET / POST` | `/api/budgets/` | Список власних бюджетів / створення (`user` встановлюється автоматично) | Власник |
| `GET / PUT / PATCH / DELETE` | `/api/budgets/{id}/` | Повний CRUD одного бюджету | Власник |
| `GET` | `/api/budgets/exceeded/` | Власний `@action`: перевищені бюджети | Власник |
| `GET` | `/api/statistics/` | Загальна фінансова статистика користувача | Власник |
| `GET` | `/api/docs/` | Інтерактивна документація Swagger UI | Публічний |
| `GET` | `/api/schema/` | OpenAPI 3.0 схема | Публічний |

---

## Приклади HTTP-запитів (`curl`)

### 1. Отримання JWT токена

```bash
curl -X POST http://127.0.0.1:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "user1", "password": "Demo12345!"}'
```

### 2. Отримання списку транзакцій (`GET`)

```bash
curl -X GET http://127.0.0.1:8000/api/transactions/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### 3. Створення транзакції (`POST`)

```bash
curl -X POST http://127.0.0.1:8000/api/transactions/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "category_id": 3,
    "amount": "250.00",
    "transaction_type": "expense",
    "date": "2026-12-04",
    "description": "Обід у кафе"
  }'
```

### 4. Часткове оновлення транзакції (`PATCH`)

```bash
curl -X PATCH http://127.0.0.1:8000/api/transactions/1/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"amount": "320.00", "description": "Оновлений чек"}'
```

### 5. Видалення транзакції (`DELETE`)

```bash
curl -X DELETE http://127.0.0.1:8000/api/transactions/1/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### 6. Власний endpoint (`@action`) та вкладений API

```bash
# Місячний звіт (@action monthly-report)
curl -X GET "http://127.0.0.1:8000/api/transactions/monthly-report/?month=12&year=2026" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"

# Перевищені бюджети (@action exceeded)
curl -X GET "http://127.0.0.1:8000/api/budgets/exceeded/" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"

# Вкладений API: транзакції у категорії 3
curl -X GET "http://127.0.0.1:8000/api/categories/3/transactions/" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### 7. Фільтрація, пошук, сортування та пагінація

```bash
# Фільтр за типом та діапазоном дат
curl -X GET "http://127.0.0.1:8000/api/transactions/?type=expense&date_from=2026-12-01&date_to=2026-12-31" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"

# Пошук за описом/категорією та сортування за спаданням суми
curl -X GET "http://127.0.0.1:8000/api/transactions/?search=кафе&ordering=-amount" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"

# Пагінація
curl -X GET "http://127.0.0.1:8000/api/transactions/?page=1&page_size=5" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

---

## Тестування

### Автоматизовані тести (`pytest`)

| Команда | Що запускається |
|---|---|
| `pytest -v` | усі тести: CLI (`tests/`) і Django (`tests/web/`) |
| `pytest tests/web -v` | лише Django / REST API |
| `pytest --ignore=tests/web -v` | лише CLI |


> Перед запуском створіть `.env` (`cp .env.example .env`). Без нього при `DEBUG=False` (значення за замовчуванням) `settings.py` піднімає `ImproperlyConfigured`, бо не задано `SECRET_KEY`. У `.env.example` вже стоїть `DEBUG=True` для локальної розробки та тестів.

```bash
pytest -v
```

Запуск із підрахунком покриття коду:

```bash
pytest --cov=transactions tests/web -v
```

### Postman

Готова колекція запитів збережена у файлі `postman_collection_transactions.json` (18 запитів із автоматичними `pm.test`-перевірками: 401 без токена, отримання та оновлення JWT, CRUD для транзакцій, **404 при спробі доступу до чужої транзакції** (токен `user2`), фільтрація/сортування, `@action` `monthly-report`, вкладений `/api/categories/{id}/transactions/`, бюджети та Swagger). Перед запуском виконайте `python manage.py setup_demo`.

---

## Підготовка до Production

1. Створіть `.env` на основі `.env.example` і задайте криптографічно стійкий `SECRET_KEY`, `DEBUG=False`, реальний список `ALLOWED_HOSTS`.
2. Переконайтеся, що `.env`, `db.sqlite3`, `media/`, `staticfiles/`, `__pycache__/` додані до `.gitignore`.
3. Зберіть статичні файли:
   ```bash
   python manage.py collectstatic --noinput
   ```
4. Перевірте готовність до Production:
   ```bash
   python manage.py check --deploy
   ```
5. Запустіть WSGI-сервер Gunicorn (на Linux/macOS у Production-середовищі):
   ```bash
   gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
   ```

Детальний звіт із налаштувань безпеки див. у файлі [SECURITY_REPORT.md](SECURITY_REPORT.md).

---

## Відповіді щодо Nginx у Production

1. **Яку роль виконує Nginx у Django-проєкті?**
   Nginx працює перед сервером застосунків (Gunicorn): приймає вхідні HTTP/HTTPS-запити від клієнтів, завершує TLS/SSL-з'єднання (HTTPS), віддає статичні та медіафайли, стискає відповіді (`gzip`/`brotli`), обмежує швидкість запитів і передає динамічні запити до Gunicorn.
2. **Що таке Reverse Proxy?**
   Reverse Proxy (зворотний проксі) — це сервер, який приймає запити від зовнішніх клієнтів і перенаправляє їх одному чи кільком внутрішнім серверам (наприклад, Gunicorn на `127.0.0.1:8000`), приховуючи внутрішню архітектуру та балансуючи навантаження.
3. **Чому статичні файли рекомендується віддавати через Nginx, а не через Django?**
   Nginx написаний на C із подієвою неблокуючою архітектурою і віддає файли з диска напряму (зокрема через системний виклик `sendfile`), витрачаючи мінімум пам'яті та CPU. Django/Python-воркери дорожчі й мають займатися лише динамічною бізнес-логікою; крім того, Django за `DEBUG=False` взагалі не обслуговує статику самостійно.
4. **Чому не рекомендується використовувати `runserver` у Production?**
   `manage.py runserver` — це однопроцесний сервер для розробки, не розрахований на конкурентне навантаження, велику кількість з'єднань, безпеку або стабільне керування воркерами; у документації Django прямо застережено не використовувати його в Production.
