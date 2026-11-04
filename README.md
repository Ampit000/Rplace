# Rplace

Веб-приложение с общим пиксельным холстом. Фронтенд отправляет выбранный пиксель в Django API, Django сохраняет цвет в Redis, а `checker` формирует PNG-снимки в MinIO и рассылает изменения через Centrifugo.

## Структура

| Путь | Назначение |
| --- | --- |
| `frontend_rplace/frontend/` | Vue 3 + Vite: интерфейс и холст |
| `DjangoProjectPlace/` | Django REST API и основной `docker-compose.yaml` |
| `DjangoProjectPlace/check_byte/` | Фоновый процесс, который читает Redis, создаёт снимки и отправляет обновления |

## Требования

- Docker с Docker Compose v2
- Node.js `22.18+` и npm
- Файлы окружения `DjangoProjectPlace/.env` и `DjangoProjectPlace/check_byte/.env`

Файлы `.env` содержат пароли и ключи: не публикуйте их и не вставляйте секретные значения в README. Для Django нужны параметры холста, PostgreSQL, Redis, MinIO и Centrifugo. Для `checker` нужны параметры холста, Redis, MinIO и Centrifugo. В обоих файлах `REDIS_HOST` должен указывать на сервис Compose `redis`, а клиенты MinIO внутри контейнеров обращаются к `minio:9000`.

## Запуск всего проекта

Команды ниже запускаются из указанной рабочей папки. Сначала откройте терминал в корне репозитория `Rplace`.

### 1. Создать внешние Docker-сети

**Рабочая папка:** корень репозитория `Rplace` (или любая другая папка).

Compose-файлы используют внешние сети, поэтому их нужно создать один раз:

```bash
docker network inspect backend-network >/dev/null 2>&1 || docker network create backend-network
docker network inspect checker >/dev/null 2>&1 || docker network create checker
docker network inspect minio_check >/dev/null 2>&1 || docker network create minio_check
```

### 2. Запустить API и сервисы данных

**Рабочая папка:** `Rplace/DjangoProjectPlace/`.

```bash
docker compose up -d --build
```

Команда запускает PostgreSQL, Django API, Redis, Centrifugo и MinIO.

### 3. Запустить обработчик холста

**Рабочая папка:** `Rplace/DjangoProjectPlace/`.

```bash
docker compose -f check_byte/docker-compose.yaml up -d --build
```

`checker` — отдельный Compose-проект; команда из предыдущего шага его не запускает. Он нужен, чтобы переносить изменения из Redis в PNG-снимок MinIO и отправлять обновления клиентам.

### 4. Запустить фронтенд

**Рабочая папка:** `Rplace/frontend_rplace/frontend/`.

```bash
npm install
npm run dev
```

Откройте адрес, который Vite выведет в терминал (обычно `http://localhost:5173`). Фронтенд сейчас обращается к API, MinIO и Centrifugo по адресам `localhost`; для удалённого сервера эти адреса нужно настроить в `src/App.vue`.

## Адреса сервисов

| Сервис | Адрес с компьютера разработчика |
| --- | --- |
| Фронтенд | `http://localhost:5173` |
| Django API | `http://localhost:8000` |
| MinIO API и PNG | `http://localhost:9000` |
| MinIO Console | `http://localhost:9001` |
| Centrifugo | `ws://localhost:8001/connection/websocket` |
| Redis | `localhost:6379` |

Основные маршруты Django:

- `POST /set-pixel/` — установить пиксель;
- `GET /canvas/` — получить актуальный холст из Redis;
- `POST /api/registration/` — регистрация;
- `POST /api/login/` — вход;
- `/admin/` — Django Admin.

Для live-диффов через Centrifugo фронтенд загружает PNG из MinIO. Значение `BUCKET_NAME` должно соответствовать бакету, а браузеру нужен доступ на чтение этих объектов.

## Остановка

Останавливайте Compose-проекты из `Rplace/DjangoProjectPlace/`:

```bash
docker compose -f check_byte/docker-compose.yaml down
docker compose down
```

Данные находятся в Docker volumes. Чтобы удалить также данные PostgreSQL, Redis и MinIO, используйте `docker compose down -v` для соответствующего Compose-проекта; это удалит сохранённые данные.

## Если пиксели пропадают после перезагрузки

При открытии и перезагрузке фронтенд теперь получает полный холст напрямую из Redis через `GET /canvas/`; ответ запрещено кешировать. `checker` нужен для PNG-снимков и live-обновлений через Centrifugo. Если холст не загружается, проверьте доступность `http://localhost:8000/canvas/` и подключение `checker` к Redis и MinIO.
