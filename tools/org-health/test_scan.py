"""Tests of the parts of scan.py that decide what counts as healthy. Run: python3 -m unittest discover tools/org-health"""

import contextlib
import datetime as dt
import io
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scan  # noqa: E402


def normal_reply(path):
    if path.endswith("/actions/cache/usage"):
        return {"active_caches_size_in_bytes": 0}
    if "/branches/" in path and "/rules/" not in path:
        return {"protected": True}
    if "/pulls?" in path or "/dependabot/alerts" in path:
        return []
    return None


def public(name="r"):
    return {"id": sum(map(ord, name)), "name": name, "default_branch": "main", "license": None, "archived": False, "visibility": "public"}


def fake_run(rc, err="", out="[]"):
    return lambda cmd, **kw: types.SimpleNamespace(returncode=rc, stdout=out, stderr=err)


@mock.patch("time.sleep", lambda s: None)
class ErrorsAreNotPasses(unittest.TestCase):
    def test_an_expected_absence_is_none(self):
        with mock.patch.object(subprocess, "run", fake_run(1, "gh: Not Found (HTTP 404)")):
            self.assertIsNone(scan.gh("repos/x/y", None, absent=(404,)))

    def test_an_unexpected_404_stops_the_scan(self):
        with mock.patch.object(subprocess, "run", fake_run(1, "gh: Not Found (HTTP 404)")):
            with self.assertRaises(scan.ScanError):
                scan.gh("repos/x/y", None)

    def test_a_refusal_is_not_retried(self):
        calls = []
        def run(cmd, **kw):
            calls.append(cmd)
            return types.SimpleNamespace(returncode=1, stdout="", stderr="gh: Forbidden (HTTP 403)")
        with mock.patch.object(subprocess, "run", run):
            with self.assertRaises(scan.ScanError):
                scan.gh("repos/x/y", None)
        self.assertEqual(len(calls), 1)

    def test_a_server_error_is_retried_then_stops(self):
        calls = []
        def run(cmd, **kw):
            calls.append(cmd)
            return types.SimpleNamespace(returncode=1, stdout="", stderr="gh: Server Error (HTTP 500)")
        with mock.patch.object(subprocess, "run", run):
            with self.assertRaises(scan.ScanError):
                scan.gh("repos/x/y", None)
        self.assertEqual(len(calls), 3)

    def test_a_403_that_says_the_feature_is_off_is_an_absence(self):
        err = "gh: Dependabot alerts are disabled for this repository. (HTTP 403)"
        with mock.patch.object(subprocess, "run", fake_run(1, err)):
            self.assertIsNone(scan.gh("repos/x/y/dependabot/alerts", None, absent=(403, 404)))

    def test_a_rate_limit_403_is_retried_then_stops_not_an_absence(self):
        calls = []

        def run(cmd, **kw):
            calls.append(cmd)
            return types.SimpleNamespace(returncode=1, stdout="", stderr="gh: API rate limit exceeded for installation ID 1. (HTTP 403)")

        with mock.patch.object(subprocess, "run", run):
            with self.assertRaises(scan.ScanError):
                scan.gh("repos/x/y/dependabot/alerts", None, absent=(403, 404))
        self.assertEqual(len(calls), 3)

    def test_a_secondary_rate_limit_is_not_an_absence_either(self):
        err = "gh: You have exceeded a secondary rate limit. Please wait a few minutes before you try again. (HTTP 403)"
        with mock.patch.object(subprocess, "run", fake_run(1, err)):
            with self.assertRaises(scan.ScanError):
                scan.gh("repos/x/y/code-scanning/analyses", None, absent=(403, 404))

    def test_a_403_for_a_missing_app_permission_stops_the_scan(self):
        err = "gh: Resource not accessible by integration (HTTP 403)"
        with mock.patch.object(subprocess, "run", fake_run(1, err)):
            with self.assertRaises(scan.ScanError):
                scan.gh("repos/x/y/dependabot/alerts", None, absent=(403, 404))

    def test_a_failed_report_lookup_stops_instead_of_creating_a_duplicate(self):
        with mock.patch.object(subprocess, "run", fake_run(1, "gh: Bad credentials (HTTP 401)")):
            with self.assertRaises(scan.ScanError):
                scan.previous_state("token")


class CacheCheck(unittest.TestCase):
    GB = 2**30

    def setUp(self):
        scan.NOT_CHECKED.clear()

    def gh_returning(self, usage_gb, limit_response):
        def gh(path, token, paginate=False, absent=()):
            if "/actions/cache/usage" in path:
                return {"active_caches_size_in_bytes": int(usage_gb * self.GB)}
            if "/actions/cache/storage-limit" in path:
                if isinstance(limit_response, Exception):
                    raise limit_response
                return limit_response
            return normal_reply(path)
        return gh

    def scan_repo_with(self, usage_gb, limit_response=None):
        repo = {"name": "r", "default_branch": "main", "license": {"spdx_id": "MIT"}}
        with mock.patch.object(scan, "gh", self.gh_returning(usage_gb, limit_response)), \
             mock.patch.object(scan, "branch_tips", return_value={"main": scan.TODAY.isoformat()}), \
             mock.patch.object(scan, "default_branch_ci", return_value=None):
            return scan.scan_repo(repo, None)

    def test_above_80_percent_of_the_default_limit_is_reported_with_its_size(self):
        self.assertEqual(self.scan_repo_with(9.9)["cache"], "9.9 of 10 GB")

    def test_below_80_percent_is_not_reported(self):
        self.assertNotIn("cache", self.scan_repo_with(7.9))

    def test_a_configured_larger_limit_is_used(self):
        self.assertNotIn("cache", self.scan_repo_with(9.9, {"max_cache_size_gb": 150}))
        self.assertEqual(self.scan_repo_with(130, {"max_cache_size_gb": 150})["cache"], "130.0 of 150 GB")

    def test_where_no_limit_is_configured_the_default_is_used(self):
        self.assertEqual(self.scan_repo_with(9.9, None)["cache"], "9.9 of 10 GB")
        with self.assertRaises(scan.ScanError):
            self.scan_repo_with(9.9, {"unexpected": "shape"})

    def test_an_unexpected_failure_to_read_the_limit_stops_the_scan_not_a_guess(self):
        with self.assertRaises(scan.ScanError):
            self.scan_repo_with(9.9, scan.ScanError("gh api: Server Error (HTTP 500)"))

    def test_the_402_of_a_free_plan_is_asked_for_as_an_expected_absence(self):
        seen = {}

        def gh(path, token, paginate=False, absent=()):
            if "/storage-limit" in path:
                seen["absent"] = absent
            return None

        with mock.patch.object(scan, "gh", gh):
            scan.cache_limit_bytes("repos/o/r", None)
        self.assertIn(402, seen["absent"])
        self.assertIn(404, seen["absent"])
        self.assertNotIn(403, seen["absent"])

    def test_a_missing_app_permission_skips_this_check_and_says_so(self):
        with mock.patch.object(scan, "gh", side_effect=scan.ScanError("gh api: Resource not accessible by integration (HTTP 403)")):
            self.assertIsNone(scan.cache_usage("repos/o/r", None))
        self.assertIn(("cache", "r"), scan.NOT_CHECKED)

    def test_any_other_failure_still_stops_the_scan(self):
        with mock.patch.object(scan, "gh", side_effect=scan.ScanError("gh api: Server Error (HTTP 500)")):
            with self.assertRaises(scan.ScanError):
                scan.cache_usage("repos/o/r", None)

    def test_the_report_names_a_check_that_could_not_be_made(self):
        scan.NOT_CHECKED["cache", "r"] = "unavailable"
        text = scan.render({c: {} for c in scan.CHECKS}, {}, [], {}, 3)
        self.assertIn("Not checked", text)
        self.assertIn("last known result", text)

    def test_a_skipped_check_keeps_its_last_known_result_and_is_not_reported_as_fixed(self):
        def scan_repo(repo, token):
            scan.NOT_CHECKED["cache", "r"] = "unavailable"  # this month the App cannot read the cache
            return {}

        repos = [public("r")]
        before = {"cache": {"r": "9.9 of 10 GB"}}
        out = io.StringIO()
        with mock.patch.object(scan, "gh", return_value=repos), \
             mock.patch.object(scan, "scan_repo", scan_repo), \
             mock.patch.object(scan, "load_exceptions", return_value=({}, [])), \
             mock.patch.object(scan, "previous_state", return_value=([], before)), \
             contextlib.redirect_stdout(out):
            scan.scan(types.SimpleNamespace(dry_run=True, summary_file=None))
        text = out.getvalue()
        self.assertNotIn("Fixed since", text)
        self.assertIn("`r` (9.9 of 10 GB)", text)  # still listed as it was last month
        self.assertIn("Nothing changed", text)


class FirstScanWording(unittest.TestCase):
    def setUp(self):
        scan.NOT_CHECKED.clear()

    def test_the_first_scan_does_not_claim_that_nothing_changed(self):
        text = scan.render({c: {} for c in scan.CHECKS}, {}, [], {}, 3)
        self.assertIn("first scan", text)
        self.assertNotIn("no change", text)

    def test_a_later_scan_says_no_change_when_nothing_changed(self):
        changes = {c: {"new": [], "fixed": []} for c in scan.CHECKS}
        text = scan.render({c: {} for c in scan.CHECKS}, {}, [], changes, 3)
        self.assertIn("no change", text)
        self.assertNotIn("first scan", text)


class OnlyPublicActiveRepositories(unittest.TestCase):
    """The report is public, so a non-public repository must never be scanned or named."""

    def test_private_internal_and_archived_repositories_are_left_out(self):
        listing = [
            {"id": 1, "name": "open", "archived": False, "visibility": "public", "private": False},
            {"name": "secret", "archived": False, "visibility": "private", "private": True},
            {"name": "staff", "archived": False, "visibility": "internal", "private": False},
            {"name": "old", "archived": True, "visibility": "public", "private": False},
            {"name": "no-visibility-field-private", "archived": False, "private": True},

        ]
        names = [r["name"] for r in scan.select_repos(listing)]
        self.assertEqual(names, ["open"])


class EmptyRepository(unittest.TestCase):
    """An empty repository has no default branch; it must be reported, not abort the whole scan."""

    def scan_with(self, branches, default):
        asked = []

        def gh(path, token, paginate=False, absent=()):
            asked.append(path)
            return normal_reply(path)

        repo = {"name": "r", "default_branch": default, "license": {"spdx_id": "MIT"}}
        with mock.patch.object(scan, "gh", gh), \
             mock.patch.object(scan, "branch_tips", return_value={b["name"]: scan.TODAY.isoformat() for b in branches}), \
             mock.patch.object(scan, "default_branch_ci", return_value=None):
            return scan.scan_repo(repo, None), asked

    def test_an_empty_repository_is_reported_and_does_not_stop_the_scan(self):
        failed, asked = self.scan_with([], None)
        self.assertIn("empty", failed)
        self.assertNotIn("protection", failed)
        self.assertFalse([p for p in asked if "/branches/" in p or "/commits" in p])

    def test_a_branch_name_is_encoded_in_the_urls(self):
        _, asked = self.scan_with([{"name": "release#1/x"}], "release#1/x")
        branch_calls = [p for p in asked if "/branches/" in p or "/commits?" in p]
        self.assertTrue(branch_calls)
        for p in branch_calls:
            self.assertIn("release%231%2Fx", p)
            self.assertNotIn("release#1", p)

    def test_a_repository_with_a_branch_is_not_empty(self):
        failed, _ = self.scan_with([{"name": "main"}], "main")
        self.assertNotIn("empty", failed)


class MonthlyComment(unittest.TestCase):
    def setUp(self):
        self.state = {c: {} for c in scan.CHECKS}
        self.state["licence"] = {"a": "", "b": ""}
        self.changes = {c: {"new": [], "fixed": []} for c in scan.CHECKS}

    def test_a_quiet_month_still_mentions_the_duty_holder(self):
        text = scan.monthly_comment(self.state, self.changes, 46, True)
        self.assertTrue(text.startswith(f"@{scan.DUTY_HOLDER} "))
        self.assertIn("Nothing changed", text)

    def test_what_is_new_and_fixed_is_listed(self):
        self.changes["licence"] = {"new": ["b"], "fixed": ["c"]}
        text = scan.monthly_comment(self.state, self.changes, 46, True)
        self.assertIn("Newly reported failures", text)
        self.assertIn("`b`", text)
        self.assertIn("Fixed since the last scan: 1", text)

    def test_many_new_findings_leave_a_short_comment(self):
        self.changes["licence"]["new"] = [f"repo-{n:03d}" for n in range(100)]
        self.changes["protection"]["new"] = ["other"]
        text = scan.monthly_comment(self.state, self.changes, 101, True)
        self.assertIn("repo-004", text)
        self.assertNotIn("repo-005", text)
        self.assertIn("96 more in the report", text)

    def test_the_first_scan_says_so(self):
        self.assertIn("first scan", scan.monthly_comment(self.state, {}, 46, False))


class ReadmeLinks(unittest.TestCase):
    """The `links` check: a link counts as dead only on a definite sign, never on a noisy network."""

    def setUp(self):
        scan.LINK_CACHE.clear()
        scan.DEAD_LINKS.clear()

    def test_links_are_found_in_markdown_html_and_plain_text_without_trailing_punctuation(self):
        text = ("See [a](https://a.org/x), <https://b.org/y>, <a href=\"https://c.org/z\">c</a> and https://d.org/w.\n"
                "Again [a](https://a.org/x#frag).")
        self.assertEqual(scan.readme_links(text), ["https://a.org/x", "https://b.org/y", "https://c.org/z", "https://d.org/w"])

    def test_balanced_parentheses_belong_to_the_url_and_the_closing_one_of_markdown_does_not(self):
        text = "[S](https://en.wikipedia.org/wiki/Source_(programming_language)) and [T](https://t.org/a_(b)_(c)) and (see https://u.org/x)."
        self.assertEqual(scan.readme_links(text), ["https://en.wikipedia.org/wiki/Source_(programming_language)", "https://t.org/a_(b)_(c)", "https://u.org/x"])

    def test_links_in_code_blocks_and_code_spans_are_examples_not_links(self):
        text = "```sh\nvendor.sh https://example-base.org/py-slang file.js\n```\nUse `https://inline.org/x` or [real](https://real.org/r)."
        self.assertEqual(scan.readme_links(text), ["https://real.org/r"])

    def test_a_trailing_underscore_or_bang_inside_a_markdown_destination_is_part_of_the_url(self):
        text = "[a](https://host.org/page_) [b](https://host.org/hi!) see https://p.org/q. (see https://u.org/x)."
        self.assertEqual(scan.readme_links(text), ["https://host.org/hi!", "https://host.org/page_", "https://p.org/q", "https://u.org/x"])

    def test_a_link_between_delimiters_is_exactly_what_is_written(self):
        text = '<https://a.org/page_> <a href="https://b.org/hi!">b</a> [c](https://c.org/x*) ![i](https://d.org/img_.png)'
        self.assertEqual(scan.readme_links(text), ["https://a.org/page_", "https://b.org/hi!", "https://c.org/x*", "https://d.org/img_.png"])

    def test_a_markdown_destination_may_have_a_title(self):
        self.assertEqual(scan.readme_links('[t](https://t.org/a "the title") and [u](https://u.org/b_(c))'),
                         ["https://t.org/a", "https://u.org/b_(c)"])

    def test_a_placeholder_is_skipped_only_if_it_is_the_whole_hostname(self):
        skipped = ["http://localhost", "http://localhost:4000/x", "https://example.com", "https://example.org/a",
                   "http://127.0.0.1:8080", "http://0.0.0.0/", "https://your-source-academy-url/mission-control"]
        kept = ["https://example.com.au/page", "https://localhost.example.org/page", "https://127.example.com/", "https://examples.org/"]
        for u in skipped:
            self.assertEqual(scan.readme_links(f"see {u} now"), [], u)
        for u in kept:
            self.assertEqual(scan.readme_links(f"see {u} now"), [u], u)

    def test_an_unclosed_fence_hides_the_rest_of_the_text(self):
        text = "[real](https://real.org/r)\n\n```sh\ncurl https://example-cmd.org/x\n(no closing fence)"
        self.assertEqual(scan.readme_links(text), ["https://real.org/r"])

    def test_an_indented_code_block_is_code_but_a_list_continuation_and_a_lazy_line_are_not(self):
        text = ("Intro [one](https://one.org/a)\n\n"
                "    curl https://indented-code.org/x\n\n"
                "- an item\n\n"
                "    continues the item: [two](https://two.org/b)\n\n"
                "A paragraph\n    lazy continuation [three](https://three.org/c)\n")
        self.assertEqual(scan.readme_links(text), ["https://one.org/a", "https://three.org/c", "https://two.org/b"])

    def test_every_line_of_an_indented_block_is_code(self):
        text = "Intro\n\n    echo example\n    https://dead.example.org/x\n\n    https://also-code.org/y\n\nThen [real](https://real.org/r)"
        self.assertEqual(scan.readme_links(text), ["https://real.org/r"])

    def test_a_fence_marker_in_an_indented_block_is_content_not_an_opener(self):
        text = "Intro\n\n    ```\n    https://example-code.org/a\n\n[real](https://real.org/r)\n"
        self.assertEqual(scan.readme_links(text), ["https://real.org/r"])

    def test_a_fence_inside_a_list_item_may_be_indented_more(self):
        text = "- item\n\n    ```sh\n    curl https://inside.org/x\n    ```\n\n[real](https://real.org/r)\n"
        self.assertEqual(scan.readme_links(text), ["https://real.org/r"])

    def test_html_comments_are_not_links_an_unclosed_one_hides_the_rest(self):
        self.assertEqual(scan.readme_links("<!-- [old](https://dead.org/x) -->\n[real](https://real.org/r)"), ["https://real.org/r"])
        self.assertEqual(scan.readme_links("[real](https://real.org/r)\n<!-- never closed [x](https://hidden.org/y)"), ["https://real.org/r"])

    def test_windows_line_endings_do_not_turn_a_closed_fence_into_an_open_one(self):
        text = "```sh\r\ncurl https://inside.org/a\r\n```\r\n\r\n[real](https://real.org/r)\r\n"
        self.assertEqual(scan.readme_links(text), ["https://real.org/r"])

    def test_a_code_span_ends_at_a_run_of_backticks_as_long_as_its_opening_one(self):
        text = "``tick ` https://dead.example.org/x`` and `https://one.org/y` and [real](https://real.org/r)"
        self.assertEqual(scan.readme_links(text), ["https://real.org/r"])

    def test_triple_backticks_inside_a_line_are_a_code_span_not_a_fence(self):
        text = "```https://span.org/a``` is code.\n\n[real](https://real.org/r)"
        self.assertEqual(scan.readme_links(text), ["https://real.org/r"])

    def test_a_closing_fence_is_alone_on_its_line(self):
        text = "```sh\n```not-a-close\nhttps://inside.org/a\n```  \n[real](https://real.org/r)"
        self.assertEqual(scan.readme_links(text), ["https://real.org/r"])

    def test_character_references_in_attributes_and_destinations_are_decoded(self):
        text = '<a href="https://h.org/a&amp;b">x</a> [y](https://h.org/c&amp;d) <https://h.org/e&amp;f>'
        self.assertEqual(scan.readme_links(text), ["https://h.org/a&b", "https://h.org/c&d", "https://h.org/e&amp;f"])

    def test_a_longer_fence_is_closed_only_by_a_fence_as_long(self):
        text = "````md\n```sh\ncurl https://inside.org/a\n```\nstill code https://inside.org/b\n````\n[real](https://real.org/r)"
        self.assertEqual(scan.readme_links(text), ["https://real.org/r"])

    def test_a_dollar_sign_is_a_valid_url_character_only_template_syntax_is_a_placeholder(self):
        self.assertEqual(scan.readme_links("[a](https://h.org/api/$metadata) [b](https://h.org/{id}) [c](https://h.org/${VAR}/x)"),
                         ["https://h.org/api/$metadata"])

    def test_html_attributes_may_have_spaces_around_the_equals_sign_and_other_quotes(self):
        text = """<a href = "https://a.org/page_">a</a> <a href='https://b.org/p_'>b</a> <img src=https://c.org/i_.png>"""
        self.assertEqual(scan.readme_links(text), ["https://a.org/page_", "https://b.org/p_", "https://c.org/i_.png"])

    def ask_with(self, reason):
        with mock.patch.object(scan.socket, "getaddrinfo", side_effect=reason):
            return scan.http_status("https://x.org/")

    def test_only_a_missing_host_is_dns_a_temporary_resolver_failure_is_not(self):
        import socket
        self.assertEqual(self.ask_with(socket.gaierror(socket.EAI_NONAME, "not known")), "dns")
        self.assertIsNone(self.ask_with(socket.gaierror(socket.EAI_AGAIN, "temporary failure")))
        self.assertIsNone(self.ask_with(OSError("connection reset")))

    def test_placeholders_and_templates_are_not_links(self):
        text = "http://localhost:4000 https://example.com/a https://your-source-academy-url/x https://h.org/{id} http://127.0.0.1/"
        self.assertEqual(scan.readme_links(text), [])

    def test_only_404_410_and_a_missing_host_twice_are_dead(self):
        for answer in (404, 410, "dns"):
            self.assertTrue(scan.is_dead("u", fetch=lambda u, a=answer: a, sleep=lambda s: None), answer)

    def test_a_link_that_is_refused_slow_or_broken_is_not_dead(self):
        for answer in (200, 301, 403, 429, 500, 503, None):
            self.assertFalse(scan.is_dead("u", fetch=lambda u, a=answer: a, sleep=lambda s: None), answer)

    def test_a_404_that_goes_away_on_the_second_try_is_not_dead(self):
        answers = iter([404, 200])
        self.assertFalse(scan.is_dead("u", fetch=lambda u: next(answers), sleep=lambda s: None))

    def test_a_dead_link_is_asked_twice_with_a_pause(self):
        asked, slept = [], []
        scan.is_dead("u", fetch=lambda u: asked.append(u) or 404, sleep=slept.append)
        self.assertEqual((len(asked), len(slept)), (2, 1))

    def test_a_link_used_in_many_readmes_is_asked_once(self):
        asked = []
        with mock.patch.object(scan, "http_status", lambda u: asked.append(u) or 404), mock.patch("time.sleep", lambda s: None):
            first = scan.dead_links("[x](https://gone.org/a)")
            second = scan.dead_links("[y](https://gone.org/a)")
        self.assertEqual((first, second), (["https://gone.org/a"], ["https://gone.org/a"]))
        self.assertEqual(len(asked), 2)  # the two tries of one question, not four

    def scan_repo_with_readme(self, readme_json):
        def gh(path, token, paginate=False, absent=()):
            if path.endswith("/readme"):
                return readme_json
            return normal_reply(path)
        repo = {"name": "r", "default_branch": "main", "license": {"spdx_id": "MIT"}}
        with mock.patch.object(scan, "gh", gh), \
             mock.patch.object(scan, "branch_tips", return_value={"main": scan.TODAY.isoformat()}), \
             mock.patch.object(scan, "default_branch_ci", return_value=None):
            return scan.scan_repo(repo, None)

    def readme(self, text):
        import base64
        return {"encoding": "base64", "content": base64.b64encode(text.encode()).decode()}

    def test_a_readme_with_a_dead_link_is_reported_with_the_count_and_the_link_is_kept_for_the_report(self):
        with mock.patch.object(scan, "http_status", lambda u: 404 if "gone" in u else 200), mock.patch("time.sleep", lambda s: None):
            failed = self.scan_repo_with_readme(self.readme("[a](https://gone.org/a) [b](https://ok.org/b)"))
        self.assertEqual(failed.get("links"), "1")
        self.assertEqual(scan.DEAD_LINKS["r"], [1])

    def test_a_readme_with_only_working_links_or_none_is_not_reported(self):
        with mock.patch.object(scan, "http_status", lambda u: 200):
            self.assertNotIn("links", self.scan_repo_with_readme(self.readme("[b](https://ok.org/b)")))
            self.assertNotIn("links", self.scan_repo_with_readme(self.readme("no links here")))
            self.assertNotIn("links", self.scan_repo_with_readme(None))  # no README: the `readme` check reports that

    def test_the_report_lists_the_dead_links_only_of_repositories_that_still_fail(self):
        scan.DEAD_LINKS.update({"a": [3], "b": [5]})
        state = {c: {} for c in scan.CHECKS}
        state["links"] = {"a": "1"}  # "b" has an exception
        body = scan.render(state, {}, [], {}, 2)
        self.assertIn("/a#readme), source lines: 3", body)
        self.assertNotIn("/b#readme", body)


class Pagination(unittest.TestCase):
    def test_multiple_rest_pages_and_invalid_successful_responses(self):
        for raw, expected in [("[[1,2],[3]]", [1, 2, 3]), ("[[]]", [])]:
            with mock.patch.object(scan, "run_gh", return_value=raw) as call:
                self.assertEqual(scan.gh("endpoint", None, paginate=True), expected)
                self.assertIn("--slurp", call.call_args.args[0])
        for raw in ("", "[", "null", "[]", "{}", "[[1],{}]"):
            with self.subTest(raw=raw), mock.patch.object(scan, "run_gh", return_value=raw):
                with self.assertRaises(scan.ScanError):
                    scan.gh("endpoint", None, paginate=True)

    def test_a_later_page_failure_is_not_an_expected_absence(self):
        error = "gh: Not Found (HTTP 404)"
        with mock.patch.object(subprocess, "run", fake_run(1, error, '[{"status":"404"}]')):
            self.assertIsNone(scan.gh("endpoint", None, paginate=True, absent=(404,)))
        for raw in ('[[1],{"status":"404"}]', '[[1],'):
            with mock.patch.object(subprocess, "run", fake_run(1, error, raw)), self.assertRaises(scan.ScanError):
                scan.gh("endpoint", None, paginate=True, absent=(404,))


class BranchAge(unittest.TestCase):
    def page(self, name, more=False, total=1):
        node = {"name": name, "target": {"committedDate": scan.TODAY.isoformat()}}
        return {"data": {"repository": {"visibility": "PUBLIC", "isArchived": False,
                "refs": {"totalCount": total, "nodes": [node], "pageInfo": {"hasNextPage": more, "endCursor": "end"}}}}}

    def test_tip_dates_across_pages(self):
        with mock.patch.object(scan, "pages", return_value=[self.page("a", True, 2), self.page("b", False, 2)]):
            self.assertEqual(set(scan.branch_tips("r", None)), {"a", "b"})

    def test_partial_pages_private_transitions_and_unreadable_tips_abort(self):
        bad_date, private = self.page("a"), self.page("a")
        bad_date["data"]["repository"]["refs"]["nodes"][0]["target"]["committedDate"] = None
        private["data"]["repository"]["visibility"] = "PRIVATE"
        for pages in ([bad_date], [private], [self.page("a", True)], [self.page("a", total=2)],
                      [dict(self.page("a"), errors=[{}])], [self.page("a", True, 2), self.page("a", total=2)]):
            with self.subTest(pages=pages), mock.patch.object(scan, "pages", return_value=pages):
                with self.assertRaises(scan.ScanError):
                    scan.branch_tips("r", None)

    def test_strict_boundary_for_branches_and_prs_preserves_branch_count(self):
        cutoff = scan.TODAY - dt.timedelta(days=180)
        old = (cutoff - dt.timedelta(seconds=1)).isoformat()
        tips = {"main": old, "protected-release": old, **{f"b{i}": cutoff.isoformat() for i in range(29)}}
        def gh(path, token, **kwargs):
            if "/pulls?" in path:
                return [{"number": 1, "state": "open", "created_at": old},
                        {"number": 2, "state": "open", "created_at": cutoff.isoformat()}]
            return normal_reply(path)
        with mock.patch.object(scan, "gh", gh), mock.patch.object(scan, "branch_tips", return_value=tips), \
             mock.patch.object(scan, "default_branch_ci", return_value=None):
            findings = scan.scan_repo(public(), None)
        self.assertEqual(findings["stale-branches"], "1")
        self.assertEqual(findings["branches"], "31")
        self.assertEqual(findings["stale-prs"], "1 of 2")


class WorkflowHealth(unittest.TestCase):
    def setUp(self):
        scan.NOT_CHECKED.clear()

    def check(self, runs, workflows=None, default="main", files=None, current_run=None, repository="o/r"):
        workflows = workflows if workflows is not None else [self.workflow(1)]
        page = {"total_count": len(workflows), "workflows": workflows}

        def response(path, token, absent=()):
            import urllib.parse
            url = urllib.parse.urlsplit(path)
            args = urllib.parse.parse_qs(url.query)
            if "/contents/" in url.path:
                self.assertEqual(args, {"ref": [default]})
                current = {w["path"] for w in workflows if w["path"].startswith(".github/workflows/")} if files is None else files
                return [{"path": path, "name": path.rsplit("/", 1)[1], "type": "file"} for path in current]
            wid = int(url.path.split("/")[-2])
            event = args["event"][0]
            limit = 2 if current_run and event == "schedule" else 1
            self.assertEqual((args["branch"], args["per_page"]), ([default], [str(limit)]))
            self.assertIn(event, scan.CI_EVENTS)
            run = runs.get((wid, event))
            if run is None:
                return {"total_count": 0, "workflow_runs": []}
            records = run if isinstance(run, list) else [run]
            return {"total_count": len(records), "workflow_runs": [
                {"id": run_id, "head_branch": default, "workflow_id": wid, "event": event,
                 "created_at": (scan.TODAY + dt.timedelta(seconds=run_id)).isoformat(), "status": status,
                 "conclusion": conclusion} for run_id, status, conclusion in records[:limit]]}

        env = {"GITHUB_REPOSITORY": repository, "GITHUB_RUN_ID": str(current_run or ""), "GITHUB_EVENT_NAME": "schedule"}
        with mock.patch.dict(os.environ, env), mock.patch.object(scan, "pages", return_value=[page]), mock.patch.object(scan, "gh", response):
            return scan.default_branch_ci("repos/" + repository, default, None)

    def workflow(self, wid, path=None, state="active"):
        return {"id": wid, "path": path or f".github/workflows/ci{wid}.yml", "state": state}

    def test_two_active_workflows_newer_green_does_not_mask_other_failure(self):
        workflows = [self.workflow(1), self.workflow(2), self.workflow(3, "dynamic/dependabot/dependabot-updates"),
                     self.workflow(4, state="disabled_manually")]
        runs = {(1, "push"): (1, "completed", "failure"), (2, "schedule"): (20, "completed", "success"),
                (3, "push"): (4, "completed", "failure"), (4, "push"): (4, "completed", "failure")}
        self.assertEqual(self.check(runs, workflows, "release#1/x"), "1 workflow(s)")
        runs[1, "workflow_dispatch"] = (30, "completed", "success")
        self.assertIsNone(self.check(runs, workflows))
        self.assertFalse(scan.NOT_CHECKED)

    def test_eligible_failure_conclusions(self):
        for conclusion in scan.CI_FAILURE:
            self.assertEqual(self.check({(1, "workflow_dispatch"): (1, "completed", conclusion)}), "1 workflow(s)")

    def test_absent_pending_and_cancelled_runs_are_not_green(self):
        for runs in ({}, {(1, "push"): (1, "in_progress", None)}, {(1, "workflow_dispatch"): (1, "completed", "cancelled")}):
            scan.NOT_CHECKED.clear()
            self.assertIsNone(self.check(runs))
            self.assertIn(("ci", "r"), scan.NOT_CHECKED)

    def test_current_scan_does_not_mask_its_predecessor(self):
        runs = {(1, "schedule"): [(3, "in_progress", None), (2, "completed", "failure")]}
        self.assertEqual(self.check(runs, current_run=3), "1 workflow(s)")
        self.assertFalse(scan.NOT_CHECKED)
        self.assertIsNone(self.check(runs, current_run=4))
        self.assertIn(("ci", "r"), scan.NOT_CHECKED)

    def test_manual_preview_of_the_report_does_not_clear_a_scheduled_failure(self):
        workflows = [self.workflow(1, ".github/workflows/org-health.yml")]
        runs = {(1, "schedule"): (1, "completed", "failure"), (1, "workflow_dispatch"): (2, "completed", "success")}
        self.assertEqual(self.check(runs, workflows, repository=scan.REPORT_REPO), "1 workflow(s)")
        self.assertIsNone(self.check(runs, workflows))

    def test_missing_runs_are_not_masked_by_a_passing_workflow(self):
        self.assertIsNone(self.check({(1, "push"): (1, "completed", "success")}, [self.workflow(1), self.workflow(2)]))
        self.assertIn("without an eligible", scan.NOT_CHECKED["ci", "r"])

    def test_deleted_definition_does_not_report_an_old_failure(self):
        workflows = [self.workflow(1), self.workflow(2), self.workflow(3, "dynamic/github-code-scanning/codeql")]
        observed = {(1, "push"): (3, "completed", "failure"),
                    (2, "push"): (4, "completed", "success"), (3, "schedule"): (5, "completed", "failure")}
        self.assertEqual(self.check(observed, workflows, files={workflows[1]["path"]}), "1 workflow(s)")
        self.assertFalse(scan.NOT_CHECKED)

    def test_no_workflows_and_incomplete_workflow_directory(self):
        self.assertIsNone(self.check({}, []))
        self.assertEqual(scan.NOT_CHECKED["ci", "r"], "no active workflows")
        for bad in ({"type": "file"}, [{}] * 1000, [{"type": "file", "path": "../unrelated", "name": "ci.yml"}]):
            with self.subTest(bad=type(bad)), mock.patch.object(scan, "gh", return_value=bad), self.assertRaises(scan.ScanError):
                scan.workflow_files("repos/o/r", "main", None)

    def test_unknown_state_missing_read_or_incomplete_envelope_aborts(self):
        with self.assertRaises(scan.ScanError):
            self.check({(1, "push"): (1, "completed", "unexpected")})
        for envelope in ({"total_count": 2, "workflows": [self.workflow(1)]},
                         {"total_count": 1, "workflows": [self.workflow(1)]}):
            with mock.patch.object(scan, "pages", return_value=[envelope]), \
                 mock.patch.object(scan, "workflow_files", return_value={self.workflow(1)["path"]}), \
                 mock.patch.object(scan, "gh", return_value={"total_count": 1, "workflow_runs": []}):
                with self.assertRaises(scan.ScanError):
                    scan.default_branch_ci("repos/o/r", "main", None)
        with mock.patch.object(scan, "pages", side_effect=scan.ScanError("HTTP 403")), self.assertRaises(scan.ScanError):
            scan.default_branch_ci("repos/o/r", "main", None)



class Exceptions(unittest.TestCase):
    def config(self, content):
        with tempfile.NamedTemporaryFile("w") as f:
            f.write(content)
            f.flush()
            return scan.load_exceptions(f.name)

    def entry(self, expires, check="ci", reason="documented exception"):
        return f'[[exception]]\nrepo="r"\ncheck="{check}"\nreason="{reason}"\nexpires={expires}\n'

    def test_expiry_is_inclusive_and_then_reapplies(self):
        today = scan.TODAY.date()
        active, expired = self.config(self.entry(today) + self.entry(today - dt.timedelta(days=1), "licence"))
        self.assertEqual(set(active), {("r", "ci")})
        self.assertEqual([e["check"] for e in expired], ["licence"])

    def test_duplicates_unknown_checks_blank_reasons_and_bad_dates_are_rejected(self):
        e = self.entry("2030-01-01")
        for config in (e + e, self.entry("2030-01-01", "typo"), self.entry("2030-01-01", reason=" "),
                       self.entry('"never"'), self.entry("2026-02-30"), "other=[]", 'exception="r"'):
            with self.subTest(config=config), self.assertRaises((scan.ScanError, ValueError)):
                self.config(config)


class LivingIssue(unittest.TestCase):

    def state(self):
        return {c: {} for c in scan.CHECKS}

    def issue(self, before):
        return {"number": 75, "title": scan.TITLE, "state": "open", "user": {"login": "github-actions[bot]"},
                "body": f"body\n{scan.MARKER} {json.dumps(before)} -->", "assignees": [{"login": "previous"}]}

    def test_pinned_issue_only_and_corrupt_baselines_abort(self):
        issue = self.issue(self.state())
        with mock.patch.object(scan, "gh", return_value=issue) as api:
            self.assertEqual(scan.previous_state("read"), (["previous"], self.state()))
            api.assert_called_once_with("repos/source-academy/docs/issues/75", "read")
        for changes in ({"number": 76}, {"title": "other"}, {"state": "closed"}, {"pull_request": {}},
                        {"body": "missing"}, {"body": scan.MARKER + " null -->"}, {"body": issue["body"] * 2},
                        {"body": scan.MARKER + ' {"ci":[]} -->'}):
            with self.subTest(changes=changes), mock.patch.object(scan, "gh", return_value=dict(issue, **changes)):
                with self.assertRaises(scan.ScanError):
                    scan.previous_state("read")

    def test_handover_replaces_instead_of_appending_then_notifies_before_baseline(self):
        calls = []
        def write(path, method, data, token):
            calls.append((path, method, data, token))
            return {"assignees": [{"login": scan.DUTY_HOLDER}]} if "assignees" in data else data
        with mock.patch.object(scan, "write_issue", write):
            scan.publish(["previous", scan.DUTY_HOLDER], "new baseline", "monthly", "writer")
        self.assertEqual(calls, [(scan.REPORT_PATH, "PATCH", {"assignees": [scan.DUTY_HOLDER]}, "writer"),
                                 (scan.REPORT_PATH + "/comments", "POST", {"body": "monthly"}, "writer"),
                                 (scan.REPORT_PATH, "PATCH", {"body": "new baseline"}, "writer")])

    def test_dropped_assignment_and_failed_notification_leave_baseline(self):
        for fail, expected in (("assignment", 1), ("notification", 2)):
            def write(path, method, data, token):
                if "assignees" in data:
                    return {"assignees": [] if fail == "assignment" else [{"login": scan.DUTY_HOLDER}]}
                raise scan.ScanError("publication failed")
            with mock.patch.object(scan, "write_issue", side_effect=write) as api, self.assertRaises(scan.ScanError):
                scan.publish(["previous"], "baseline", "monthly", "writer")
            self.assertEqual(api.call_count, expected)
            self.assertNotIn({"body": "baseline"}, [c.args[2] for c in api.call_args_list])

    def test_body_error_surfaces_after_one_mention_without_retrying(self):
        with mock.patch.object(scan, "write_issue", side_effect=[{"body": "monthly"}, scan.ScanError("write failed")]) as api:
            with self.assertRaises(scan.ScanError):
                scan.publish([scan.DUTY_HOLDER], "baseline", "monthly", "writer")
        self.assertEqual(api.call_count, 2)

    def test_write_mode_cannot_use_ambient_credentials(self):
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(scan, "inventory") as api:
            with self.assertRaises(scan.ScanError):
                scan.scan(types.SimpleNamespace(dry_run=False, summary_file=None))
            api.assert_not_called()

    def dry(self, before, current, repos=None, exceptions=None):
        repos = repos or [public("a"), public("b")]
        out = io.StringIO()
        with tempfile.NamedTemporaryFile("r") as summary, \
             mock.patch.object(scan, "inventory", return_value=repos), \
             mock.patch.object(scan, "scan_repo", side_effect=current), \
             mock.patch.object(scan, "load_exceptions", return_value=exceptions or ({}, [])), \
             mock.patch.object(scan, "previous_state", return_value=([], before)), \
             mock.patch.object(scan, "write_issue") as write, contextlib.redirect_stdout(out):
            scan.scan(types.SimpleNamespace(dry_run=True, summary_file=summary.name))
            write.assert_not_called()
            return out.getvalue(), summary.read()

    def test_repeat_scan_deltas_and_old_coverage(self):
        def findings(repo, token):
            return {"ci": "1 workflow(s)", "licence": ""} if repo["name"] == "a" else {}
        old = self.state()
        del old["ci"], old["stale-branches"]
        old["licence"]["b"] = ""
        text, _ = self.dry(old, findings)
        body, comment = text.split("--- the monthly comment ---")
        self.assertIn("first measurement", body)
        self.assertIn("First measurement", comment)
        self.assertIn("No licence: `a`", comment)
        self.assertIn("Fixed since the last scan: 1", comment)
        self.assertNotIn("default branch: `a`", comment)
        after = json.loads(body.split(scan.MARKER)[1].split("-->")[0])
        again, _ = self.dry(after, findings)
        self.assertIn("Nothing changed since the last scan", again)
        self.assertIn("@" + scan.DUTY_HOLDER, again)

    def test_first_run_mentions_duty_holder_without_false_delta(self):
        text, _ = self.dry({}, lambda r, t: {})
        self.assertIn("first scan", text)
        self.assertIn("@" + scan.DUTY_HOLDER, text)
        self.assertNotIn("Nothing changed", text)

    def test_report_summary_and_marker_exclude_out_of_scope_history_and_exceptions(self):
        def findings(repo, token):
            if repo["name"] == "a":
                scan.NOT_CHECKED["cache", "a"] = "not accessible"
            return {"licence": ""}
        old = self.state()
        old["cache"] = {n: "9.9 of 10 GB" for n in ("a", "b", "formerly-public")}
        exceptions = ({("a", "licence"): "formerly-public is our private reference"}, [
            {"repo": n, "check": "licence", "expires": "2020-01-01"} for n in ("b", "formerly-public")])
        for text in self.dry(old, findings, exceptions=exceptions):
            self.assertNotIn("formerly-public", text)
            self.assertIn('"cache":{"a":"9.9 of 10 GB"}', text)
            self.assertIn("Fixed since the last scan: 1", text)
            self.assertIn("`b` / licence (expired", text)
            self.assertIn("Exceptions in force", text)

    def test_report_distinguishes_changed_fixed_and_exempted_findings(self):
        old = self.state()
        old["alerts"] = {"a": "1", "b": "3"}
        old["licence"] = {"a": ""}
        text, _ = self.dry(old, lambda r, t: {"alerts": "4", "licence": ""} if r["name"] == "a" else {},
                           exceptions=({("a", "licence"): "documented"}, []))
        self.assertIn("alerts (changed): `a`", text)
        self.assertIn("alerts (fixed): `b`", text)
        self.assertIn("No licence (exempted): `a`", text)
        self.assertIn("Findings with changed details: 1.", text)
        self.assertIn("Newly exempted findings: 1.", text)
        self.assertIn("Fixed since the last scan: 1.", text)
        self.assertNotIn("Nothing changed", text)

    def test_missing_default_branch_does_not_fix_previous_ci_or_protection(self):
        before = self.state()
        before["ci"]["a"] = "1 workflow(s)"
        before["protection"]["a"] = ""
        text, _ = self.dry(before, lambda r, t: {"empty": ""} if r["name"] == "a" else {})
        self.assertIn("Findings no longer applicable to empty repositories: 2.", text)
        self.assertNotIn("Fixed since the last scan", text)

    def test_inventory_rejects_duplicate_ids_and_case_variants(self):
        for listing in ([public("a"), dict(public("b"), id=public("a")["id"])], [public("a"), public("A")]):
            with self.assertRaises(scan.ScanError):
                scan.select_repos(listing)

    def test_inventory_request_includes_forks_and_fails_closed_on_missing_visibility(self):
        with mock.patch.object(scan, "gh", return_value=[dict(public(), fork=True)]) as api:
            self.assertEqual(scan.inventory(None)[0]["name"], "r")
            self.assertIn("type=public", api.call_args.args[0])
        for fields in ({}, {"private": False}, {"visibility": None}, {"visibility": "public", "private": "false"}):
            with self.subTest(fields=fields), self.assertRaises(scan.ScanError):
                scan.select_repos([{"name": "unknown", "archived": False, **fields}])
        self.assertEqual(scan.select_repos([dict(public(), private=True)]), [])

    def test_unavailable_reads_or_scope_change_never_publish_or_write_summary(self):
        for inventories, failure in (([[public("a")], []], None), ([[public("a")]], scan.ScanError("read failed"))):
            with tempfile.NamedTemporaryFile("r") as summary, \
                 mock.patch.dict(os.environ, READ_TOKEN="reader", WRITE_TOKEN="writer"), \
                 mock.patch.object(scan, "inventory", side_effect=inventories), \
                 mock.patch.object(scan, "scan_repo", side_effect=failure, return_value={}), \
                 mock.patch.object(scan, "previous_state", return_value=([], self.state())), \
                 mock.patch.object(scan, "publish") as write, self.assertRaises(scan.ScanError):
                scan.scan(types.SimpleNamespace(dry_run=False, summary_file=summary.name))
            write.assert_not_called()


class FindingInputs(unittest.TestCase):
    def findings(self, overrides):
        def gh(path, token, **kwargs):
            for key, value in overrides.items():
                if key in path:
                    return value
            return normal_reply(path)
        with mock.patch.object(scan, "gh", gh), \
             mock.patch.object(scan, "branch_tips", return_value={"main": scan.TODAY.isoformat()}), \
             mock.patch.object(scan, "default_branch_ci", return_value=None):
            return scan.scan_repo(public(), None)

    def test_branch_protection_or_effective_rules(self):
        self.assertNotIn("protection", self.findings({}))
        self.assertIn("protection", self.findings({"/rules/": [], "/branches/main": {"protected": False}}))
        self.assertNotIn("protection", self.findings({"/rules/": [{"type": "pull_request"}],
                                                     "/branches/main": {"protected": False}}))

    def test_disabled_features_are_findings_and_advanced_scanning_is_recognised(self):
        findings = self.findings({"/dependabot/alerts": None, "/code-scanning/default-setup": None,
                                  "/code-scanning/analyses": []})
        self.assertEqual(findings["alerts"], "alerts are off")
        self.assertIn("scanning", findings)
        self.assertNotIn("scanning", self.findings({"/code-scanning/analyses": [{"id": 1}]}))
        self.assertNotIn("scanning", self.findings({"/code-scanning/default-setup": {"state": "configured"}}))

    def test_malformed_responses_do_not_count_as_healthy(self):
        for invalid in ({"/branches/main": {"protected": 1}}, {"/rules/": [{}]}, {"/readme": {"encoding": "raw"}},
                        {"/readme": {"encoding": "base64", "content": "!"}}, {"/actions/cache/usage": {}},
                        {"/code-scanning/analyses": [None]}, {"/code-scanning/default-setup": {"state": "typo"}}):
            with self.subTest(invalid=invalid), self.assertRaises(scan.ScanError):
                self.findings(invalid)

    def test_partial_or_duplicate_alerts_and_pull_requests_stop_the_scan(self):
        valid = {"number": 1, "state": "open", "created_at": scan.TODAY.isoformat()}
        for endpoint in ("/dependabot/alerts", "/pulls?"):
            for rows in ([None], [{}], [dict(valid, state="closed")], [valid, valid]):
                with self.subTest(endpoint=endpoint, rows=rows), self.assertRaises(scan.ScanError):
                    self.findings({endpoint: rows})

    def test_public_report_uses_readme_locations_not_raw_destinations(self):
        raw = "https://github.com/source-academy/private-destination"
        readme = {"encoding": "base64", "content": scan.base64.b64encode(raw.encode()).decode()}
        with mock.patch.object(scan, "dead_links", return_value=[raw]):
            self.assertEqual(self.findings({"/readme": readme})["links"], "1")
        body = scan.render({"links": {"r": "1"}}, {}, [], {}, 1)
        self.assertIn("/r#readme), source lines: 1", body)
        self.assertNotIn("private-destination", body)


if __name__ == "__main__":
    unittest.main()
