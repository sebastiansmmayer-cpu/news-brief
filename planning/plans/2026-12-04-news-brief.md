# news-brief Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A `/news-brief <slug>` Claude Code skill that, on a cloud schedule, gathers fresh news for one topic, publishes a 5–10 item HTML briefing with free links to GitHub Pages, and pushes a phone notification via ntfy.

**Architecture:** Claude does only the judgment work: ranking, summarizing and finding free alternatives. A small stdlib-only Python package, `tools/newsbrief`, does everything deterministic: fetching and parsing the feeds, loading topics, the time window, dedup state, paywall checks, HTML rendering and the ntfy push. These parts are unit-tested. The skill calls two CLI commands: `gather` (fetch feeds, filter, then print a compact candidate list) and `publish` (render, record state, notify). Then it commits and pushes. **Token efficiency is a design goal:** raw feeds and pages never enter Claude's context unless needed. See "Token budget" below.

**Tech Stack:** Python 3.12 stdlib (`tomllib`, `html`, `urllib`, `json`, `argparse`), pytest (tests only), git, GitHub Pages (`/docs` on `main`), ntfy.sh, Claude Code cloud scheduled tasks.

**Spec:** `planning/specs/2026-12-04-news-brief-design.md`

## Global Constraints
- No paid services, and no runtime dependencies beyond the Python stdlib. pytest is a dev-only dependency.
- The link shown for an item must never be on the paywall list. If no free link exists, the item is shown as "summary only" with no link.
- 5–10 items per run (`max_items` default 10). Fewer on a quiet day, never padding.
- Output language is always English.
- Every generated HTML page contains `<meta name="robots" content="noindex">`.
- The dedup state keeps 30 days and the time window falls back to 24h.
- Commit message format: `brief: <slug> YYYY-MM-DD`.
- **Deviation from spec (my call):** topic frontmatter is **TOML** between `+++` lines, not YAML, so no PyYAML is needed. The design notes live in `planning/`, not `docs/`, because `docs/` is the public Pages folder.

## Token budget (per run)
The aim is the most information per token. Python does the bulk reading, and Claude reads only what it will summarize.
- **Feeds are read by Python, not Claude.** `gather` fetches the RSS/Atom feeds with `urllib`, then filters (window, seen, exclude, dedup). Claude sees **at most `max_candidates` (default 30)** compact lines in the form `id|source|date|title|snippet≤200 chars|flags`. That's roughly 2–3k tokens, against the 30–80k it would take to WebFetch the raw feeds.
- **Web searches only fill gaps:** **0 searches** if `gather` returns at least `max_items` usable candidates, otherwise **at most 2**. Standard search mode only.
- **Tiered detail:** the **top `deep_items` (default 3)** stories are each read once via WebFetch with a narrow prompt ("in ≤120 words: key facts, numbers, why it matters; is the article paywalled?") and get 3 sentences. The rest are summarized in 1–2 sentences **from the feed snippet alone**, with no fetch.
- **Paywall alternatives:** at most **1 search per paywalled pick**, and only for picks.
- **Hard caps per run:** ≤ 2 searches + ≤ (deep_items + paywalled picks) searches/fetches, and ≤ 8 fetches in total. No subagents. No re-reading files Claude just wrote.
- **Model:** cloud runs use **Sonnet**. The task is summarizing, not deep reasoning, and Sonnet uses noticeably less of the plan's usage limits than Opus.
- **Tunable per topic:** `max_candidates`, `deep_items`, `max_items` in the topic file. If you want more detail, raise `deep_items`; for a leaner run, lower it.
- **Direct publisher feeds** (for example TechCrunch AI, electrive, UNECE press) are preferred alongside Google News, because they give real URLs and snippets, so no link-resolving fetches are needed.

## Review Focus
1. **Non-ASCII text** (German umlauts, quotes, emoji) in titles and summaries must render correctly in the HTML and in the ntfy push. ntfy headers are latin-1 only, so publish as JSON. Test: `test_notify_payload_utf8`.
2. **HTML/script in a title or summary** from a scraped source must be escaped, not executed. Test: `test_render_escapes_html`.
3. **A first run with no state file, and a quiet day with 0 items**, must both work, with no crash and no empty-looking broken page. Tests: `test_window_first_run`, `test_render_quiet_day`, `test_notify_quiet_day`.
4. **The same story under a different URL** (tracking params, `www.`, trailing slash) or a near-identical title must count as seen. Tests: `test_seen_by_normalized_url`, `test_seen_by_title_fingerprint`.
5. **Unresolved `news.google.com` redirect links** must never be published as the item link. Test: `test_prepare_flags_google_redirects`.
6. **A feed that is down, slow or returns broken XML** must not stop the run. Skip it with a stderr warning. Tests: `test_gather_skips_broken_feed`, `test_gather_timeout` (10s per feed).
7. **A noisy topic** (hundreds of feed entries) must still give Claude ≤ `max_candidates` lines. Test: `test_gather_caps_candidates`.

---

### Task 1: Repo scaffold + topic loader

**Files:**
- Create: `.gitignore` (`__pycache__/`, `.pytest_cache/`, `*.tmp.json`), `requirements-dev.txt` (`pytest`), `site.toml`
- Create: `tools/newsbrief/__init__.py`, `tools/newsbrief/topic.py`
- Create: `topics/ai.md`, `topics/bmw.md`, `topics/homologation.md`
- Test: `tests/test_topic.py`, `tests/conftest.py` (adds `tools/` to `sys.path`)

**Interfaces:**
- Produces: `@dataclass Topic(slug: str, name: str, keywords: list[str], feeds: list[str], exclude: list[str], languages: list[str], max_items: int, max_candidates: int, deep_items: int, ntfy_topic: str, guidance: str)` (defaults: max_items 10, max_candidates 30, deep_items 3); `load_topic(path: Path) -> Topic` (slug = file stem); `load_site(path: Path) -> dict` returning `{"base_url": str}`.

- [ ] **Step 1:** `git init -b main` in the project root and `pip install -r requirements-dev.txt`.
- [ ] **Step 2: Write failing tests** in `tests/test_topic.py`:
  - `test_load_topic_parses_frontmatter`: a tmp file with `+++\nname = "BMW"\nkeywords = ["BMW"]\nfeeds = []\nntfy_topic = "x"\n+++\nCare about EVs.` gives `t.slug == <stem>`, `t.name == "BMW"`, `t.guidance == "Care about EVs."`, `t.max_items == 10`, `t.languages == ["en"]`, `t.exclude == []`.
  - `test_load_topic_missing_required_raises`: no `ntfy_topic` raises `ValueError` mentioning `ntfy_topic`.
  - `test_starter_topics_load`: every `topics/*.md` loads, and each has `1 <= max_items <= 10` and a `ntfy_topic` of at least 16 characters.
- [ ] **Step 3:** Run `python -m pytest tests/test_topic.py -v`. Expect FAIL (module missing).
- [ ] **Step 4:** Implement `topic.py`. Required keys are `name`, `keywords`, `feeds` and `ntfy_topic`. Write `site.toml` with `base_url = "https://<github-user>.github.io/<repo>"` (placeholder until Task 7). Write the 3 starter topics with the spec's keywords, and Google News RSS feeds in the form `https://news.google.com/rss/search?q=<query>+when:1d&hl=en-US&gl=US&ceid=US:en`, plus `hl=de&gl=DE&ceid=DE:de` variants for BMW and homologation. Also add 2–3 **direct publisher RSS feeds** per topic (for example AI: TechCrunch AI, The Verge AI; BMW: BMW Group PressClub, electrive; homologation: UNECE press releases, InterRegs news). Verify each URL returns XML with `python -c "import urllib.request;print(urllib.request.urlopen('<url>',timeout=10).read(200))"`, and drop any that don't. Homologation keywords: UNECE WP.29, EU type-approval 2018/858, GSR2, Euro 7, China GB standards / CCC, US FMVSS / NHTSA. Each `ntfy_topic` is `newsbrief-<slug>-` plus 12 random hex characters (`python -c "import secrets;print(secrets.token_hex(6))"`).
- [ ] **Step 5:** Run the tests and expect PASS. Then commit: `git add -A && git commit -m "feat: scaffold, topic loader, starter topics"`.

### Task 2: State, time window, dedup

**Files:**
- Create: `tools/newsbrief/state.py`
- Test: `tests/test_state.py`

**Interfaces:**
- Produces: `load_state(path: Path) -> dict` (missing file gives `{"last_run": None, "seen": []}`); `save_state(path, state) -> None` (pretty JSON, UTF-8); `normalize_url(url: str) -> str`; `fingerprint(title: str) -> str`; `window_start(state, now: datetime) -> datetime`; `is_seen(state, item: dict) -> bool`; `record(state, items: list[dict], now: datetime) -> None`; `prune(state, now, days: int = 30) -> None`. Each `seen` entry is `{"url": normalized, "fp": fingerprint, "at": iso}`. All datetimes are timezone-aware UTC.

- [ ] **Step 1: Write failing tests:**
  - `test_window_first_run`: empty state at `now` gives `now - 24h`.
  - `test_window_uses_last_run`: `last_run = now - 6h` gives `now - 6h`. If `last_run` is older than 72h, cap the window at 72h.
  - `test_seen_by_normalized_url`: after recording `https://www.x.com/a/?utm_source=t`, an item with `https://x.com/a` is seen.
  - `test_seen_by_title_fingerprint`: `"BMW unveils Neue Klasse SUV!"` and `"BMW Unveils Neue-Klasse SUV"` match.
  - `test_prune_drops_old`: an entry 31 days old is removed and one 29 days old is kept.
  - `test_record_sets_last_run`.
- [ ] **Step 2:** Run `python -m pytest tests/test_state.py -v` and expect FAIL.
- [ ] **Step 3:** Implement. `normalize_url` lowercases the host, strips `www.`, drops `utm_*`, `fbclid`, `gclid` and the fragment, and strips a trailing `/`. `fingerprint` NFKD-normalizes, lowercases, replaces non-alphanumerics with spaces, and joins the sorted unique words of 3 or more characters.
- [ ] **Step 4:** Run the tests and expect PASS. Then commit: `feat: dedup state and time window`.

### Task 3: Paywall check

**Files:**
- Create: `.claude/skills/news-brief/paywalls.txt`, `tools/newsbrief/paywall.py`
- Test: `tests/test_paywall.py`

**Interfaces:**
- Produces: `load_paywalls(path: Path) -> list[str]` (skips blank lines and `#` comments); `is_paywalled(url: str, entries: list[str]) -> bool`. An entry is a domain (matches the domain and its subdomains) or `domain/path-prefix`.

- [ ] **Step 1: Write failing tests:** `test_domain_and_subdomain` (`ft.com` blocks `https://www.ft.com/x` and `https://markets.ft.com/y`, but not `https://draft.com`); `test_path_prefix` (`spiegel.de/plus` blocks `https://www.spiegel.de/plus/a` but not `https://www.spiegel.de/auto/b`); `test_comments_ignored`.
- [ ] **Step 2:** Run the tests and expect FAIL.
- [ ] **Step 3:** Implement. Seed `paywalls.txt` with: ft.com, wsj.com, bloomberg.com, economist.com, nytimes.com, washingtonpost.com, theinformation.com, businessinsider.com, barrons.com, handelsblatt.com, faz.net/aktuell/wirtschaft, sueddeutsche.de, zeit.de/zplus, spiegel.de/plus, welt.de/plus, wiwo.de, automobilwoche.de, autonews.com, theathletic.com, hbr.org.
- [ ] **Step 4:** Run the tests and expect PASS. Then commit: `feat: paywall list and check`.

### Task 4: `gather` command (fetch feeds in Python + filter + compact output)

**Files:**
- Create: `tools/newsbrief/feeds.py`, `tools/newsbrief/prepare.py`, `tools/brief.py` (argparse CLI)
- Test: `tests/test_feeds.py`, `tests/test_prepare.py`, `tests/fixtures/googlenews.xml`, `tests/fixtures/atom.xml` (small hand-made samples)

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces:
  - `parse_feed(xml_bytes: bytes) -> list[dict]` handles RSS 2.0 and Atom. Each candidate is `{"title", "url", "source", "source_url", "published", "snippet"}`. For Google News, `source`/`source_url` come from `<source url=…>`, and the title has its trailing ` - <Source>` stripped. `snippet` is the description with HTML stripped, truncated to 200 chars.
  - `fetch_feeds(urls: list[str], timeout: float = 10) -> list[dict]` uses urllib with a browser-like User-Agent. A failing feed prints `warn: feed failed <url>` to stderr and is skipped.
  - `prepare(candidates, topic, state, paywalls, now) -> list[dict]` drops items that are outside the window, seen, or match `exclude` (case-insensitive substring of the title), and merges same-fingerprint duplicates (keeping a non-paywalled URL if either has one). It adds `"paywalled": bool` (checked on `url`, and on `source_url` for Google News items) and `"needs_resolve": bool` (true when the host is `news.google.com`). It sorts newest first and caps at `topic.max_candidates`.
  - `to_compact(items) -> str`, one line per item: `id|source|YYYY-MM-DD HH:MM|title|snippet|flags`, where flags is any of `PW`, `GN`. The full items are written to `gather.tmp.json`, keyed by `id`.
  - CLI: `python tools/brief.py gather <slug> [--extra extra.json]` prints the compact lines to stdout and `kept N of M from F feeds` to stderr. `--extra` merges Claude's search results (same candidate schema) through the same filter.

- [ ] **Step 1: Write failing tests:** `test_parse_google_news_rss` (fixture: source name, source_url, title suffix stripped), `test_parse_atom`, `test_snippet_stripped_and_truncated`, `test_gather_skips_broken_feed` (monkeypatch urlopen to raise), `test_gather_timeout`, `test_prepare_drops_old_and_seen`, `test_prepare_exclude_terms`, `test_prepare_merges_duplicates_prefers_free`, `test_prepare_flags_paywalled` (via source_url), `test_prepare_flags_google_redirects`, `test_prepare_bad_date_kept_and_flagged` (`"date_unknown": true`), `test_gather_caps_candidates` (100 inputs, max_candidates 30, 30 out), and `test_compact_line_format`.
- [ ] **Step 2:** Run `python -m pytest tests/test_feeds.py tests/test_prepare.py -v` and expect FAIL.
- [ ] **Step 3:** Implement with `xml.etree.ElementTree` and `email.utils.parsedate_to_datetime` for RSS dates. Accept a `Z` suffix and naive datetimes, treating naive as UTC.
- [ ] **Step 4:** Run the tests and expect PASS. Then commit: `feat: gather command (feeds, filter, compact output)`.

### Task 5: Rendering (brief page + indexes)

**Files:**
- Create: `.claude/skills/news-brief/template.html`, `tools/newsbrief/render.py`
- Test: `tests/test_render.py`

**Interfaces:**
- Input picks JSON (written by Claude): `{"tldr": [str, ...], "items": [{"title", "url" | null, "source", "published", "summary"}]}`. `url: null` means summary only.
- Produces: `render_brief(topic: Topic, picks: dict, date: str, template: str) -> str`; `render_topic_archive(topic, dates: list[str]) -> str`; `render_home(entries: list[dict]) -> str`, where an entry is `{"slug", "name", "latest_date", "count"}`. The template uses the placeholders `{{TITLE}}`, `{{DATE}}`, `{{TLDR}}`, `{{ITEMS}}`, `{{ARCHIVE_LINK}}` and contains the noindex meta tag. The design is mobile-first, has inline CSS, readable 17px body text and a dark-mode media query.

- [ ] **Step 1: Write failing tests:** `test_render_has_noindex`; `test_render_escapes_html` (title `<script>x</script>` appears escaped); `test_render_umlauts` (`"Zulassung für Fahrzeuge"` survives as-is in a UTF-8 page with `<meta charset="utf-8">`); `test_render_summary_only_has_no_link` (an item with `url: null` has no `<a` and shows the text `summary only`); `test_render_quiet_day` (0 items gives the text `Quiet day`); `test_render_links_open_new_tab_noopener`.
- [ ] **Step 2:** Run the tests and expect FAIL.
- [ ] **Step 3:** Implement with `html.escape` on every interpolated value.
- [ ] **Step 4:** Run the tests and expect PASS. Then commit: `feat: html rendering`.

### Task 6: Notify + `publish` command

**Files:**
- Create: `tools/newsbrief/notify.py`, `tools/newsbrief/publish.py`; modify `tools/brief.py`
- Test: `tests/test_notify.py`, `tests/test_publish.py`

**Interfaces:**
- Produces: `build_ntfy(topic: Topic, picks: dict, page_url: str) -> dict`, a JSON body for `POST https://ntfy.sh/` with `{"topic", "title", "message", "click", "tags": ["newspaper"]}`. The title is `"<name> brief · N items"`, or `"<name> · quiet day"` when N=0. The message holds the first 3 titles as `• title` lines. `send_ntfy(payload: dict) -> int` (urllib, returns the HTTP status). `publish(slug, picks_path, now, root: Path, send: bool = True) -> dict` writes `docs/<slug>/<date>.html` and `docs/<slug>/index.html` (a copy of the latest), `docs/<slug>/archive.html` and `docs/index.html`. It records the picks' URLs and titles into the state, prunes, saves, and then (if `send`) notifies. It returns `{"page_url", "count", "ntfy_status"}`. CLI: `python tools/brief.py publish <slug> <picks.json> [--no-send]`. `docs/.nojekyll` is created if it's missing.

- [ ] **Step 1: Write failing tests:** `test_notify_payload_utf8` (a title with `ü` round-trips through `json.dumps(..., ensure_ascii=False).encode("utf-8")`), `test_notify_quiet_day`, `test_notify_top3_only`, `test_publish_writes_files_and_state` (tmp root, `send=False`: the files exist, state `seen` has N entries and `last_run` is set), `test_publish_home_lists_all_topics`.
- [ ] **Step 2:** Run the tests and expect FAIL.
- [ ] **Step 3:** Implement. The date is the local date in Europe/Berlin (`zoneinfo`). `page_url = base_url + "/<slug>/"`.
- [ ] **Step 4:** Run the full suite with `python -m pytest -v` and expect everything to PASS. Then commit: `feat: publish command and ntfy notify`.

### Task 7: The skill + first real local run

**Files:**
- Create: `.claude/skills/news-brief/SKILL.md`, `README.md`

**Interfaces:**
- Consumes: the CLI from Tasks 4 and 6.

- [ ] **Step 1:** Write `SKILL.md` (frontmatter `name: news-brief` plus a description saying to trigger on `/news-brief <slug>` or "run the <topic> brief"). The body is the spec's 11-step procedure, made concrete:
  0. **Budget rules at the top of the skill** (copied from "Token budget"): no WebFetch of feeds, ≤ 2 gap searches, ≤ 8 fetches in total, no subagents, don't re-read files you wrote.
  1. Read `topics/<slug>.md`'s guidance (the body only; Python already has the settings).
  2. `python tools/brief.py gather <slug>`, then read only the compact lines it prints.
  3. Only if fewer than `max_items` usable lines: run ≤ 2 WebSearches built from the guidance, write the results to `extra.tmp.json`, and re-run `gather --extra extra.tmp.json`.
  4. Pick up to `max_items` ids by the guidance. Never pad. Mark the top `deep_items` as deep.
  5. **Deep picks:** one WebFetch each, with the narrow prompt from the token budget. If the fetch reports a paywall, treat the pick as `PW`.
  6. **`PW` or `GN` picks:** one WebSearch for a free outlet covering the same story. If a free URL is found, use it. If not, set `url: null` (summary only). Non-deep picks get no extra fetch, because the paywall list plus the source domain is the check.
  7. Write `picks.tmp.json`: an English TL;DR of 2–3 bullets, 3 sentences for deep picks, and 1–2 sentences from the snippet for the others. Factual, no hype. Copy `title`/`source`/`published` from `gather.tmp.json` by id; don't retype them.
  8. `python tools/brief.py publish <slug> picks.tmp.json`.
  9. `git add docs state && git commit -m "brief: <slug> <date>" && git push`.
  10. Delete the tmp files, then report the page URL and the item count.
- [ ] **Step 2:** Write `README.md`: how to add a topic (copy a topic file, give it a new random ntfy topic), how to subscribe in the ntfy phone app, and how to change schedules.
- [ ] **Step 3:** Run `/news-brief ai` locally. The push gets sent, but nobody is subscribed until Task 8, which is fine. Skip the `git push` while there's no remote yet. Check: 5–10 items, every link opens without a paywall, `state/ai.json` updated. **[Verify]** Open `docs/ai/index.html` in a browser.
- [ ] **Step 3b: [Verify token use]** After the run, check `/cost` (or the session's context usage). The target is **≤ ~40k tokens in total per topic run**. If it's over, find which step blew up (usually a WebFetch with no narrow prompt, or too many candidates), then tighten that step and re-run.
- [ ] **Step 4:** Run `/news-brief ai` again. Expect only genuinely new items, or "Quiet day".
- [ ] **Step 5:** Commit: `feat: news-brief skill and readme`.

### Task 8: GitHub, Pages, phone (with Sebastian)

- [ ] **Step 1 (Sebastian):** Create a **public** GitHub repo (for example `news-brief`) on github.com. Then run `git remote add origin <url> && git push -u origin main`.
- [ ] **Step 2 (Sebastian):** Repo → Settings → Pages → Source: "Deploy from branch", `main`, `/docs`. Put the resulting URL into `site.toml` and commit.
- [ ] **Step 3 (Sebastian):** Install the ntfy app on the phone and subscribe to the three `ntfy_topic` values.
- [ ] **Step 4:** Run `/news-brief bmw` locally. **[Verify]** The push arrives on the phone, and tapping it opens the Pages briefing.

### Task 9: Cloud schedules

- [ ] **Step 1:** Use the `schedule` skill to create the task "news-brief ai" on the GitHub repo, with the prompt `/news-brief ai`, **model Sonnet**, and cron `0 7 * * *` Europe/Berlin. Allow pushing to `main` and network access to `news.google.com`, the publisher sites and `ntfy.sh`.
- [ ] **Step 2:** Trigger a run now. **[Verify]** With the PC idle: a new commit `brief: ai <date>` appears on GitHub, the Pages page updates within a few minutes, and the phone gets the push.
- [ ] **Step 3:** If Step 2 passes, create "news-brief bmw" (07:15) and "news-brief homologation" (07:30).
