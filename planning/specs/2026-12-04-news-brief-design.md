# Design: `news-brief` — daily topic briefings

## Context
Sebastian wants to stay current on a few areas (AI news, big tech companies, car homologation, BMW, …) without reading the web himself. Each topic runs on its own schedule. The result is a short, scannable briefing with free links only: paywalled sources may be read for facts, but the link he gets must open without paying. The briefing arrives as an HTML page plus a phone push. The project folder `c:\Users\sebas\Projects\01_Ai_News` is empty, so this is a new build.

## Decisions made (by Sebastian)
- **Trigger:** cloud scheduled tasks (`/schedule`), one per topic. They run even when the PC is off.
- **Delivery:** HTML page hosted on **GitHub Pages** (public repo) plus a **phone push notification** that links to the page.
- **Topic definition:** one file per topic (`topics/<slug>.md`).
- **Depth:** 5–10 key items per run, each with a headline, a 2–3 sentence summary and a free link, plus a short TL;DR at the top.
- **Approach B: feeds first, then search,** with memory of what was already sent.

## Approaches considered
- **A. Search only.** The simplest option, but it repeats stories and quality varies from run to run. Rejected.
- **B. Feeds + search + dedup state.** Chosen. Dated feeds give reliable "what's new", and `seen.json` stops repeats.
- **GitHub Actions + Claude API script.** Costs API money on every run, while the subscription already covers scheduled tasks. Rejected.

## Goals / non-goals / anti-goals
- **Goals:** a daily "what changed" briefing per topic; adding a topic means adding one file; zero running cost.
- **Non-goals:** a full news reader app, comments or likes, an email digest for now (could be added later).
- **Anti-goals:** links that hit a paywall; repeating yesterday's stories; long walls of text; padding a quiet day with filler.

## Repo layout (this folder becomes a git repo, pushed to GitHub, Pages served from `/docs`)
```
.claude/skills/news-brief/SKILL.md      # the run procedure (below)
.claude/skills/news-brief/template.html # fixed report template (inline CSS, mobile-first, <meta name="robots" content="noindex">)
.claude/skills/news-brief/paywalls.txt  # known paywalled domains (ft.com, wsj.com, bloomberg.com, handelsblatt.com, spiegel.de/plus, theinformation.com, …)
topics/ai.md  topics/bmw.md  topics/homologation.md
state/<slug>.json                       # seen story URLs + title fingerprints, pruned to 30 days, plus last_run timestamp
docs/index.html                         # landing page: all topics, newest first
docs/<slug>/index.html                  # latest briefing for the topic
docs/<slug>/YYYY-MM-DD.html             # archive
README.md                               # how to add a topic + ntfy setup
```

## Topic file format (`topics/<slug>.md`)
YAML frontmatter followed by free-text guidance:
```yaml
name: BMW
keywords: ["BMW", "BMW Group", "Neue Klasse", "Rolls-Royce Motor Cars", "MINI"]
feeds:
  - https://news.google.com/rss/search?q=BMW+when:1d&hl=en-US&gl=US&ceid=US:en
  - https://news.google.com/rss/search?q=BMW+when:1d&hl=de&gl=DE&ceid=DE:de
exclude: ["BMW motorcycle race results", "used car listings"]
languages: [en, de]        # sources searched; output is always English
lookback: since_last_run   # falls back to 24h
max_items: 10
ntfy_topic: <random-unguessable-string>
```
Body: "What I care about: production, EVs, strategy, regulation, earnings. Skip lifestyle and sponsoring."

## Run procedure (`SKILL.md`, invoked as `/news-brief <slug>`)
1. **Load** `topics/<slug>.md` and `state/<slug>.json`. Work out the time window (since `last_run`, or 24h).
2. **Feeds:** fetch each feed and keep the entries inside the window. Resolve Google News redirect links to the publisher URL.
3. **Search:** 3–6 web searches built from the keywords and the topic body, to fill gaps and catch sources the feeds missed.
4. **Filter:** drop anything outside the window, on the exclude list, or already in `seen` (matched on URL or on a near-identical title). Merge duplicates of the same story.
5. **Rank and pick** 5–10 by importance for the topic's stated interests. On a quiet day, pick fewer. Never pad.
6. **Free-link check:** for each pick, a domain on `paywalls.txt`, or a fetched page showing paywall markers, means finding a free outlet covering the same story and linking that. If none exists, keep the item, mark it "summary only" and show no link.
7. **Write:** a TL;DR of 2–3 bullets, then each item as headline · source · date · 2–3 sentence summary · free link.
8. **Render** from `template.html` to `docs/<slug>/YYYY-MM-DD.html` and `docs/<slug>/index.html`. Refresh `docs/index.html`.
9. **State:** append the picks to `seen`, prune entries older than 30 days, and set `last_run`.
10. **Publish:** `git add` → commit `"brief: <slug> YYYY-MM-DD"` → push to `main`.
11. **Notify:** `curl -H "Title: BMW brief · 7 items" -H "Click: <pages-url>" -d "<top 3 headlines>" https://ntfy.sh/<ntfy_topic>`.

## Scheduling
One cloud scheduled task per topic, prompt `/news-brief <slug>`, on this repo. Proposed times (Europe/Berlin): AI 07:00, BMW 07:15, Homologation 07:30, each easy to change. An evening run is the same task with a second time.

## My calls (please check)
- Output is always English; sources are searched in English and German.
- On a quiet day, still publish a short page, and the push says "quiet day: N items".
- The ntfy topic name is random, because ntfy topics are readable by anyone who knows the name.
- Pages carry `noindex`, but the repo is public, so anyone with the link can read the briefings.
- Starter topics: AI, BMW, homologation (UNECE WP.29, EU type-approval, Chinese GB standards, US FMVSS).

## Risks to verify early in implementation
- The cloud scheduled task can **push to `main`** of the repo (branch-push permission setting).
- The cloud environment allows **outbound requests** to news.google.com, the publisher sites and ntfy.sh. If not, add them to the environment's allowed network list.

## Verification
1. Run `/news-brief ai` locally in Claude Code. Check that the HTML renders, there are 5–10 items, every link opens without a paywall and `state/ai.json` is updated.
2. Run it again right away. It should report nothing new, or only genuinely new items (dedup works).
3. Push to GitHub, enable Pages, and confirm the URL loads on the phone.
4. Install ntfy on the phone, subscribe to the topic, and confirm the push arrives and opens the page.
5. Create one cloud scheduled task, trigger it to run now, and confirm the commit, the page and the push all happen with the PC idle. Then add the other topics.

## Next step after approval
Save this design to `docs/superpowers/specs/2026-12-04-news-brief-design.md`, then use superpowers:writing-plans to produce the step-by-step implementation plan.

## Addendum (2026-12-04): token efficiency
Sebastian asked that each run use as few tokens as possible while keeping useful detail. Changes:
- Feeds are fetched and parsed by a Python helper (`gather`), not by Claude. Claude sees ≤ 30 compact candidate lines.
- Web searches only fill gaps: 0 if the feeds give enough, otherwise ≤ 2.
- Tiered detail: the top 3 stories are read (one narrow fetch each) and get 3 sentences. The rest get 1–2 sentences from the feed snippet, with no fetch.
- Hard caps: ≤ 8 fetches per run, no subagents. Cloud runs use Sonnet.
- Per-topic knobs: `max_candidates`, `deep_items`, `max_items`.
- Target: ≤ ~40k tokens per topic run, checked during the first local run.
- Topic frontmatter is TOML (stdlib `tomllib`). Design notes live in `planning/` because `docs/` is the public Pages folder.
