"""API regression tests for the todo router."""

import unittest
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from app.api.todos import router
from app.database import Base, TodoItem, get_db
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


class TodoListTests(unittest.TestCase):
    def test_sorts_incomplete_todos_by_priority_then_order(self):
        engine = create_async_engine("sqlite+aiosqlite://")
        make_session = async_sessionmaker(engine)
        earlier = datetime(2026, 1, 1, tzinfo=timezone.utc)
        later = datetime(2026, 1, 2, tzinfo=timezone.utc)

        @asynccontextmanager
        async def lifespan(_app):
            try:
                async with engine.begin() as conn:
                    await conn.run_sync(Base.metadata.create_all)
                async with make_session.begin() as db:
                    db.add_all(
                        [
                            TodoItem(title="Low", priority="low", order=0),
                            TodoItem(title="Unknown", priority="unknown", order=0),
                            TodoItem(title="Critical later order", priority="critical", order=2),
                            TodoItem(
                                title="Critical newer",
                                priority="critical",
                                order=1,
                                created_at=later,
                            ),
                            TodoItem(title="Medium", priority="medium", order=0),
                            TodoItem(title="High", priority="high", order=0),
                            TodoItem(
                                title="Critical older",
                                priority="critical",
                                order=1,
                                created_at=earlier,
                            ),
                            TodoItem(
                                title="Completed critical",
                                priority="critical",
                                order=0,
                                is_completed=True,
                            ),
                        ]
                    )
                yield
            finally:
                await engine.dispose()

        async def test_db():
            async with make_session() as db:
                yield db

        app = FastAPI(lifespan=lifespan)
        app.include_router(router, prefix="/api/todos")
        app.dependency_overrides[get_db] = test_db

        with TestClient(app) as client:
            response = client.get("/api/todos/")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            [todo["title"] for todo in response.json()],
            [
                "Critical older",
                "Critical newer",
                "Critical later order",
                "High",
                "Medium",
                "Low",
                "Unknown",
                "Completed critical",
            ],
        )
