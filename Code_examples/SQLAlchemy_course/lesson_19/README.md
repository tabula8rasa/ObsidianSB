# Урок 19. Итоговое CLI-приложение

Typer собирает пользовательские команды. Отдельная команда показывает состояние пула текущего процесса, ожидающие блокировки PostgreSQL и блокирующие PID. SQL_ECHO включает SQL-журнал локального запуска. `load_test` создаёт свои счета и проверяет остатки после параллельных переводов.

## Запуск

Выполните команды из каталога `lesson_19`.

```bash
python -m venv .venv
source .venv/bin/activate.fish
[ -f .env ] || cp .env.example .env
python -m pip install -e .
docker compose up -d --wait
make migrate
bank --help
alice=$(bank create-account Alice --balance 1000)
bob=$(bank create-account Bob)
bank transfer "$alice" "$bob" 200
bank pay "$bob" 100
bank report "$bob"
bank run-workers
bank diagnose
python -m scripts.load_test --operations 100
make test
```

CLI выводит ID счета при создании, ID операции при переводе и платеже. Отчёт показывает платёж Bob на 100, а воркер обрабатывает его outbox-событие. Повторный платёж Bob в пределах 60 секунд завершится с ненулевым кодом.

Деньги хранятся в целых минимальных единицах валюты. `100` означает одну денежную единицу. База и Docker volume этого урока независимы от соседних уроков. Файл `.env` содержит параметры локальной учебной базы. Если порт занят, измените `POSTGRES_PORT` в `.env` перед запуском.

Остановить контейнер с сохранением данных можно через `docker compose down`.

## Разбор кода

Точки входа CLI находятся в `bank/cli.py`, а проверка под нагрузкой — в `scripts/load_test.py`. Если перевод ждёт блокировку, сопоставьте `pid` и `blocking_pids` из diagnose. Данные о пуле в этой команде относятся к собственному процессу CLI.

## Упражнение

Пока один терминал держит SELECT FOR UPDATE на счёте, запустите перевод в другом. Из третьего выполните bank diagnose и найдите блокирующий PID.
