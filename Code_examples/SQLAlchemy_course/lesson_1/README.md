# Урок 1. Engine

Engine объединяет диалект PostgreSQL, драйвер psycopg и пул. `create_engine()` настраивает объект, а первое подключение происходит при получении Connection. `SQL_ECHO=1` включает журнал запросов и границ транзакций.

## Запуск

Выполните команды из каталога `lesson_1`.

```bash
python -m venv .venv
source .venv/bin/activate.fish
[ -f .env ] || cp .env.example .env
python -m pip install -e .
docker compose up -d --wait

SQL_ECHO=1 python -m scripts.engine_demo
```

Появятся значение `1`, версия сервера и SQL-журнал.

Деньги хранятся в целых минимальных единицах валюты. `100` означает одну денежную единицу. База и Docker volume этого урока независимы от соседних уроков. Файл `.env` содержит параметры локальной учебной базы. Если порт занят, измените `POSTGRES_PORT` в `.env` перед запуском.

Остановить контейнер с сохранением данных можно через `docker compose down`.

## Разбор кода

Откройте `bank/db.py` и проследите путь от URL с префиксом `postgresql+psycopg` до `engine.connect()` в `scripts/engine_demo.py`. В журнале после SELECT появится ROLLBACK, когда контекст вернёт подключение в пул.

## Упражнение

Повторите запуск без SQL_ECHO и найдите, в какой строке впервые запрашивается подключение.
