"""
database.py — Conexão com o banco de dados PostgreSQL

Gerencia a "fila de atendimento" do banco: abre e fecha conexões
de forma eficiente usando conexões assíncronas (vários pedidos ao mesmo tempo).
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import settings

# Motor de conexão assíncrona com o PostgreSQL
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,         # Coloque True para ver todas as queries no log (útil em debug)
    pool_size=10,       # Máximo de 10 conexões simultâneas
    max_overflow=20,    # Pode criar até 20 conexões extras em pico
)

# Fábrica de sessões — cada requisição HTTP abre e fecha uma sessão
AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# Base para os modelos de tabela (declarada aqui, usada em models.py)
Base = declarative_base()


async def get_db():
    """
    Dependência injetada nas rotas do FastAPI.
    Garante que a sessão seja sempre fechada após cada requisição.
    """
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    """
    Cria as tabelas no banco de dados se elas ainda não existirem.
    Executado uma vez quando a API inicia.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
