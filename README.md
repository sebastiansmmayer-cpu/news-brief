# news-brief

A daily news briefing per topic. Feeds are read by a small Python helper, and Claude picks and summarizes the stories. Each briefing is published to GitHub Pages and announced on your phone via [ntfy](https://ntfy.sh).

## Run it
In Claude Code, in this folder: `/news-brief ai` (or `bmw`, `homologation`).
The cloud scheduled tasks run the same command every morning.

## Add a topic
1. Copy a file in `topics/`, for example `topics/bmw.md` to `topics/tesla.md`. The file name is the command argument.
2. Edit `name`, `keywords`, `feeds`, `exclude`, and the text below the second `+++` (what you care about, what to skip).
   - Google News feed: `https://news.google.com/rss/search?q=<query>+when:1d&hl=en-US&gl=US&ceid=US:en`
   - Bing News feed: `https://www.bing.com/news/search?format=rss&setmkt=en-US&setlang=en&q=<query>` (keep queries simple)
3. Give it its own `ntfy_topic`: `newsbrief-<slug>-` plus the output of `python -c "import secrets;print(secrets.token_hex(6))"`.
4. Try it with `python tools/brief.py gather <slug>` and check that the lines look relevant. Then add a cloud schedule for it.

## Settings per topic
| key | default | what it does |
|---|---|---|
| `max_items` | 10 | most stories in a briefing |
| `deep_items` | 3 | stories that get read in full (more detail, more tokens) |
| `max_candidates` | 30 | headlines Claude looks at (more = more tokens) |
| `exclude` | [] | whole words that drop a headline |

## Phone notifications
Install the **ntfy** app (Android/iOS), tap +, and subscribe to each topic's `ntfy_topic` value on the server `ntfy.sh`.
Treat the names like passwords: anyone who knows a name can read its notifications.

## Paywalls
`.claude/skills/news-brief/paywalls.txt` lists paywalled sites. Stories from them are summarized, but linked only through a free outlet covering the same story, or shown as "summary only".

## Tests
`python -m pip install -r requirements-dev.txt && python -m pytest`
