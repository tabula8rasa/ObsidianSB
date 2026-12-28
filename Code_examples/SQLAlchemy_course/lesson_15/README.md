# Урок 15. Репозитории и Unit of Work

AccountRepository отвечает за чтение и блокировку счетов, PaymentRepository — за окно платежа и запись outbox. Контекст UnitOfWork владеет сессией и транзакцией. Сервисы получают фабрику UoW, поэтому их бизнес-правила можно проверить без подключения. SQLSTATE переводится в исключение Deadlock на границе UoW.

## Запуск

Выполните команды из каталога `lesson_15`.

```bash
python -m venv .venv
source .venv/bin/activate.fish
[ -f .env ] || cp .env.example .env
python -m pip install -e .
docker compose up -d --wait
make migrate
python -m scripts.transactions_demo
python -m scripts.advisory_demo
python -m pytest -q tests/test_services_unit.py
```

Сервисные демо работают через прежние точки входа. Тест с поддельным UoW проверяет изменения остатков без доступа к PostgreSQL.

Деньги хранятся в целых минимальных единицах валюты. `100` означает одну денежную единицу. База и Docker volume этого урока независимы от соседних уроков. Файл `.env` содержит параметры локальной учебной базы. Если порт занят, измените `POSTGRES_PORT` в `.env` перед запуском.

Остановить контейнер с сохранением данных можно через `docker compose down`.

## Разбор кода

Проследите вызов от `bank/services/transfer.py` до `bank/repo/uow.py` и репозиториев. Бизнес-операция получает репозитории, а инфраструктура отвечает за commit, rollback и закрытие Session. В `tests/test_services_unit.py` зависимость подменяется простым контекстом.

## Упражнение

Подставьте UoW, который на первой попытке выбрасывает Deadlock. Проверьте, что вторая попытка получает новый контекст.
