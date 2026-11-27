
import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy.engine import make_url
import psycopg

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

url = make_url(os.getenv("DATABASE_URL"))

print("Testing direct Psycopg connection...")

try:
    with psycopg.connect(
        host=url.host,
        port=url.port,
        dbname=url.database,
        user=url.username,
        password=url.password
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_database(), current_user")
            print("Connected successfully!")
            print(cursor.fetchone())

except Exception as error:
    print("Connection failed:", repr(error))
