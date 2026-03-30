"""Tests for rollup CLI module."""

import json
import sys
from datetime import datetime
from unittest.mock import patch, MagicMock

import pytest

from rollup.cli import (
    _auth_header,
    _adf_to_text,
    week_window,
    extract_pr_links_from_text,
    build_ticket,
    pretty_print,
    parse_args,
    main,
    STATUS_ORDER,
)


class TestAuthHeader:
    """Tests for _auth_header."""

    def test_basic_auth(self):
        result = _auth_header("user@example.com", "token123")
        assert result.startswith("Basic ")
        assert len(result) > len("Basic ")


class TestAdfToText:
    """Tests for _adf_to_text."""

    def test_string_passthrough(self):
        assert _adf_to_text("hello") == "hello"

    def test_adf_extraction(self):
        adf = {
            "type": "doc",
            "content": [
                {"type": "paragraph", "content": [
                    {"type": "text", "text": "hello"},
                    {"type": "text", "text": "world"},
                ]}
            ],
        }
        assert _adf_to_text(adf) == "hello world"

    def test_non_dict_non_str(self):
        assert _adf_to_text(42) == "42"

    def test_empty_adf(self):
        assert _adf_to_text({"content": []}) == ""


class TestWeekWindow:
    """Tests for week_window."""

    def test_wednesday(self):
        ref = datetime(2026, 2, 18)  # Wednesday
        start, end = week_window(ref)
        assert start == "2026-02-14"  # Saturday
        assert end == "2026-02-22"    # Sunday

    def test_saturday(self):
        ref = datetime(2026, 2, 14)  # Saturday
        start, end = week_window(ref)
        assert start == "2026-02-14"
        assert end == "2026-02-22"

    def test_sunday(self):
        ref = datetime(2026, 2, 15)  # Sunday
        start, end = week_window(ref)
        assert start == "2026-02-14"
        assert end == "2026-02-22"

    def test_friday(self):
        ref = datetime(2026, 2, 20)  # Friday
        start, end = week_window(ref)
        assert start == "2026-02-14"
        assert end == "2026-02-22"

    def test_monday(self):
        ref = datetime(2026, 2, 16)  # Monday
        start, end = week_window(ref)
        assert start == "2026-02-14"
        assert end == "2026-02-22"

    def test_span_is_nine_days(self):
        ref = datetime(2026, 2, 18)
        start, end = week_window(ref)
        s = datetime.strptime(start, "%Y-%m-%d")
        e = datetime.strptime(end, "%Y-%m-%d")
        assert (e - s).days == 8  # inclusive = 9 days


class TestExtractPrLinks:
    """Tests for extract_pr_links_from_text."""

    def test_github_pr(self):
        text = "See https://github.com/org/repo/pull/42 for details"
        links = extract_pr_links_from_text(text)
        assert len(links) == 1
        assert "pull/42" in links[0]

    def test_gitlab_mr(self):
        text = "MR at https://gitlab.com/org/repo/merge_requests/7"
        links = extract_pr_links_from_text(text)
        assert len(links) == 1
        assert "merge_requests/7" in links[0]

    def test_no_links(self):
        assert extract_pr_links_from_text("no links here") == []

    def test_multiple_links(self):
        text = (
            "https://github.com/a/b/pull/1 and "
            "https://github.com/c/d/pull/2"
        )
        assert len(extract_pr_links_from_text(text)) == 2


class TestBuildTicket:
    """Tests for build_ticket."""

    def test_basic_ticket(self, sample_issues):
        issue = sample_issues[0]
        with patch("rollup.cli.fetch_dev_status_prs", return_value=[]):
            ticket = build_ticket(issue, "test.atlassian.net", "auth",
                                  "2026-02-14", "2026-02-22")

        assert ticket["key"] == "IN-100"
        assert ticket["summary"] == "Implement feature X"
        assert ticket["status"] == "In Progress"
        assert ticket["assignee"] == "Marty"
        assert ticket["labels"] == ["backend", "feature"]
        # Only the Feb 16 comment should be included (within window)
        assert len(ticket["comments"]) == 1
        assert ticket["comments"][0]["author"] == "Marty"

    def test_unassigned_ticket(self, sample_issues):
        issue = sample_issues[1]
        with patch("rollup.cli.fetch_dev_status_prs", return_value=[]):
            ticket = build_ticket(issue, "test.atlassian.net", "auth",
                                  "2026-02-14", "2026-02-22")

        assert ticket["assignee"] == "Unassigned"
        assert ticket["labels"] == []
        assert ticket["comments"] == []

    def test_pr_links_from_dev_status(self, sample_issues):
        issue = sample_issues[0]
        with patch("rollup.cli.fetch_dev_status_prs",
                    return_value=["https://github.com/org/repo/pull/99"]):
            ticket = build_ticket(issue, "test.atlassian.net", "auth",
                                  "2026-02-14", "2026-02-22")

        assert "https://github.com/org/repo/pull/99" in ticket["pr_links"]


class TestPrettyPrint:
    """Tests for pretty_print."""

    def test_empty_tickets(self, capsys):
        pretty_print([])
        captured = capsys.readouterr()
        assert "No tickets found" in captured.out

    def test_grouped_output(self, capsys):
        tickets = [
            {"key": "T-1", "summary": "task1", "status": "In Progress",
             "assignee": "A", "labels": ["x"], "pr_links": [], "comments": []},
            {"key": "T-2", "summary": "task2", "status": "Done",
             "assignee": "B", "labels": [], "pr_links": ["http://pr"],
             "comments": []},
        ]
        pretty_print(tickets)
        captured = capsys.readouterr()
        assert "IN PROGRESS" in captured.out
        assert "DONE" in captured.out
        assert "[T-1]" in captured.out
        assert "[T-2]" in captured.out

    def test_comments_shown(self, capsys):
        tickets = [
            {"key": "T-1", "summary": "task1", "status": "Done",
             "assignee": "A", "labels": [], "pr_links": [],
             "comments": [{"author": "Bob", "body": "looks good",
                           "created": "2026-02-16T10:00:00"}]},
        ]
        pretty_print(tickets)
        captured = capsys.readouterr()
        assert "Bob" in captured.out
        assert "looks good" in captured.out


class TestParseArgs:
    """Tests for parse_args."""

    def test_defaults_from_env(self, jira_env):
        args = parse_args([])
        assert args.email == "test@example.com"
        assert args.token == "fake-token"
        assert args.domain == "test.atlassian.net"
        assert args.project == "TEST"
        assert args.as_json is False
        assert args.week_of is None

    def test_cli_overrides_env(self, jira_env):
        args = parse_args([
            "--email", "other@example.com",
            "--token", "other-token",
            "--domain", "other.atlassian.net",
            "--project", "OTHER",
            "--json",
            "--week-of", "2026-02-09",
        ])
        assert args.email == "other@example.com"
        assert args.token == "other-token"
        assert args.domain == "other.atlassian.net"
        assert args.project == "OTHER"
        assert args.as_json is True
        assert args.week_of == "2026-02-09"

    def test_last_days(self, jira_env):
        args = parse_args(["--last-days", "7"])
        assert args.last_days == 7

    def test_from_to(self, jira_env):
        args = parse_args(["--from", "2026-03-01", "--to", "2026-03-15"])
        assert args.date_from == "2026-03-01"
        assert args.date_to == "2026-03-15"


class TestMain:
    """Tests for main entry point."""

    def test_missing_config_exits(self, capsys):
        with patch.dict("os.environ", {}, clear=True):
            with pytest.raises(SystemExit) as exc_info:
                main([])
            assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "missing required config" in captured.err

    def test_mutually_exclusive_date_options(self, jira_env, capsys):
        with pytest.raises(SystemExit) as exc_info:
            main(["--week-of", "2026-02-18", "--last-days", "7"])
        assert exc_info.value.code == 1
        assert "mutually exclusive" in capsys.readouterr().err

    def test_from_without_to_exits(self, jira_env, capsys):
        with pytest.raises(SystemExit) as exc_info:
            main(["--from", "2026-03-01"])
        assert exc_info.value.code == 1
        assert "--from and --to must be used together" in capsys.readouterr().err

    def test_last_days_zero_exits(self, jira_env, capsys):
        with pytest.raises(SystemExit) as exc_info:
            main(["--last-days", "0"])
        assert exc_info.value.code == 1
        assert "--last-days must be at least 1" in capsys.readouterr().err

    def test_main_from_to_range(self, jira_env, capsys):
        mock_issues = [{
            "id": "1", "key": "TEST-3",
            "fields": {
                "summary": "Range ticket",
                "status": {"name": "Done"},
                "assignee": {"displayName": "Tester"},
                "labels": [],
                "comment": {"comments": []},
            },
        }]
        with patch("rollup.cli.search_issues", return_value=mock_issues) as mock_search, \
             patch("rollup.cli.fetch_dev_status_prs", return_value=[]):
            main(["--json", "--from", "2026-03-01", "--to", "2026-03-15"])
        mock_search.assert_called_once()
        call_args = mock_search.call_args
        assert call_args[0][3] == "2026-03-01"
        assert call_args[0][4] == "2026-03-16"  # end date +1 for full-day inclusion

    def test_main_last_days(self, jira_env, capsys):
        mock_issues = []
        with patch("rollup.cli.search_issues", return_value=mock_issues), \
             patch("rollup.cli.fetch_dev_status_prs", return_value=[]):
            main(["--json", "--last-days", "7"])
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data == []

    def test_main_json_output(self, jira_env, capsys):
        mock_issues = [{
            "id": "1", "key": "TEST-1",
            "fields": {
                "summary": "Test ticket",
                "status": {"name": "Done"},
                "assignee": {"displayName": "Tester"},
                "labels": ["a"],
                "comment": {"comments": []},
            },
        }]
        with patch("rollup.cli.search_issues", return_value=mock_issues), \
             patch("rollup.cli.fetch_dev_status_prs", return_value=[]):
            main(["--json", "--week-of", "2026-02-18"])

        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert len(data) == 1
        assert data[0]["key"] == "TEST-1"

    def test_main_pretty_output(self, jira_env, capsys):
        mock_issues = [{
            "id": "1", "key": "TEST-2",
            "fields": {
                "summary": "Another ticket",
                "status": {"name": "In Progress"},
                "assignee": {"displayName": "Dev"},
                "labels": [],
                "comment": {"comments": []},
            },
        }]
        with patch("rollup.cli.search_issues", return_value=mock_issues), \
             patch("rollup.cli.fetch_dev_status_prs", return_value=[]):
            main(["--week-of", "2026-02-18"])

        captured = capsys.readouterr()
        assert "IN PROGRESS" in captured.out
        assert "[TEST-2]" in captured.out
