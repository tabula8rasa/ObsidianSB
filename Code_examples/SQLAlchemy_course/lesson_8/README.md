# Урок 8. Session и Unit of Work

Session отслеживает новые и изменённые объекты. `flush()` отправляет SQL внутри текущей транзакции. `commit()` завершает транзакцию. Identity map возвращает один объект для одной строки, пока он привязан к сессии. При `expire_on_commit=True` следующее чтение обновит истёкшие поля.

## Запуск

Выполните команды из каталога `lesson_8`.

```bash
python -m venv .venv
source .venv/bin/activate.fish
[ -f .env ] || cp .env.example .env
python -m pip install -e .
docker compose up -d --wait
make migrate
SQL_ECHO=1 python -m scripts.uow_demo
```

Состояния идут от transient через pending и persistent к detached. После изменения balance объект появляется в dirty. Видно, когда выполняются INSERT, UPDATE и повторный SELECT.

Деньги хранятся в целых минимальных единицах валюты. `100` означает одну денежную единицу. База и Docker volume этого урока независимы от соседних уроков. Файл `.env` содержит параметры локальной учебной базы. Если порт занят, измените `POSTGRES_PORT` в `.env` перед запуском.

Остановить контейнер с сохранением данных можно через `docker compose down`.

## Разбор кода

В `scripts/uow_demo.py` следите за одним экземпляром Account. До flush он появляется в session.new. Изменение после flush добавляет его в session.dirty. После commit обращение к balance обновляет объект, а закрытие Session отсоединяет его.

## Упражнение

Поменяйте expire_on_commit на False и сравните SQL после commit.
