# Урок 7.2. Миграции на заполненной базе

Самостоятельное ответвление от [урока 7](../lesson_7/README.md). В учебном банке все прежние счета рублёвые. Добавим обязательную валюту счёта в два этапа. Между этапами старая версия приложения может продолжать вставлять строки без указания валюты.

## Запуск

Из каталога `lesson_7.2` выполните команды в Bash. Понадобятся Python 3.12+, Docker Compose и Make. Учебная база использует отдельный том и порт 55607.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
docker compose up -d --wait
alembic upgrade 0002
docker compose exec -T db psql -U bank -d bank -c "INSERT INTO accounts(owner, balance) VALUES ('Первый', 125), ('Второй', 300)"
alembic upgrade 0003_currency
docker compose exec -T db psql -U bank -d bank -c "INSERT INTO accounts(owner, balance) VALUES ('Новый', 50) RETURNING currency"
python -m scripts.backfill_currency
python -m scripts.backfill_currency
alembic upgrade head
alembic check
docker compose exec -T db psql -U bank -d bank -c "SELECT owner, balance, currency FROM accounts ORDER BY id"
```

На свежей базе новый счёт сразу получит RUB. Два запуска заполнения покажут 2 и 0. У всех трёх счетов появится валюта, остатки сохранятся. Для повторения на той же учебной базе сначала вернитесь к ревизии 0002. Это удаляет колонку валюты, а ранее созданные счета останутся.

## Разбор кода

Ревизия 0003_currency сначала добавляет nullable-колонку, затем задаёт серверное значение по умолчанию для будущих вставок. Скрипт scripts/backfill_currency.py фиксирует каждые 100 строк. После прерывания он продолжит со строк, где валюта ещё пуста. Ревизия 0004_currency заполняет остаток и вводит NOT NULL. На большой таблице предварительное заполнение сокращает объём заключительного UPDATE. Для ALTER TABLE нужно предусмотреть время на блокировку и проверку ограничения.

## Упражнение

После первой ревизии присвойте одному счёту USD. Запустите заполнение и убедитесь, что явно указанная валюта сохранилась.
