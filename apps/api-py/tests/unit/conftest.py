import os

os.environ["DATABASE_URL"] = "postgresql+asyncpg://u:p@localhost:5432/db"
os.environ["CORS_ORIGIN"] = "http://localhost:5173"
os.environ["BETTER_AUTH_SECRET"] = "unit-tests-secret-at-least-32-characters"
os.environ["SUPABASE_URL"] = "http://localhost:54321"
os.environ["SUPABASE_SERVICE_ROLE_KEY"] = "unit-tests-key"
os.environ["SUPABASE_STORAGE_BUCKET"] = "test-bucket"
