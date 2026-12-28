.PHONY: migrate
migrate:
	alembic upgrade head

TEST_POSTGRES_PORT ?= 55457
test_db_env = POSTGRES_DB=bank_test POSTGRES_USER=bank POSTGRES_PASSWORD=bank_test_local POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=$(TEST_POSTGRES_PORT)

.PHONY: test
test:
	TEST_POSTGRES_PORT=$(TEST_POSTGRES_PORT) docker compose -f docker-compose.test.yml up -d --wait
	$(test_db_env) alembic upgrade head
	$(test_db_env) python -m pytest -q
