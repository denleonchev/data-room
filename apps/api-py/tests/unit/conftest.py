import os

os.environ["DATABASE_URL"] = "postgresql+asyncpg://u:p@localhost:5432/db"
os.environ["CORS_ORIGIN"] = "http://localhost:5173"
os.environ["BETTER_AUTH_SECRET"] = "unit-tests-secret-at-least-32-characters"
