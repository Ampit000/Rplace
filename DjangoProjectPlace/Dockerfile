# 1. Импортируем официальный образ uv
FROM ghcr.io/astral-sh/uv:latest AS uv_bin

# 2. Берем Python 3.12 (так как в pyproject.toml указано >=3.12)
FROM python:3.12-slim-bookworm

# 3. Оптимизация Python
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# 4. Настройка путей для uv. Это автоматически пропишет созданное
# виртуальное окружение в систему, и uvicorn будет виден без uv run
ENV PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# 5. Копируем исполняемые файлы uv
COPY --from=uv_bin /uv /uvx /bin/

# 6. Сначала копируем только файлы зависимостей для кэширования
COPY pyproject.toml uv.lock ./

# 7. Устанавливаем зависимости (создастся окружение в /app/.venv)
RUN uv sync --frozen --no-dev
# 8. Копируем остальной код проекта
COPY . .

EXPOSE 8000

# 9. Главная команда для запуска
CMD ["uvicorn", "DjangoProjectPlace.asgi:application", "--host", "0.0.0.0", "--port", "8000"]
