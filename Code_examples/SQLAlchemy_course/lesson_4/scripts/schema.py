from sqlalchemy import inspect

from bank.db import engine
from bank.tables import metadata


if __name__ == "__main__":
    metadata.create_all(engine)
    schema = inspect(engine)
    for name in metadata.tables:
        print(name, [column["name"] for column in schema.get_columns(name)])
        print("  constraints:", [
            item["name"]
            for read in (
                schema.get_check_constraints,
                schema.get_foreign_keys,
                schema.get_unique_constraints
            )
            for item in read(name)
        ])
        print("  indexes:", [index["name"] for index in schema.get_indexes(name)])
