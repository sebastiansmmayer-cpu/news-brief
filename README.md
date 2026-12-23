# news-brief

A daily news briefing per topic. Feeds are read by a small Python helper, and Claude picks and summarizes the stories. Each briefing is published to GitHub Pages and announced on your phone via [ntfy](https://ntfy.sh).

## Run it
In Claude Code, in this folder: `/news-brief ai` (or `automotive`, `crypto`, `ai-startups`, `health`).
Each topic has its own cloud scheduled task, running daily at 08:00 Munich time. (If an evening run is ever added again, its page is saved as `<date>-evening.html`, so the morning page stays in the archive.)

## Weekly AI review (Sundays 18:00)
`/weekly-brief` builds `topics/ai-weekly.md` from the last 7 days of `ai` pages (`python tools/brief.py week ai`),
sorted into the same three sections as the daily AI brief (Try it · Money / career · Know it), plus a Top 5 with
"Try this week" and a "Deep dive idea". No web searches. It pushes to the `ai` phone channel (`notify_as = "ai"`).

## Claude Code weekly (Sundays 18:00)
`/news-brief claude-code` covers the last 7 days (`window_days = 7` in the topic file) in three sections: what
**Boris Cherny** (creator of Claude Code) said and built, what people **built with Claude Code** (and whether it earns
money), and **news & features**. Feeds: Google/Bing News, Hacker News, the Claude Code GitHub releases, Simon Willison,
dev.to. X and Reddit block feed readers, so the topic body asks for 4 fixed WebSearches instead. Own phone channel.

## Add a topic
1. Copy a file in `topics/`, for example `topics/crypto.md` to `topics/tesla.md`. The file name is the command argument.
2. Edit `name`, `keywords`, `feeds`, `exclude`, and the text below the second `+++` (what you care about, what to skip).
   - Google News feed: `https://news.google.com/rss/search?q=<query>+when:1d&hl=en-US&gl=US&ceid=US:en`
   - Bing News feed: `https://www.bing.com/news/search?format=rss&setmkt=en-US&setlang=en&q=<query>` (keep queries simple)
3. Give it its own notification channel (see "Phone notifications").
4. Try it with `python tools/brief.py gather <slug>` and check that the lines look relevant. Then add a cloud schedule for it.

## Settings per topic
| key | default | what it does |
|---|---|---|
| `min_items` | 5 | fewest main stories (filled up on slow days) |
| `max_items` | 10 | most main stories in a briefing |
| `more_items` | 10 | extra headlines with a short summary at the bottom ("More news") |
| `deep_items` | 3 | stories that get read in full (more detail, more tokens) |
| `max_candidates` | 30 | headlines Claude looks at (more = more tokens) |
| `exclude` | [] | whole words that drop a headline |

## Phone notifications
Each topic pushes to a secret ntfy channel name. Anyone who knows the name can read **and send** to it, so the names are never stored in this public repo:
- **Locally:** `ntfy.local.toml` (git-ignored), one line per topic: `crypto = "newsbrief-crypto-<random>"`. Make a random part with `python -c "import secrets;print(secrets.token_hex(8))"`.
- **Cloud schedule:** an environment variable per topic, `NEWSBRIEF_NTFY_<SLUG>` (for example `NEWSBRIEF_NTFY_CRYPTO`; a dash becomes `_`), with the same value.

On the phone, install the **ntfy** app, tap +, and subscribe to each channel name on `ntfy.sh`.
The ping is only sent after the briefing has been pushed to GitHub.

## Paywalls
`.claude/skills/news-brief/paywalls.txt` lists paywalled sites. Stories from them are summarized, but linked only through a free outlet covering the same story, or shown as "summary only".

## Setup checklist
- Put your GitHub Pages address in `site.toml` (`base_url`).
- Python 3.11 or newer (for `tomllib`).

## Tests
`python -m pip install -r requirements-dev.txt && python -m pytest`
