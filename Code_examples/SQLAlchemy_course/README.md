# SQLAlchemy 2.0 и PostgreSQL

В каждом уроке лежит полный проект мини-банка на соответствующем этапе. Откройте каталог урока и следуйте его README. Для первого запуска нужны Python 3.12, Docker с Compose и, начиная с урока 7, Make. CLI собирается в уроке 19.

Снимки копируют исходный код предыдущего урока и добавляют изменения текущего. У каждого каталога свой порт и Docker volume. Если вы переносите данные между этапами курса, используйте резервную копию, проверьте фактическую схему и примените подходящие ревизии Alembic. Команды в README рассчитаны на отдельные учебные базы.

До урока 4 таблицы создаёт SQL-скрипт. Затем схемой управляют Core-таблицы, на уроке 6 их заменяют ORM-модели, а с урока 7 изменения применяет Alembic. Старые демонстрации переводов работают на актуальной схеме своего снимка.


## Блок 1. Core, соединения и SQL

- [0. Окружение](lesson_0/README.md)
- [1. Engine](lesson_1/README.md)
- [2. Connection и транзакции в Core](lesson_2/README.md)
- [3. Пул соединений](lesson_3/README.md)
- [4. MetaData и Table](lesson_4/README.md)
- [5. Core-выражения](lesson_5/README.md)

## Блок 2. ORM и Unit of Work

- [6. Декларативные модели](lesson_6/README.md)
- [7. Миграции Alembic](lesson_7/README.md)
- [8. Session и Unit of Work](lesson_8/README.md)
- [9. Запросы в ORM 2.0](lesson_9/README.md)
- [10. Отношения и N+1](lesson_10/README.md)

## Блок 3. Транзакции и конкурентность

- [11. Транзакции в Session](lesson_11/README.md)
- [12. Блокировки и конкурентность](lesson_12/README.md)
- [13. Advisory locks](lesson_13/README.md)
- [14. Очередь на таблице](lesson_14/README.md)

## Блок 4. Архитектура, тесты и продвинутые возможности

- [15. Репозитории и Unit of Work](lesson_15/README.md)
- [16. Тестирование PostgreSQL](lesson_16/README.md)
- [17. Возможности PostgreSQL](lesson_17/README.md)
- [18. Async SQLAlchemy](lesson_18/README.md)
- [19. Итоговое CLI-приложение](lesson_19/README.md)

## Документация

- [Руководство SQLAlchemy 2.0](https://docs.sqlalchemy.org/en/20/tutorial/)
- [Транзакции Session](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html)
- [Асинхронное расширение SQLAlchemy](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
