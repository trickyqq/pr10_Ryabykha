# FastAPI + JWT-авторизация

Практическая работа «Перевод авторизации проекта на JWT» на базе проекта из прошлой работы (FastAPI + SQLAlchemy + Alembic + PostgreSQL). Пакетный менеджер — **uv**.

## Структура проекта

```
fastapi_jwt/
├── config.py           # Settings: DATABASE_URL, SECRET_KEY, ALGORITHM, TTL (из .env)
├── database.py         # engine, DBSettings.get_session(), get_db()
├── models.py           # Role, User (username, hashed_password, is_active), RefreshToken
├── schemas.py          # Pydantic: UserOut, UserCreate, UserRegister, Token, ...
├── security.py         # Argon2 (pwdlib), create/decode access и refresh JWT (PyJWT)
├── dependencies.py     # oauth2_scheme, get_current_user, require_role
├── routers/
│   ├── auth.py         # /auth/register, /auth/login, /auth/refresh, /auth/logout
│   └── users.py        # /users/me и защищённые CRUD /users
├── api.py              # сборка FastAPI + статический фронтенд
├── main.py             # точка входа (uvicorn, 127.0.0.1:8000)
├── static/index.html   # фронтенд: login, localStorage, Authorization: Bearer
├── alembic/            # миграции (2 ревизии)
├── seed.py             # 3 роли: пользователь, админ, помощник
└── .env.example        # шаблон переменных окружения (.env в .gitignore)
```

## Установка и запуск (uv)

```powershell
pip install uv
uv init fastapi_jwt
cd fastapi_jwt
uv add fastapi uvicorn sqlalchemy psycopg2-binary alembic pydantic-settings pyjwt "pwdlib[argon2]" python-multipart python-dotenv

#_secret key: python -c "import secrets; print(secrets.token_hex(32))"
# положить SECRET_KEY и DATABASE_URL в .env (см. .env.example)

uv run alembic upgrade head
uv run python seed.py
uv run python main.py
```

- Swagger: **http://127.0.0.1:8000/docs**
- Демо-фронтенд: **http://127.0.0.1:8000/static/index.html** (или `/`)

### База данных
`postgresql+psycopg2://orm_user:orm123@localhost:5432/fastapi_jwt` (отдельная БД, чтобы не затрагивать прошлую работу `fastapi_orm`).

## Как проверить в Swagger

1. **POST `/auth/register`** — создать пользователя (роль «пользователь»).
2. **POST `/auth/login`** — ввести `username` и `password` в форму (OAuth2 form-data), получить `access_token` и `refresh_token`.
3. Нажать кнопку **Authorize** сверху и вставить `access_token` (без слова Bearer) → все защищённые методы начнут пускать.
4. **GET `/users/me`** → 200 с данными текущего пользователя.
5. **GET `/users/`** под обычным пользователем → **403 Недостаточно прав**; под `админ` → список пользователей.
6. **POST `/auth/refresh`** с `{"refresh_token": "..."}` → новая пара токенов (старый refresh отзывается).
7. **POST `/auth/logout`** с `refresh_token` → отзыв refresh-токена в БД, повторный refresh → 401.

Учебные аккаунты уже созданы в БД: `student / student123` (пользователь), `admin / admin123` (админ).

## Эндпоинты

| Метод | Путь | Доступ | Описание |
|---|---|---|---|
| POST | `/auth/register` | публичный | регистрация (`name`, `username`, `password`) |
| POST | `/auth/login` | публичный | вход по form-data, выдаёт access + refresh |
| POST | `/auth/refresh` | refresh-токен | ротация пары токенов |
| POST | `/auth/logout` | refresh-токен | отзыв refresh-токена (выход) |
| GET | `/users/me` | авторизованный | текущий пользователь |
| GET | `/users/` | `админ` | список всех пользователей |
| GET | `/users/{user_id}` | авторизованный | пользователь по id |
| POST | `/users/` | `админ` | создать пользователя с ролью |
| PUT | `/users/{user_id}` | `админ` | обновить данные/роль/пароль |
| DELETE | `/users/{user_id}` | `админ` | удалить пользователя |

## Безопасность (по лекции)
- Пароли хранятся только хешем **Argon2id** (`pwdlib`), в ответах пароль не возвращается.
- JWT подписывается **HS256** с `SECRET_KEY` из `.env` (`.env` в `.gitignore`), `algorithms=["HS256"]` и `options={"require": ["exp", "sub"]}` при проверке.
- `sub` — строка, короткий `exp` (access — 30 мин, refresh — 7 дней), в payload только id/роль/тип/время.
- `get_current_user` → **401** (неизвестен/истёк/отозван), `require_role` → **403** (нет прав).
- Refresh-токены хранятся в таблице `refresh_tokens` и отзываются при `/auth/refresh` (ротация) и `/auth/logout` (★ пункт задания).
- Фронтенд сохраняет токены в `localStorage` и отправляет `Authorization: Bearer <access_token>` (учебный вариант из слайда 27).
