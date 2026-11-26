import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing. Create a .env file using .env.example.")


def normalize_database_url(url):
    # Neon commonly supplies postgresql://; this project uses psycopg2-binary.
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url


DATABASE_URL = normalize_database_url(DATABASE_URL)
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args={"sslmode": "require"}
)


def test_connection():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT current_database();"))
        print("Connected to database:", result.fetchone()[0])
