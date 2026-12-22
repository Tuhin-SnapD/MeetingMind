"""Global search API regressions with real SQLite and no external services."""

import unittest
from contextlib import asynccontextmanager
from unittest.mock import patch

from app.api.search import email_integration, router, teams_integration
from app.database import Base, MeetingSession, get_db
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


class SearchTests(unittest.TestCase):
    def test_search_matches_meeting_text_and_structured_fields(self):
        engine = create_async_engine("sqlite+aiosqlite://")
        make_session = async_sessionmaker(engine)

        @asynccontextmanager
        async def lifespan(_app):
            try:
                async with engine.begin() as conn:
                    await conn.run_sync(Base.metadata.create_all)
                async with make_session.begin() as db:
                    db.add_all(
                        [
                            MeetingSession(
                                id="decoy",
                                title="Planning",
                                mom={"minuteskeyword": "Not searchable content"},
                            ),
                            MeetingSession(
                                id="minutes",
                                title="Planning",
                                mom={"key_points": ["MinutesKeyword"]},
                            ),
                            MeetingSession(
                                id="faq",
                                title="Review",
                                faqs=[{"question": "What is next?", "answer": "FAQKeyword"}],
                            ),
                            MeetingSession(
                                id="draft",
                                title="Draft",
                                email_draft={"subject": "DraftKeyword"},
                            ),
                            MeetingSession(id="risk", title="Risk", risks=["CaféRisk"]),
                            MeetingSession(id="text", title="PlainTextKeyword"),
                        ]
                    )
                yield
            finally:
                await engine.dispose()

        async def test_db():
            async with make_session() as db:
                yield db

        app = FastAPI(lifespan=lifespan)
        app.include_router(router, prefix="/api/search")
        app.dependency_overrides[get_db] = test_db

        with (
            patch.object(email_integration, "get_outlook_inbox", return_value=[]),
            patch.object(teams_integration, "get_chats", return_value=[]),
            TestClient(app) as client,
        ):
            for term, expected_id in (
                ("minuteskeyword", "minutes"),
                ("faqkeyword", "faq"),
                ("draftkeyword", "draft"),
                ("caférisk", "risk"),
                ("plaintextkeyword", "text"),
                ("unmatched", None),
            ):
                with self.subTest(term=term):
                    response = client.get("/api/search/", params={"q": term, "limit": 1})
                    self.assertEqual(response.status_code, 200, response.text)
                    results = response.json()["results"]
                    self.assertEqual(
                        [item["id"] for item in results], [expected_id] if expected_id else []
                    )
                    if expected_id in {"minutes", "faq", "draft", "risk"}:
                        self.assertEqual(results[0]["snippet"], results[0]["title"])
