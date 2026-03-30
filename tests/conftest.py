"""Pytest fixtures for rollup tests."""

import pytest


@pytest.fixture
def sample_issues():
    """Sample Jira search response issues."""
    return [
        {
            "id": "10001",
            "key": "IN-100",
            "fields": {
                "summary": "Implement feature X",
                "status": {"name": "In Progress"},
                "assignee": {"displayName": "Marty"},
                "labels": ["backend", "feature"],
                "comment": {
                    "comments": [
                        {
                            "author": {"displayName": "Marty"},
                            "body": {"type": "doc", "version": 1, "content": [
                                {"type": "paragraph", "content": [
                                    {"type": "text", "text": "Started working on this"}
                                ]}
                            ]},
                            "created": "2026-02-16T10:00:00.000-0800",
                        },
                        {
                            "author": {"displayName": "Alice"},
                            "body": {"type": "doc", "version": 1, "content": [
                                {"type": "paragraph", "content": [
                                    {"type": "text", "text": "Old comment"}
                                ]}
                            ]},
                            "created": "2026-01-01T10:00:00.000-0800",
                        },
                    ]
                },
            },
        },
        {
            "id": "10002",
            "key": "IN-101",
            "fields": {
                "summary": "Fix bug Y",
                "status": {"name": "Done"},
                "assignee": None,
                "labels": [],
                "comment": {"comments": []},
            },
        },
    ]


@pytest.fixture
def jira_env(monkeypatch):
    """Set Jira environment variables for testing."""
    monkeypatch.setenv("JIRA_EMAIL", "test@example.com")
    monkeypatch.setenv("JIRA_API_TOKEN", "fake-token")
    monkeypatch.setenv("JIRA_DOMAIN", "test.atlassian.net")
    monkeypatch.setenv("PROJECT_KEY", "TEST")
