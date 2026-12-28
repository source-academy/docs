#!/usr/bin/env python3
"""Monthly health scan of the source-academy organisation (documentation#66).

Read-only: it reads repositories with READ_TOKEN (the token of the source-academy-health GitHub App;
without it, the ambient `gh` login) and writes only one issue, "Organisation health", in this
repository with WRITE_TOKEN (the workflow's GITHUB_TOKEN). The issue is edited in place; a comment is
added every month to mention the duty holder.

    python3 tools/org-health/scan.py --dry-run     # print the report, write nothing
"""

import argparse
import base64
import concurrent.futures
import datetime as dt
import html
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import time
import tomllib
import urllib.parse

ORG = "source-academy"
DUTY_HOLDER = "martin-henz"  # assigned and mentioned every month; change on handover (see README)
REPORT_REPO = f"{ORG}/docs"
REPORT_NUMBER = 75
REPORT_PATH = f"repos/{REPORT_REPO}/issues/{REPORT_NUMBER}"
TITLE = "Organisation health"
MARKER = "<!-- org-health-state:"
HERE = os.path.dirname(os.path.abspath(__file__))
TODAY = dt.datetime.now(dt.timezone.utc)

# check id: what a failing repository looks like. Keep this list short: a report that is read has few
# checks, each with a threshold.
CHECKS = {
    "licence": "No licence",
    "readme": "No README",
    "protection": "Default branch not protected (no branch protection and no ruleset)",
    "alerts": "Open high or critical Dependabot alerts",
    "scanning": "Code scanning not set up",
    "stale-prs": "Open pull requests older than six months",
    "stale-branches": "Non-default branches with no commit for over six months",
    "ci": "Failing Actions workflows on the default branch",
    "branches": "More than 30 branches",
    "inactive": "No commit on the default branch for over a year",
    "empty": "Empty repository, no commits (delete it, or push something)",
    "cache": "Actions cache above 80% of its limit (builds slow down when it is evicted; see the cleanup workflow)",
    "links": "README with dead links (a link that answers 404 or 410, or whose host does not exist)",
}
MAX_BRANCHES = 30
DEFAULT_CACHE_LIMIT_BYTES = 10 * 2**30  # the default size of a repository's Actions cache
CACHE_WARN = 0.8
# Reasons keyed by (check, repository).
NOT_CHECKED = {}
STALE_DAYS = 180
INACTIVE_DAYS = 365


class ScanError(Exception):
    """The scan cannot safely continue."""


# A 403 means three different things: a feature that is switched off for the repository (an expected absence),
# a rate limit (wait and ask again), or an App that lacks a permission (a failure of the scan). Only the first is
# an absence; telling them apart is by the message.
RATE_LIMITED = re.compile(r"rate limit|abuse detection|too many requests", re.I)
FEATURE_OFF = re.compile(r"disabled|not enabled|must be enabled|no analysis found|not found", re.I)


def run_gh(cmd, token, absent=()):
    """Runs `gh`, retrying transient failures (server errors, rate limits). Returns stdout, or None if the call
    failed with a status in `absent` and, for a 403, with a message that says the feature is off. Any other
    failure raises ScanError."""
    env = {**os.environ, **({"GH_TOKEN": token} if token else {})}
    for attempt in range(3):
        r = subprocess.run(cmd, capture_output=True, text=True, env=env)
        if r.returncode == 0:
            return r.stdout
        m = re.search(r"HTTP (\d{3})", r.stderr)
        status = int(m.group(1)) if m else None
        rate_limited = status in (403, 429) and bool(RATE_LIMITED.search(r.stderr))
        partial = False
        if "--paginate" in cmd and r.stdout.strip():
            try:
                emitted = json.loads(r.stdout)
                partial = not (emitted == [] or (isinstance(emitted, list) and len(emitted) == 1 and
                               isinstance(emitted[0], dict) and str(emitted[0].get("status")) == str(status)))
            except ValueError:
                partial = True
        if status in absent and not partial and not rate_limited and (status != 403 or FEATURE_OFF.search(r.stderr)):
            return None
        if rate_limited:
            if attempt < 2:
                time.sleep(30 * (attempt + 1))  # a limit is lifted by waiting
            continue
        if status is not None and status < 500 and status != 429:
            break  # a refusal will not change by asking again
        if attempt < 2:
            time.sleep(2 + 3 * attempt)
    # Keep private API details out of public logs.
    if status == 403 and "Resource not accessible by integration" in r.stderr:
        raise ScanError("Resource not accessible by integration (HTTP 403)")
    raise ScanError(f"GitHub read failed (HTTP {status or 'unknown'}); check access and rate limits")


def require(condition, message):
    if not condition:
        raise ScanError(message)


def decoded(text):
    try:
        value = json.loads(text)
    except (ValueError, TypeError):
        raise ScanError("GitHub returned empty or invalid JSON") from None
    require(value is not None, "GitHub returned null")
    return value


def pages(cmd, token, absent=()):
    raw = run_gh(cmd + ["--paginate", "--slurp"], token, absent)
    if raw is None:
        return None
    data = decoded(raw)
    require(isinstance(data, list) and data, "missing GitHub result page")
    return data


def gh(path, token, paginate=False, absent=()):
    """The JSON of a GitHub API call; None only if it failed with a status in `absent`."""
    cmd = ["gh", "api", path]
    if paginate:
        data = pages(cmd, token, absent)
        if data is None:
            return None
        require(all(isinstance(p, list) for p in data), "invalid GitHub list page")
        return [item for page in data for item in page]
    raw = run_gh(cmd, token, absent)
    return None if raw is None else decoded(raw)


def timestamp(value):
    try:
        result = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        require(result.tzinfo is not None, "GitHub timestamp has no timezone")
        return result
    except (AttributeError, ValueError):
        raise ScanError("invalid GitHub timestamp") from None


def older_than(value, days):
    return timestamp(value) < TODAY - dt.timedelta(days=days)


def cache_limit_bytes(r, token):
    """The size limit of a repository's Actions cache: the configured one where GitHub reports it (a paid plan can
    raise it), else the default of 10 GB. Only the expected answers mean "no configured limit": 402 (the endpoint
    is a paid feature) and 404. Any other failure stops the scan, as everywhere: a limit that could not be read
    must not turn into a guess that makes a healthy repository look full."""
    data = gh(f"{r}/actions/cache/storage-limit", token, absent=(402, 404))
    if data is None:
        return DEFAULT_CACHE_LIMIT_BYTES
    gb = data.get("max_cache_size_gb") if isinstance(data, dict) else None
    require(type(gb) is int and gb > 0, "invalid Actions cache limit")
    return gb * 2**30


def cache_usage(r, token):
    """(bytes used, limit in bytes) of a repository's Actions cache, or None if the App may not read it (it needs
    Actions: read): then the check is recorded as not made, and the scan carries on."""
    try:
        usage = gh(f"{r}/actions/cache/usage", token)
    except ScanError as e:
        if "Resource not accessible by integration" not in str(e):
            raise
        NOT_CHECKED["cache", r.rsplit("/", 1)[1]] = "cache usage permission unavailable"
        return None
    size = usage.get("active_caches_size_in_bytes") if isinstance(usage, dict) else None
    require(type(size) is int and size >= 0, "invalid Actions cache usage")
    return size, cache_limit_bytes(r, token)


# Links in READMEs. The network is noisy, so only a definite sign counts as dead: the answer 404 or 410, or a host
# that does not exist, twice in a row. A site that refuses automated clients (403, 429), a timeout, a TLS error or a
# server error is not reported: if the page is really gone, a later scan finds it. (This differs on purpose from the
# calls to GitHub above, whose failure stops the scan: there a failure says nothing about the repository, here an
# unreachable site says nothing about a link.)
LINK = re.compile(r"""https?://[^\s<>"'`\[\]]+""", re.I)
# a code span: a run of backticks up to the next run of the same length (not across a blank line)
SPAN = re.compile(r"(?<!`)(?P<c>`+)(?!`)(?:(?!\n[ \t]*\n).)+?(?<!`)(?P=c)(?!`)", re.S)
COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.S)  # not rendered, so not a link that a reader follows
FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})(.*)$")
LIST_ITEM = re.compile(r"\s*(?:[-*+]|\d+[.)])\s")
LINK_SKIP = re.compile(
    r"^https?://(?:localhost|127(?:\.\d{1,3}){3}|0\.0\.0\.0|example\.(?:com|org)|your-[^/:?#]*)(?=[:/?#]|$)"
    r"|\{[^}]*\}|\$\{",  # {id} and ${VAR}: a template, not an address
    re.I)
ANGLE = re.compile(r"<(https?://[^\s<>]+)>", re.I)  # an autolink
ATTR = re.compile(r"""(?:href|src)\s*=\s*(?:"(https?://[^"\s]+)"|'(https?://[^'\s]+)'|(https?://[^\s"'<>`]+))""", re.I)  # an HTML attribute
NO_SUCH_HOST = {c for c in (getattr(socket, "EAI_NONAME", None), getattr(socket, "EAI_NODATA", None)) if c is not None}
LINK_CACHE = {}  # url -> dead?, so that a link used in many READMEs is asked once
DEAD_LINKS = {}  # README line numbers only; never publish destination URLs.


def strip_code_blocks(text):
    """Blanks the code blocks: fenced ones (the opening and the closing marker each on a line of their own, an unclosed
    one to the end of the text) and indented ones (four spaces or a tab after a blank line, and the indented lines that
    follow). A fence may be indented by up to three spaces, or more inside a list item; four spaces outside a list
    start an indented block, whose content may begin with a marker. Inside a list, indented lines continue an item
    (a full Markdown parser would tell exactly; this errs towards keeping links)."""
    out, prev_blank, in_list, in_code, fence = [], True, False, False, None
    for line in text.split("\n"):
        if fence:  # inside a fenced block: everything is code until its closing marker
            marker = line.strip()
            if marker and set(marker) == {fence[0]} and len(marker) >= fence[1]:
                fence = None
            out.append("")
            prev_blank = not line.strip()
            continue
        if not line.strip():
            out.append(line)
            prev_blank = True
            continue
        expanded = line.expandtabs(4)
        indent = len(expanded) - len(expanded.lstrip(" "))
        if indent < 4:
            in_list, in_code = bool(LIST_ITEM.match(line)), False
        elif prev_blank and not in_list:
            in_code = True
        opener = FENCE.match(line)
        if opener and not (indent >= 4 and in_code) and (indent < 4 or in_list):
            marker, info = opener.groups()
            if marker[0] != "`" or "`" not in info:  # a backtick fence has no backtick in its info line
                fence = (marker[0], len(marker))
                out.append("")
                prev_blank = False
                continue
        out.append("" if indent >= 4 and in_code else line)
        prev_blank = False
    return "\n".join(out)


def delimited_links(text):
    """(the links that sit between delimiters, the text without them). Between `<` and `>`, between quotes, or as the
    destination of a Markdown link (up to the `)` that closes it, with balanced pairs inside), a link is exactly what is
    written: nothing is trimmed from it."""
    found = []

    def take(m):
        found.append(next(g for g in m.groups() if g))
        return " "

    def take_attr(m):
        found.append(html.unescape(next(g for g in m.groups() if g)))  # href="…a&amp;b" is …a&b
        return " "
    text = ATTR.sub(take_attr, ANGLE.sub(take, text))
    out, i = [], 0
    start = re.compile(r"\]\((?=https?://)", re.I)
    while True:
        match = start.search(text, i)
        if not match:
            out.append(text[i:])
            break
        j = match.start()
        out.append(text[i:j + 1])
        k, depth = j + 2, 0
        while k < len(text) and not text[k].isspace():
            if text[k] == "(":
                depth += 1
            elif text[k] == ")":
                if depth == 0:
                    break
                depth -= 1
            k += 1
        found.append(html.unescape(text[j + 2:k]))
        out.append(" ")
        i = k + 1
    return found, "".join(out)


def trim_url(url):
    """A link written in running text, as the reader follows it: without the punctuation of the sentence around it, and
    without a closing parenthesis that has no opening one (a balanced pair is part of the URL)."""
    while url:
        if url.endswith(")") and url.count("(") < url.count(")"):
            url = url[:-1]
        elif url[-1] in ".,;:!?*_":
            url = url[:-1]
        else:
            break
    return url


def readme_link_locations(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")  # a README with Windows line endings
    def blank(match):
        return " " + "\n" * match.group().count("\n")
    text = SPAN.sub(blank, COMMENT.sub(blank, strip_code_blocks(text)))
    found = {}
    for number, line in enumerate(text.split("\n"), 1):
        delimited, rest = delimited_links(line)
        for url in delimited + [trim_url(m) for m in LINK.findall(rest)]:
            url = url.split("#", 1)[0]
            if url.lower().startswith(("http://", "https://")) and not LINK_SKIP.search(url):
                found.setdefault(url, set()).add(number)
    return found


def readme_links(text):
    """The absolute links of a README, without the placeholders of examples and without what is in code."""
    return sorted(readme_link_locations(text))


def public_addresses(host, port):
    try:
        ipaddress.ip_address(host)
        name = host
    except ValueError:
        name = host.rstrip(".")
        if "." not in name or name.endswith((".localhost", ".local", ".internal", ".home.arpa")):
            return []
        name += "."  # no resolver search suffix
    answers = socket.getaddrinfo(name, port, type=socket.SOCK_STREAM)
    for _, _, _, _, address in answers:
        ip = ipaddress.ip_address(address[0])
        if (not ip.is_global or ip.is_multicast or ip.is_reserved
                or (ip.version == 6 and (ip.sixtofour is not None or ip.teredo is not None
                                        or ip.ipv4_mapped is not None or ip.scope_id is not None))):
            return []
    return answers


def link_response(url, method, timeout):
    parts = urllib.parse.urlsplit(url)
    port = {"http": 80, "https": 443}.get(parts.scheme)
    if (port is None or not parts.hostname or parts.username is not None or "%" in parts.hostname
            or parts.port not in (None, port)):
        return None, None
    host = parts.hostname.encode("idna").decode("ascii")
    path = urllib.parse.urlunsplit(("", "", parts.path or "/", parts.query, ""))
    for family, kind, proto, _, address in public_addresses(host, port):
        context = None
        if parts.scheme == "https":
            context = ssl.create_default_context()
            context.minimum_version = ssl.TLSVersion.TLSv1_2
        conn = (http.client.HTTPSConnection(host, port, context=context) if context
                else http.client.HTTPConnection(host, port))
        try:
            with socket.socket(family, kind, proto) as sock:
                sock.settimeout(timeout)
                sock.connect(address)
                conn.sock = context.wrap_socket(sock, server_hostname=host) if context else sock
                conn.request(method, path, headers={"User-Agent": "source-academy-health-scan"})
                with conn.getresponse() as response:
                    return response.status, response.getheader("Location")
        except OSError:
            continue
        finally:
            conn.close()
    return None, None


def http_status(url, timeout=15):
    """Return the status, "dns" for a missing host, or None if inconclusive."""
    def ask(method):
        dest = url
        for _ in range(6):  # at most five redirects
            try:
                status, location = link_response(dest, method, timeout)
                if status not in (301, 302, 303, 307, 308) or not location:
                    return status
                dest = urllib.parse.urljoin(dest, location)
            except socket.gaierror as exc:
                # Only "no such host" is a definite sign: a resolver that is unavailable or times out (EAI_AGAIN) is noise.
                return "dns" if exc.errno in NO_SUCH_HOST else None
            except (OSError, ValueError, http.client.HTTPException):
                return None
        return None
    status = ask("HEAD")
    return ask("GET") if isinstance(status, int) and status >= 400 else status


def is_dead(url, fetch=None, sleep=time.sleep):
    """True only if the link answers 404 or 410, or its host does not exist, on two tries."""
    fetch = fetch or http_status
    for attempt in range(2):
        if fetch(url) not in (404, 410, "dns"):
            return False
        if attempt == 0:
            sleep(2)
    return True


def dead_links(text):
    """The dead links of a README text."""
    urls = readme_links(text)
    todo = [u for u in urls if u not in LINK_CACHE]
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        for u, dead in zip(todo, pool.map(is_dead, todo)):
            LINK_CACHE[u] = dead
    return [u for u in urls if LINK_CACHE[u]]


def readme_text(r, token):
    """The README of a repository, or None if it has none."""
    data = gh(f"{r}/readme", token, absent=(404,))
    if data is None:
        return None
    require(isinstance(data, dict) and data.get("encoding") == "base64"
            and isinstance(data.get("content"), str), "invalid README response")
    try:
        return base64.b64decode("".join(data["content"].split()), validate=True).decode("utf-8", "replace")
    except ValueError:
        raise ScanError("invalid README encoding") from None


# REST branch listings omit commit dates.
REFS = """
query($owner: String!, $name: String!, $endCursor: String) {
  repository(owner: $owner, name: $name) {
    visibility isArchived
    refs(refPrefix: "refs/heads/", first: 100, after: $endCursor) {
      totalCount nodes { name target { ... on Commit { committedDate } } }
      pageInfo { hasNextPage endCursor }
    }
  }
}
"""


def branch_tips(name, token):
    result = pages(["gh", "api", "graphql", "-f", f"query={REFS}", "-f", f"owner={ORG}",
                    "-f", f"name={name}"], token)
    tips = {}
    counts = set()
    for i, page in enumerate(result):
        require(isinstance(page, dict) and not page.get("errors"), "branch query failed")
        repo = page.get("data", {}).get("repository")
        require(isinstance(repo, dict) and repo.get("visibility") == "PUBLIC" and repo.get("isArchived") is False,
                "repository scope changed during scan")
        refs = repo["refs"]
        require(type(refs["totalCount"]) is int, "invalid branch count")
        counts.add(refs["totalCount"])
        require(isinstance(refs["nodes"], list) and refs["pageInfo"]["hasNextPage"] is (i < len(result) - 1),
                "incomplete branch page")
        for node in refs["nodes"]:
            name, date = node["name"], node["target"]["committedDate"]
            require(isinstance(name, str) and name and name not in tips, "inconsistent branch listing")
            timestamp(date)
            tips[name] = date
    require(counts == {len(tips)}, "incomplete branch listing")
    return tips


CI_EVENTS = ("push", "schedule", "workflow_dispatch")
CI_FAILURE = {"failure", "timed_out", "action_required", "startup_failure", "stale"}
CI_OTHER = {"cancelled", "skipped", "neutral"}


def workflow_files(r, default, token):
    query = urllib.parse.urlencode({"ref": default})
    listing = gh(f"{r}/contents/.github/workflows?{query}", token, absent=(404,))
    if listing is None:
        return set()
    # The Contents API caps directory listings at 1,000 entries.
    require(isinstance(listing, list) and len(listing) < 1000, "incomplete workflow directory listing")
    files = set()
    for entry in listing:
        require(isinstance(entry, dict) and isinstance(entry.get("name"), str)
                and entry.get("path") == ".github/workflows/" + entry["name"]
                and entry.get("type") in {"file", "dir", "symlink", "submodule"}, "invalid workflow directory entry")
        if entry["type"] == "file":
            files.add(entry["path"])
    return files


def default_branch_ci(r, default, token):
    result = pages(["gh", "api", f"{r}/actions/workflows?per_page=100"], token)
    workflows = {}
    for page in result:
        require(isinstance(page.get("workflows"), list), "invalid workflow listing")
        for w in page["workflows"]:
            wid = w["id"]
            require(type(wid) is int and wid > 0 and wid not in workflows, "inconsistent workflow listing")
            workflows[wid] = w
    require(all(type(p["total_count"]) is int and p["total_count"] == len(workflows) for p in result), "incomplete workflow listing")
    active = failed = inconclusive = missing = 0
    files = None
    own_run = os.environ.get("GITHUB_RUN_ID") if r == "repos/" + os.environ.get("GITHUB_REPOSITORY", "") else None
    for wid, w in workflows.items():
        require(isinstance(w["path"], str) and w["path"] and w["state"] in
                {"active", "deleted", "disabled_fork", "disabled_inactivity", "disabled_manually"},
                "invalid workflow metadata")
        if w["state"] != "active" or w["path"] == "dynamic/dependabot/dependabot-updates":
            continue
        if w["path"].startswith(".github/workflows/"):
            if files is None:
                files = workflow_files(r, default, token)
            if w["path"] not in files:
                continue  # Actions can list deleted files as active.
        active += 1
        latest = None
        # A preview can hide a failed publication.
        events = ("schedule",) if r == f"repos/{REPORT_REPO}" and w["path"] == ".github/workflows/org-health.yml" else CI_EVENTS
        for event in events:
            # Fetch the previous run if the newest is this scan.
            limit = 2 if own_run and event == os.environ.get("GITHUB_EVENT_NAME") else 1
            query = urllib.parse.urlencode({"branch": default, "event": event, "per_page": limit})
            data = gh(f"{r}/actions/workflows/{wid}/runs?{query}", token)
            total, runs = data["total_count"], data["workflow_runs"]
            require(type(total) is int and total >= 0 and isinstance(runs, list) and
                    len(runs) == min(total, limit), "incomplete Actions run listing")
            for run in runs:
                require(run["head_branch"] == default and run["event"] == event and run["workflow_id"] == wid
                        and type(run["id"]) is int and run["id"] > 0, "unexpected Actions run")
                if str(run["id"]) == own_run:
                    continue
                created = timestamp(run["created_at"])
                if latest is None or (created, run["id"]) > (timestamp(latest["created_at"]), latest["id"]):
                    latest = run
        if latest is None:
            missing += 1
        elif latest["status"] == "completed":
            conclusion = latest["conclusion"]
            require(conclusion in CI_FAILURE | CI_OTHER | {"success"}, "unknown Actions conclusion")
            failed += conclusion in CI_FAILURE
            inconclusive += conclusion in CI_OTHER
        else:
            require(latest["status"] in {"queued", "requested", "pending", "in_progress", "waiting"} and latest["conclusion"] is None,
                    "unknown Actions status")
            inconclusive += 1
    name = r.rsplit("/", 1)[1]
    if not active:
        NOT_CHECKED["ci", name] = "no active workflows"
    elif missing or inconclusive:
        parts = []
        if missing:
            parts.append(f"{missing} workflow(s) without an eligible default-branch run")
        if inconclusive:
            parts.append(f"{inconclusive} workflow(s) without a pass/fail result")
        NOT_CHECKED["ci", name] = "; ".join(parts)
    return f"{failed} workflow(s)" if failed else None


def validate_open_items(rows, kind):
    require(isinstance(rows, list) and all(isinstance(row, dict) and type(row.get("number")) is int
            and row["number"] > 0 and row.get("state") == "open" for row in rows),
            f"invalid open {kind} listing")
    require(len({row["number"] for row in rows}) == len(rows), f"duplicate {kind} across pages")


def scan_repo(repo, token):
    """The failing checks of one repository, each with a short detail."""
    name, default = repo["name"], repo["default_branch"]
    ref = urllib.parse.quote(default or "", safe="")  # a branch name goes into a URL: # and % need encoding
    r = f"repos/{ORG}/{name}"
    failed = {}
    require(repo["license"] is None or (isinstance(repo["license"], dict) and repo["license"].get("spdx_id")),
            "invalid repository licence")
    if repo["license"] is None:
        failed["licence"] = ""
    text = readme_text(r, token)
    if text is None:
        failed["readme"] = ""
    branches = branch_tips(name, token)
    # An empty repository has no branches and no default branch to look at: it is a finding of its own,
    # and the checks that need a branch are skipped for it.
    if not branches:
        failed["empty"] = ""
    else:
        require(default in branches, "default branch missing from branch listing")
        branch = gh(f"{r}/branches/{ref}", token)
        require(type(branch["protected"]) is bool, "invalid branch protection response")
        rules = gh(f"{r}/rules/branches/{ref}", token, absent=(404,))
        require(rules is None or (isinstance(rules, list) and all(isinstance(rule, dict) and rule.get("type") for rule in rules)),
                "invalid branch rules")
        if not (branch["protected"] or rules):
            failed["protection"] = ""
        stale = sum(older_than(date, STALE_DAYS) for b, date in branches.items() if b != default)
        if stale:
            failed["stale-branches"] = str(stale)
        # The last commit on the default branch, not `pushed_at`: that moves when anyone pushes a branch.
        if older_than(branches[default], INACTIVE_DAYS):
            failed["inactive"] = f"{(TODAY - timestamp(branches[default])).days // 30} months"
        ci = default_branch_ci(r, default, token)
        if ci:
            failed["ci"] = ci
    alerts = gh(f"{r}/dependabot/alerts?state=open&severity=critical,high&per_page=100", token, paginate=True, absent=(403, 404))
    if alerts is None:  # Dependabot alerts are switched off for this repository
        failed["alerts"] = "alerts are off"
    else:
        validate_open_items(alerts, "Dependabot alerts")
        if alerts:
            failed["alerts"] = str(len(alerts))
    setup = gh(f"{r}/code-scanning/default-setup", token, absent=(403, 404))
    analyses = gh(f"{r}/code-scanning/analyses?per_page=1", token, absent=(403, 404))
    require(setup is None or setup["state"] in {"configured", "not-configured"}, "invalid code scanning setup")
    require(analyses is None or (isinstance(analyses, list) and all(isinstance(a, dict) and type(a.get("id")) is int for a in analyses)),
            "invalid code scanning analyses")
    if not ((setup and setup["state"] == "configured") or analyses):
        failed["scanning"] = ""
    prs = gh(f"{r}/pulls?state=open&per_page=100", token, paginate=True)
    validate_open_items(prs, "pull requests")
    stale = [p for p in prs if older_than(p["created_at"], STALE_DAYS)]
    if stale:
        failed["stale-prs"] = f"{len(stale)} of {len(prs)}"
    if len(branches) > MAX_BRANCHES:
        failed["branches"] = str(len(branches))
    dead = dead_links(text) if text else []
    if dead:
        failed["links"] = str(len(dead))
        locations = readme_link_locations(text)
        DEAD_LINKS[name] = sorted({line for url in dead for line in locations[url]})
    cache = cache_usage(r, token)
    if cache is not None and cache[0] > CACHE_WARN * cache[1]:
        failed["cache"] = f"{cache[0] / 2**30:.1f} of {cache[1] // 2**30} GB"
    return failed


REPO_NAME = re.compile(r"[a-zA-Z0-9._-]+")


def load_exceptions(path=os.path.join(HERE, "health-exceptions.toml")):
    with open(path, "rb") as f:
        config = tomllib.load(f)
    require(not (config.keys() - {"exception"}), "unknown exception configuration key")
    items = config.get("exception", [])
    require(isinstance(items, list), "exceptions must be an array")
    active, expired, seen = {}, [], set()
    for e in items:
        require(isinstance(e, dict) and e.keys() == {"repo", "check", "reason", "expires"}
                and isinstance(e["repo"], str) and REPO_NAME.fullmatch(e["repo"])
                and e["check"] in CHECKS and isinstance(e["reason"], str) and e["reason"].strip(),
                "invalid exception entry")
        key = (e["repo"], e["check"])
        require(key not in seen and type(e["expires"]) is dt.date, "duplicate exception or invalid expiry date")
        seen.add(key)
        if e["expires"] >= TODAY.date():
            active[key] = e["reason"]
        else:
            expired.append(e)
    return active, expired


def render(state, exceptions_used, expired, changes, repos_total):
    lines = [f"Scanned **{repos_total}** active repositories on {TODAY:%d %B %Y}. Read-only: "
             "[`tools/org-health`](https://github.com/source-academy/docs/tree/main/tools/org-health).", ""]
    lines += ["| check | failing | change |", "| --- | --- | --- |"]
    for c, title in CHECKS.items():
        n = len(state.get(c, {}))
        ch = changes.get(c, {"new": [], "fixed": []})
        delta = ", ".join(f"{len(ch[key])} {key}" for key in ("new", "fixed", "changed", "exempted", "inapplicable") if ch.get(key)) or "no change"
        if not changes:  # no earlier report to compare with: "no change" would say something that was not checked
            delta = "first scan"
        elif c not in changes:
            delta = "first measurement"
        unavailable = sum(check == c for check, _ in NOT_CHECKED)
        count = f"{n} ({unavailable} without a full verdict)" if unavailable else str(n)
        lines.append(f"| {title} | {count} | {delta} |")
    detail_changes = [(check, key, ch[key]) for check, ch in changes.items()
                      for key in ("new", "fixed", "changed", "exempted", "inapplicable") if ch.get(key)]
    if detail_changes:
        lines += ["", "<details><summary><b>Changes since the previous scan</b></summary>", ""]
        for check, key, names in detail_changes:
            lines.append(f"- {CHECKS[check]} ({key}): " + ", ".join(f"`{n}`" for n in names))
        lines += ["", "</details>"]
    if NOT_CHECKED:
        lines += ["", "**Not checked** (where no new verdict is available, the table keeps the last known result):", ""]
        lines += [f"- `{name}` / {check}: {reason}" for (check, name), reason in sorted(NOT_CHECKED.items())]
    for c, title in CHECKS.items():
        repos = state.get(c, {})
        if not repos:
            continue
        items = []
        for repo, detail in sorted(repos.items()):
            path = {"ci": "actions", "stale-branches": "branches"}.get(c)
            label = f"[`{repo}`](https://github.com/{ORG}/{repo}/{path})" if path else f"`{repo}`"
            items.append(label + (f" ({detail})" if detail else ""))
        lines += ["", f"<details><summary><b>{title}</b>: {len(repos)}</summary>", "", ", ".join(items), "", "</details>"]
    listed = {r: locations for r, locations in sorted(DEAD_LINKS.items()) if r in state.get("links", {})}
    if listed:
        lines += ["", "<details><summary><b>Dead links in READMEs</b></summary>", ""]
        for name, locations in listed.items():
            where = ", ".join(map(str, locations)) or "see README source"
            lines.append(f"- [{name} README](https://github.com/{ORG}/{name}#readme), source lines: {where}")
        lines += ["", "</details>"]
    if exceptions_used:
        lines += ["", "<details><summary><b>Exceptions in force</b></summary>", ""]
        lines += [f"- `{r}` / {c}" for r, c in sorted(exceptions_used)]
        lines += ["", "[Reasons and expiry dates](https://github.com/source-academy/docs/blob/main/tools/org-health/health-exceptions.toml)", "", "</details>"]
    if expired:
        lines += ["", "**Expired exceptions** (the check applies again): " + ", ".join(f"`{e['repo']}` / {e['check']} (expired {e['expires']})" for e in expired)]
    lines += ["", f"{MARKER} {json.dumps(state, sort_keys=True, separators=(',', ':'))} -->"]
    return "\n".join(lines)


def previous_state(token):
    issue = gh(REPORT_PATH, token)
    require(issue["number"] == REPORT_NUMBER and issue["title"] == TITLE and issue["state"] == "open"
            and "pull_request" not in issue and issue["user"]["login"] == "github-actions[bot]",
            "expected the open Organisation health tracking issue")
    body = issue["body"]
    require(isinstance(body, str) and body.count(MARKER) == 1 and body.rstrip().endswith("-->"),
            "missing or ambiguous report baseline")
    before = decoded(body.split(MARKER)[1].rstrip()[:-3])
    require(isinstance(before, dict) and not (before.keys() - CHECKS.keys()) and
            all(isinstance(rows, dict) and all(REPO_NAME.fullmatch(name) and isinstance(detail, str)
                                               for name, detail in rows.items()) for rows in before.values()),
            "invalid report baseline")
    return [a["login"] for a in issue["assignees"]], before


def write_issue(path, method, data, token):
    # A lost response does not mean the write failed.
    result = subprocess.run(["gh", "api", path, "--method", method, "--input", "-"],
                            input=json.dumps(data), capture_output=True, text=True,
                            env=dict(os.environ, GH_TOKEN=token))
    require(result.returncode == 0, f"failed to {method} the tracking issue; check it before retrying")
    return decoded(result.stdout)


def publish(assignees, body, comment, token):
    require(token, "WRITE_TOKEN is required to publish")
    require(len(body) <= 65536 and len(comment) <= 65536, "report exceeds the issue size limit")
    if assignees != [DUTY_HOLDER]:
        updated = write_issue(REPORT_PATH, "PATCH", {"assignees": [DUTY_HOLDER]}, token)
        require([a["login"] for a in updated["assignees"]] == [DUTY_HOLDER], "duty holder assignment not confirmed")
    # Advance the baseline only after the mention succeeds.
    posted = write_issue(REPORT_PATH + "/comments", "POST", {"body": comment}, token)
    require(posted["body"] == comment, "monthly comment not confirmed")
    updated = write_issue(REPORT_PATH, "PATCH", {"body": body}, token)
    require(updated["body"] == body, "report update not confirmed")


def monthly_comment(state, changes, repos_total, had_before):
    failing = sum(len(v) for v in state.values())
    lines = [f"@{DUTY_HOLDER} Monthly scan, {TODAY:%d %B %Y}: {repos_total} repositories, **{failing}** reported findings."]
    if not had_before:
        lines.append("This is the first scan; there is no prior result to compare. See the table for this baseline.")
        if NOT_CHECKED:
            lines.append("Some checks had no current verdict; see Not checked in the report.")
        return "\n".join(lines)
    new = {c: v["new"] for c, v in changes.items() if v["new"]}
    fixed = sum(len(v["fixed"]) for v in changes.values())
    first = [CHECKS[c] for c in CHECKS if c not in changes]
    changed = sum(len(v.get("changed", [])) for v in changes.values())
    exempted = sum(len(v.get("exempted", [])) for v in changes.values())
    inapplicable = sum(len(v.get("inapplicable", [])) for v in changes.values())
    if not (new or fixed or changed or exempted or inapplicable):
        lines.append("Nothing changed in comparable results." if first or NOT_CHECKED else "Nothing changed since the last scan.")
    if first:
        lines.append("First measurement (no prior comparison): " + "; ".join(first) + ".")
    if new:
        lines.append("")
        lines.append("**Newly reported failures:**")
        remaining = 5
        for check, repos in new.items():
            sample = repos[:remaining]
            if sample:
                lines.append(f"- {CHECKS[check]}: " + ", ".join(f"`{name}`" for name in sample))
                remaining -= len(sample)
        extra = sum(map(len, new.values())) - (5 - remaining)
        if extra:
            lines.append(f"{extra} more in the report.")
    if fixed:
        lines.append("")
        lines.append(f"Fixed since the last scan: {fixed}.")
    if changed:
        lines.append(f"Findings with changed details: {changed}.")
    if exempted:
        lines.append(f"Newly exempted findings: {exempted}.")
    if inapplicable:
        lines.append(f"Findings no longer applicable to empty repositories: {inapplicable}.")
    if NOT_CHECKED:
        lines.append("Some checks had no current verdict; see Not checked in the report.")
    return "\n".join(lines)


def select_repos(listing):
    """The repositories that are scanned and named in the report: active (not archived) and **public**. The report
    goes to a public repository (the issue, and the job summary of a public repository's workflow), so a private or
    internal repository must never be scanned: its name and its security alerts would be published."""
    require(isinstance(listing, list), "invalid organisation listing")
    result = []
    for r in listing:
        require(isinstance(r, dict) and type(r.get("archived")) is bool, "invalid repository metadata")
        if r["archived"]:
            continue
        if r.get("visibility") in ("private", "internal") or r.get("private") is True:
            continue
        require(r.get("visibility") == "public" and ("private" not in r or r["private"] is False)
                and isinstance(r.get("name"), str) and REPO_NAME.fullmatch(r["name"]),
                "cannot verify repository visibility")
        require(type(r["id"]) is int and r["id"] > 0 and r["name"] not in (".", ".."), "invalid repository identity")
        result.append(r)
    require(len({r["name"].casefold() for r in result}) == len({r["id"] for r in result}) == len(result),
            "duplicate repository listing")
    return result


def inventory(token):
    return select_repos(gh(f"orgs/{ORG}/repos?type=public&per_page=100", token, paginate=True))


def scan(args):
    read_token, write_token = os.environ.get("READ_TOKEN"), os.environ.get("WRITE_TOKEN")
    require(args.dry_run or (read_token and write_token), "publishing requires READ_TOKEN and WRITE_TOKEN")
    NOT_CHECKED.clear()
    DEAD_LINKS.clear()
    LINK_CACHE.clear()
    repos = inventory(read_token)
    names = {r["name"] for r in repos}
    require(names, "the organisation lists no active public repositories: check the token")
    active, expired = load_exceptions()
    expired = [e for e in expired if e["repo"] in names]
    scanned = {r["name"]: scan_repo(r, read_token) for r in sorted(repos, key=lambda r: r["name"])}
    def identities(repos):
        return {(r["id"], r["name"], r["default_branch"]) for r in repos}
    require(identities(repos) == identities(inventory(read_token)), "repository inventory changed; retry the scan")
    assignees, before = previous_state(read_token)
    had_before = bool(before)
    before = {c: {n: d for n, d in rows.items() if n in names} for c, rows in before.items()}
    state, used = {c: {} for c in CHECKS}, set()
    for check, name in NOT_CHECKED:
        # A check that could not be made keeps its last known result: it must not read as "fixed", and the baseline
        # for the next scan must not lose it.
        if check not in scanned[name] and name in before.get(check, {}):
            detail = before[check][name]
            pattern = r"[0-9]+(?:\.[0-9]+)? of [0-9]+ GB" if check == "cache" else r"[0-9]+ workflow\(s\)"
            require(re.fullmatch(pattern, detail), "invalid last-known result")
            scanned[name][check] = detail
    for name, findings in scanned.items():
        for check, detail in findings.items():
            if (name, check) in active:
                used.add((name, check))
            else:
                state[check][name] = detail
    empty = {name for name, findings in scanned.items() if "empty" in findings}
    changes = {}
    for check, old in before.items():
        now = state[check]
        suppressed = {name for name, c in used if c == check}
        not_applicable = empty if check in {"ci", "protection", "inactive"} else set()
        changes[check] = {
            "new": sorted(now.keys() - old.keys()),
            "fixed": sorted(old.keys() - now.keys() - suppressed - not_applicable),
            "inapplicable": sorted(old.keys() & not_applicable),
            "exempted": sorted(old.keys() & suppressed),
            "changed": sorted(name for name in old.keys() & now.keys() if old[name] != now[name]),
        }
    body = render(state, used, expired, changes, len(repos))
    comment = monthly_comment(state, changes, len(repos), had_before)
    if args.dry_run:
        print(body + "\n\n--- the monthly comment ---\n" + comment)
    else:
        publish(assignees, body, comment, write_token)
        print(f"updated {REPORT_REPO}#{REPORT_NUMBER} and posted the monthly comment")
    if args.summary_file:
        with open(args.summary_file, "a") as f:
            f.write(body + "\n\n---\n\n" + comment + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="print the report; write nothing")
    ap.add_argument("--summary-file", help="also append the report to this file (the job summary)")
    try:
        scan(ap.parse_args())
    except ScanError as e:
        sys.exit(f"scan failed: {e}")
    except (AttributeError, KeyError, TypeError, ValueError):
        sys.exit("scan failed: malformed GitHub response or exception configuration")


if __name__ == "__main__":
    main()
