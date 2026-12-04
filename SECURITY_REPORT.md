# Звіт із безпеки та підготовки до Production (Expense & Budget Tracker)

## 1. Захист HTML-форм від CSRF

Усі HTML-шаблони з формами, які використовують метод `POST`, перевірено й захищено тегом `{% csrf_token %}`:
- `templates/base.html` — форма виходу (`logout`)
- `templates/registration/login.html` — форма входу
- `templates/registration/register.html` — форма реєстрації
- `templates/transaction_form.html` — створення/редагування транзакції
- `templates/transaction_confirm_delete.html` — підтвердження видалення транзакції
- `templates/budget_form.html` — створення/редагування бюджету
- `templates/budget_confirm_delete.html` — підтвердження видалення бюджету

Форма фільтрації у `templates/transactions.html` використовує метод `GET`, тому CSRF-токен їй не потрібен.

**Принцип роботи CSRF-захисту:** при рендерингу форми Django генерує криптографічно випадковий токен, зберігає його в cookie `csrftoken` і вставляє приховане поле `csrfmiddlewaretoken` у HTML-форму. При відправці `POST`-запиту `CsrfViewMiddleware` звіряє значення з форми (або заголовка `X-CSRFToken`) зі значенням cookie. Оскільки сторонній сайт не може прочитати cookie або передбачити токен, підроблений міжсайтовий запит блокується з відповіддю **403 Forbidden** (підтверджено автотестом `tests/web/test_security.py::test_csrf_required_on_html_post`).

---

## 2. Перенесення секретів у змінні середовища

Чутливі та середовище-залежні параметри винесено з `config/settings.py` у файл `.env`, який завантажується через `python-dotenv` (`load_dotenv(BASE_DIR / ".env")`):
- `SECRET_KEY` (при `DEBUG=False` без встановленого `SECRET_KEY` застосунок піднімає `ImproperlyConfigured`)
- `DEBUG`
- `ALLOWED_HOSTS`
- параметри бази даних (`DB_NAME`, а за потреби `DB_ENGINE`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`)
- прапорці HTTPS/cookie (`SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_SSL_REDIRECT`, `SECURE_HSTS_*`)

Створено шаблон `.env.example` без реальних секретних значень. У `.gitignore` додано `.env`, `.env.*` (окрім `.env.example`), `db.sqlite3`, `media/`, `staticfiles/`, `__pycache__/`, `.venv/`.

---

## 3. Налаштування Production-параметрів і cookies

У `config/settings.py` реалізовано безпечну конфігурацію для Production (`DEBUG=False`):
- `DEBUG = False` — вимикає показ детальних трасувань помилок і налаштувань користувачам.
- `ALLOWED_HOSTS` — обмежує перелік доменів/IP, на які відповідає Django, захищаючи від атак підміни заголовка `Host`.
- `SESSION_COOKIE_SECURE = True` — браузер передає cookie сесії лише через шифрований HTTPS-канал.
- `SESSION_COOKIE_HTTPONLY = True` — забороняє доступ JavaScript (`document.cookie`) до cookie сесії, зменшуючи ризик крадіжки сесії при XSS.
- `CSRF_COOKIE_SECURE = True` — CSRF-cookie передається лише через HTTPS.
- `CSRF_COOKIE_HTTPONLY = True` — додатково обмежує читання CSRF-cookie зі скриптів.
- `SECURE_SSL_REDIRECT = True` — перенаправляє HTTP-запити на HTTPS.
- `SECURE_HSTS_SECONDS = 31536000`, `SECURE_HSTS_INCLUDE_SUBDOMAINS = True`, `SECURE_HSTS_PRELOAD = True` — інструктує браузер звертатися до домену виключно по HTTPS протягом 1 року.
- `SECURE_CONTENT_TYPE_NOSNIFF = True` — додає `X-Content-Type-Options: nosniff` проти MIME-type sniffing.
- `X_FRAME_OPTIONS = "DENY"` — забороняє вбудовування сторінок у `<iframe>`.
- `STATIC_ROOT = BASE_DIR / "staticfiles"`, `MEDIA_ROOT = BASE_DIR / "media"`.

---

## 4. Перевірка Middleware

У `MIDDLEWARE` у `config/settings.py` активовано всі необхідні захисні модулі:
1. `django.middleware.security.SecurityMiddleware` — додає заголовки безпеки (`Strict-Transport-Security`, `X-Content-Type-Options`, `Referrer-Policy`) і виконує редирект на HTTPS.
2. `csp.middleware.CSPMiddleware` — формує заголовок `Content-Security-Policy`.
3. `django.middleware.csrf.CsrfViewMiddleware` — перевіряє CSRF-токени для небезпечних HTTP-методів (`POST`, `PUT`, `PATCH`, `DELETE`).
4. `django.middleware.clickjacking.XFrameOptionsMiddleware` — встановлює заголовок `X-Frame-Options: DENY` для захисту від Clickjacking-атак.

---

## 5. Аудит захисту від SQL Injection

Перевірено всі файли у `transactions/` (`models.py`, `views.py`, `api_views.py`, `forms.py`, `admin.py`, `serializers.py`):
- усі вибірки, фільтрації та агрегації (`filter`, `exclude`, `aggregate(Sum(...))`, `annotate`) виконуються виключно через Django ORM;
- не використовуються `raw()`, `extra()`, `cursor.execute()` або конкатенація SQL-рядків із даними користувача.

---

## 6. Content Security Policy (`django-csp`)

Підключено пакет `django-csp==3.8` та `csp.middleware.CSPMiddleware`:
- `CSP_DEFAULT_SRC = ("'self'",)`
- `CSP_STYLE_SRC = ("'self'", "'unsafe-inline'", "https://cdn.jsdelivr.net")` (необхідно також для Swagger UI на `/api/docs/`)
- `CSP_SCRIPT_SRC = ("'self'", "'unsafe-inline'", "https://cdn.jsdelivr.net")`
- `CSP_IMG_SRC = ("'self'", "data:", "https://cdn.jsdelivr.net")`
- `CSP_FONT_SRC = ("'self'", "https://cdn.jsdelivr.net")`
- `CSP_OBJECT_SRC = ("'none'",)`
- `CSP_FRAME_ANCESTORS = ("'none'",)`

> **Відомий компроміс:** директиви `'unsafe-inline'` у `script-src` та `style-src` потрібні для Swagger UI та вбудованих стилів/скриптів шаблонів, але вони послаблюють захист від XSS: CSP у такому вигляді не блокує впроваджені inline-скрипти. Для посилення слід винести inline-код у статичні файли та перейти на `nonce` (`CSP_INCLUDE_NONCE_IN`) або хеші.

**Яким атакам запобігає CSP:** обмежує джерела завантаження скриптів, стилів, зображень і плагінів, суттєво знижуючи ризик **XSS (Cross-Site Scripting)**, впровадження шкідливих сторонніх скриптів, крадіжки даних (data exfiltration) та **Clickjacking** (`frame-ancestors 'none'`).

---

## 7. Результати `python manage.py check --deploy` та запуску Production

### Перевірка `check --deploy`
У `.env` задано `DEBUG=False`, криптографічно випадковий `SECRET_KEY` (52 символи), `ALLOWED_HOSTS=127.0.0.1,localhost`, а також увімкнено `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_CONTENT_TYPE_NOSNIFF`.

Результат команди `python manage.py check --deploy`:
```text
System check identified no issues (0 silenced).
```
Усі стандартні попередження Django (`security.W004`, `W008`, `W009`, `W012`, `W016` тощо) повністю усунено.

### Збір статики (`collectstatic`)
Команда `python manage.py collectstatic --noinput` успішно зібрала 163 статичні файли до директорії `staticfiles/`.

### WSGI та Gunicorn
WSGI-застосунок `config.wsgi:application` успішно ініціалізується (`WSGIHandler`). У `requirements.txt` додано `gunicorn==23.0.0` для розгортання на Linux/macOS (`gunicorn config.wsgi:application`). На поточній ОС Windows прямий запуск `gunicorn` завершується очікуваною системною помилкою `ModuleNotFoundError: No module named 'fcntl'`, оскільки `gunicorn` використовує POSIX-виклики Unix і призначений для Unix-подібних Production-серверів або Docker-контейнерів.


---

## 8. Додаткові заходи безпеки API

- **Витік даних:** ендпоінт `/api/statistics/` повертає лише дані поточного користувача та кількість спільних категорій; глобальну кількість користувачів прибрано.
- **CSV/formula injection:** при експорті `/api/transactions/export-csv/` значення, що починаються з `=`, `+`, `-`, `@`, табуляції або `\r`, екрануються апострофом (перевіряється тестом `test_export_csv_escapes_formula_injection`).

