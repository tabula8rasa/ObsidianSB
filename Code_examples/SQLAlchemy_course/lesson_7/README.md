# Урок 7. Миграции Alembic

Первая ревизия создаёт базовую схему, вторая добавляет статус и индекс. `upgrade` применяет ревизии по порядку, `downgrade` выполняет обратные операции. `create_all()` не обновляет существующие таблицы. При автогенерации Alembic сравнивает БД с MetaData. Начальная настройка `alembic init migrations` уже сделана.

## Запуск

Выполните команды из каталога `lesson_7`.

```bash
python -m venv .venv
source .venv/bin/activate.fish
[ -f .env ] || cp .env.example .env
python -m pip install -e .
docker compose up -d --wait
make migrate
alembic history
alembic check
alembic downgrade 0001
alembic upgrade head
python -m scripts.schema
```

Статус и индекс исчезнут при downgrade и появятся после upgrade. На одноразовой БД можно создать черновик через `alembic revision --autogenerate -m "describe change"`. Проверьте операции, серверные defaults, преобразование данных и поведение downgrade перед применением черновика.

Деньги хранятся в целых минимальных единицах валюты. `100` означает одну денежную единицу. База и Docker volume этого урока независимы от соседних уроков. Файл `.env` содержит параметры локальной учебной базы. Если порт занят, измените `POSTGRES_PORT` в `.env` перед запуском.

Остановить контейнер с сохранением данных можно через `docker compose down`.

## Разбор кода

Состояние схемы хранится в `alembic_version`. Посмотрите `alembic current` до и после отката. Ревизия 0002 удаляет колонку статуса при downgrade, поэтому её значения теряются. Используйте команды отката из примера на учебной базе.

## Упражнение

В учебной базе временно добавьте nullable-колонку в модель и попробуйте autogenerate. Разберите upgrade и downgrade.
