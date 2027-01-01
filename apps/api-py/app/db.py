from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings

engine = create_async_engine(
    settings.database_url,
    poolclass=NullPool,  # serverless: no pool inside a short-lived process
    connect_args={
        # Supabase's pooler in transaction mode loses prepared statements
        # between transactions.
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
        "timeout": 5,
    },
)


async def get_session() -> AsyncIterator[AsyncSession]:
    # Reading an attribute expired by a commit would need a query, which async
    # SQLAlchemy can't run implicitly.
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
