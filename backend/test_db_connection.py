
from sqlalchemy import text

from app.db.database import engine


def test_database_connection():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT current_database(), current_user, version()")
            )
            database, user, version = result.fetchone()

            print("DATABASE CONNECTION SUCCESSFUL")
            print(f"Database: {database}")
            print(f"User: {user}")
            print(f"PostgreSQL: {version.split(',')[0]}")

    except Exception as error:
        print("DATABASE CONNECTION FAILED")
        print(f"Error: {error}")

        raise

    finally:
        engine.dispose()


if __name__ == "__main__":
    test_database_connection()
