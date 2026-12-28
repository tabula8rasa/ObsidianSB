# Урок 6. Декларативные модели

DeclarativeBase собирает MetaData. `Mapped` задаёт тип атрибута, `mapped_column` уточняет SQL-тип, ограничения и серверный default. ORM-модели теперь задают таблицы и для Core-запросов через `Model.__table__`. Модель Payment добавляет Enum-статус с серверным значением pending. В этом снимке create_all создаёт его в новой базе. Урок 7 покажет, как добавить статус в существующую схему через миграцию.

## Запуск

Выполните команды из каталога `lesson_6`.

```bash
python -m venv .venv
source .venv/bin/activate.fish
[ -f .env ] || cp .env.example .env
python -m pip install -e .
docker compose up -d --wait
python -m scripts.schema
python -m scripts.models_demo
python -m scripts.core_demo
```

CreateTable(Account.__table__) покажет DDL, а select(Account) — SQL запроса. Core-демо продолжает работать.

Деньги хранятся в целых минимальных единицах валюты. `100` означает одну денежную единицу. База и Docker volume этого урока независимы от соседних уроков. Файл `.env` содержит параметры локальной учебной базы. Если порт занят, измените `POSTGRES_PORT` в `.env` перед запуском.

Остановить контейнер с сохранением данных можно через `docker compose down`.

## Разбор кода

Сравните `bank/models.py` с `bank/tables.py` из урока 4. Найдите `__tablename__`, ограничения в `__table_args__` и nullable-колонки типа `Mapped[T | None]`. Проверьте, что Core-запросы используют те же таблицы через `__table__`.

## Упражнение

Сравните скомпилированный DDL с таблицами урока 4. Где указан server_default?
