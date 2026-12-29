"""Global search API regressions with real SQLite and no external services."""

import unittest
from contextlib import asynccontextmanager, contextmanager
from unittest.mock import patch

from app.api.search import email_integration, router, teams_integration
from app.database import Base, MeetingSession, TodoItem, get_db
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


class SearchTests(unittest.TestCase):
    @contextmanager
    def search_client(self):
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
                            MeetingSession(id="percent", title="Progress 25%"),
                            MeetingSession(id="phase", title="project_phase"),
                            TodoItem(id=1, title="Progress 25%"),
                            TodoItem(id=2, title="Planning", description="project_phase"),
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

        emails = [
            {"id": "percent", "subject": "Progress 25%"},
            {"id": "phase", "subject": "project_phase"},
        ]
        chats = {
            "messages": [
                {
                    "chat_id": "chat",
                    "message_id": "percent",
                    "content": "Progress 25%",
                    "sender": "Project team",
                    "sent_at": "2026-01-01T10:00:00Z",
                },
                {"chat_id": "chat", "message_id": "phase", "content": "project_phase"},
            ]
        }
        with (
            patch.object(email_integration, "get_outlook_inbox", return_value=emails),
            patch.object(teams_integration, "get_chats", return_value=chats),
            TestClient(app) as client,
        ):
            yield client

    def test_search_matches_meeting_text_and_structured_fields(self):
        with self.search_client() as client:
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

    def test_whitespace_only_returns_no_results(self):
        with self.search_client() as client:
            response = client.get("/api/search/", params={"q": " "})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json(), {"query": " ", "total_results": 0, "results": []})
            email_integration.get_outlook_inbox.assert_not_awaited()
            teams_integration.get_chats.assert_not_awaited()

    def test_search_uses_the_same_literal_term_across_all_sources(self):
        with self.search_client() as client:
            for term, item_id, todo_id in (
                ("%", "percent", "1"),
                ("_", "phase", "2"),
                ("  PHASE  ", "phase", "2"),
            ):
                with self.subTest(term=term):
                    response = client.get("/api/search/", params={"q": term})
                    self.assertEqual(response.status_code, 200, response.text)
                    self.assertCountEqual(
                        [(hit["type"], hit["id"]) for hit in response.json()["results"]],
                        [
                            ("meeting", item_id),
                            ("todo", todo_id),
                            ("email", item_id),
                            ("teams", item_id),
                        ],
                    )

    def test_teams_search_preserves_message_details(self):
        with self.search_client() as client:
            response = client.get("/api/search/", params={"q": "25%"})
            self.assertEqual(response.status_code, 200, response.text)
            teams = [hit for hit in response.json()["results"] if hit["type"] == "teams"]
            self.assertEqual(len(teams), 1)
            self.assertEqual(teams[0]["id"], "percent")
            self.assertEqual(teams[0]["snippet"], "Progress 25%")
            self.assertEqual(teams[0]["metadata"]["from"], "Project team")
            self.assertEqual(teams[0]["metadata"]["createdDateTime"], "2026-01-01T10:00:00Z")

    def test_teams_demo_messages_are_not_search_results(self):
        with self.search_client() as client:
            teams_integration.get_chats.return_value["is_dummy_data"] = True
            response = client.get("/api/search/", params={"q": "25%"})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertCountEqual(
                [hit["type"] for hit in response.json()["results"]], ["meeting", "todo", "email"]
            )

    def test_teams_search_matches_visible_html_and_preserves_plain_text(self):
        with self.search_client() as client:
            teams_integration.get_chats.return_value["messages"] = [
                {
                    "message_id": "html",
                    "content_type": "html",
                    "content": '<p class="hidden_label">Budget &amp; <b>plan</b></p>',
                },
                {
                    "message_id": "text",
                    "content_type": "text",
                    "content": "Use <tag> &amp; keep it",
                },
                {
                    "message_id": "lines",
                    "content_type": "html",
                    "content": (
                        "<style>.hidden_label { color: red }</style>"
                        '<div title="a > b">Next&nbsp;steps<br>to<strong>day</strong></div>'
                    ),
                },
            ]
            for term, expected in (
                ("budget & plan", [("html", "Budget & plan")]),
                ("hidden_label", []),
                ("<tag>", [("text", "Use <tag> &amp; keep it")]),
                ("next steps today", [("lines", "Next steps today")]),
            ):
                with self.subTest(term=term):
                    response = client.get("/api/search/", params={"q": term})
                    self.assertEqual(response.status_code, 200, response.text)
                    hits = response.json()["results"]
                    self.assertEqual([(hit["id"], hit["snippet"]) for hit in hits], expected)
