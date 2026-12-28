# A small FastAPI app with a database and health checks.
import hmac

from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy import String, create_engine, func, select, text
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
)
from sqlalchemy.pool import StaticPool

from deploy_config import Settings, get_settings


class Base(DeclarativeBase):
    # The parent class that every database table inherits from.
    pass


class Item(Base):
    # One row in the "items" table.
    __tablename__ = "items"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))


class ItemIn(BaseModel):
    # The JSON body a client sends to POST /items.
    name: str


def make_engine(database_url: str):
    # The engine is the connection to the database.
    if database_url.startswith("sqlite"):
        # In-memory SQLite needs one shared connection in this demo.
        return create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    # pool_pre_ping tests a connection before using it.
    return create_engine(database_url, pool_pre_ping=True)


def create_app(settings: Settings) -> FastAPI:
    # Build the app from settings, so tests can pass their own.
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
    )
    engine = make_engine(settings.database_url)
    # Create the table if it does not exist yet.
    Base.metadata.create_all(engine)

    @app.get("/health")
    def health() -> dict:
        # Liveness: the process is up. No database call here.
        return {"status": "ok", "version": settings.app_version}

    @app.get("/ready")
    def ready() -> dict:
        # Readiness: can we reach the database right now?
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception:
            raise HTTPException(
                status_code=503,
                detail="database not ready",
            )
        return {"status": "ready"}

    @app.post("/items", status_code=201)
    def add_item(
        body: ItemIn,
        x_api_key: str | None = Header(default=None),
    ) -> dict:
        # Compare keys with compare_digest. It takes the same time
        # for close and far guesses, so attackers learn less.
        expected = settings.api_key.get_secret_value()
        if not expected:
            # No key set: refuse all writes, never allow them all.
            raise HTTPException(
                status_code=503,
                detail="writes are off: API_KEY is not set",
            )
        # Compare bytes, so any character in the header works.
        given = (x_api_key or "").encode("utf-8")
        if not hmac.compare_digest(given, expected.encode("utf-8")):
            raise HTTPException(
                status_code=401,
                detail="bad API key",
            )
        with Session(engine) as session:
            item = Item(name=body.name)
            session.add(item)
            session.commit()
            return {"id": item.id, "name": item.name}

    @app.get("/items/count")
    def count_items() -> dict:
        with Session(engine) as session:
            query = select(func.count()).select_from(Item)
            total = session.scalar(query)
        return {"count": total}

    return app


# The server looks for this name, as in: uvicorn deploy_app:app
app = create_app(get_settings())


if __name__ == "__main__":
    # A fresh in-memory database and a known key for this demo.
    client = TestClient(create_app(Settings(api_key="demo-key")))
    print("GET /health ->", client.get("/health").json())
    print("GET /ready ->", client.get("/ready").json())
    no_key = client.post("/items", json={"name": "tea"})
    print("POST /items without key ->", no_key.status_code)
    with_key = client.post(
        "/items",
        json={"name": "tea"},
        headers={"x-api-key": "demo-key"},
    )
    print("POST /items with key ->", with_key.status_code)
    print("   body:", with_key.json())
    print("GET /items/count ->", client.get("/items/count").json())
