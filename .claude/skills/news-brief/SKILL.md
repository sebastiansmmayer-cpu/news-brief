---
name: news-brief
description: Produce today's news briefing for one topic in this repo (topics/<slug>.md), publish it to GitHub Pages and push a phone notification. Use for "/news-brief <slug>" or "run the <topic> brief".
---

# news-brief

Argument: a topic slug (a file in `topics/`). If none is given, list the slugs and stop.
Run from the repo root. Use `python3`, or `python` if `python3` is missing.

## Budget (hard rules; this runs daily, so tokens matter)
- Never WebFetch a feed. Python reads feeds; you read only the compact lines it prints.
- At most 2 gap-filling WebSearches, and at most 8 WebFetch calls per run. No subagents.
- Exception: if the topic body has a "Search budget for this topic" paragraph, follow it instead of the 2-search rule in step 3 (the other limits stay).
- Don't re-read files you wrote. Don't read `gather.tmp.json`; use `brief.py show` instead.
- Keep summaries short: 3 sentences for deep picks, 1–2 for the rest and for "more" items.

## Steps
1. Read only the body (the text after the second `+++`) of `topics/<slug>.md`. That text is the reader's interests. Note `min_items`, `max_items`, `more_items` and `deep_items` from the frontmatter (defaults 5, 10, 10, 3), plus `labels` and `sections` if present.
2. Run `python3 tools/brief.py gather <slug>`. Each line on stdout is `id|source|date|title|snippet|flags`. Flags: `C<n>` = covered by n outlets (a strong importance signal); `PW` = paywalled; `GN` = Google News redirect link (no usable URL).
3. Only if fewer than `min_items + more_items` lines look relevant (with `sections`: fewer than `min_items` for any section): run at most 2 WebSearches built from the interests. Write the results to `extra.tmp.json` as `[{"title","url","source","published"}]` (ISO dates) and re-run `gather <slug> --extra extra.tmp.json`.
4. Pick the **main** stories: between `min_items` and `max_items` ids that matter most for the interests. Prefer `C<n>` stories and real news over opinion. Always reach `min_items`: on a slow day, fill up with the next most relevant real news (still no listicles, stock tips or ads). Mark the top `deep_items` as **deep**. Then pick up to `more_items` further ids as **more**: still relevant and real news, but less important. No story may appear in both lists. **With `sections`:** do this per section (each section gets `min_items` to `max_items` main stories; `more_items` is the total for "more" across all sections), and assign each story to exactly one section as the topic body describes.
5. Run `python3 tools/brief.py show <id> <id> ...` for all your picks (main and more). It prints `orig_title`, `orig_url`, `source` and `published` per id.
6. **Links (main picks only):** a main pick flagged `PW` or `GN` needs a free link. A "more" pick flagged `PW` or `GN` just gets `url` null; never search for it. Run one WebSearch for the headline, passing the paywall domains as `blocked_domains` (ft.com, wsj.com, bloomberg.com, nytimes.com, washingtonpost.com, businessinsider.com, economist.com, theinformation.com, handelsblatt.com). Take a result from a reputable outlet, and prefer the original publisher or a wire service over aggregators. If none, set `url` to null ("summary only"). The search answer already summarizes the story: **use it as the detail source for that pick**; don't fetch the page as well.
7. **Deep picks not covered by step 6** (they have a direct link): WebFetch once with the prompt "In ≤120 words: the key facts, numbers and why it matters. Last line: PAYWALL yes/no." If PAYWALL yes, run step 6 for that pick. Other picks are summarized from their snippet only.
8. Write `picks.tmp.json`: `{"tldr": [exactly 5 short bullets, or one per main item if fewer], "items": [{"title","url","source","published","summary","label","orig_title","orig_url"}], "more": [same fields, no label]}`. `tldr` is the "Top 5": the five most important facts of the briefing, each one sentence of at most ~15 words. `label` is exactly one entry of the topic's `labels` list, spelled the same (pick the closest). With `sections`, every main and "more" item also gets `"section"`: exactly one entry of `sections`; the Top 5 then covers the whole briefing, not one section. Copy `orig_title`/`orig_url`/`published` from step 5 unchanged; they're how tomorrow's run recognizes the story. Write everything else in English, factual and with no hype; translate German headlines. Clean up `source` (for example "TechCrunch", not the feed's long name). Most important first. Deep picks get 3 sentences, the other main picks 1–2, "more" picks 1–2 (from the snippet: what happened and why it could be interesting). Never state what no source said. **About box (optional):** if the topic body asks for one, give an item `"about": [{"name","what"}]`, one short line per company as the body describes; otherwise leave `about` out.
9. Run `python3 tools/brief.py publish <slug> picks.tmp.json`. It writes `docs/` and `state/` and prints `{"page_url","count"}`.
10. Run `git add docs state && git commit -m "brief: <slug> <YYYY-MM-DD>"`. If a remote exists, run `git pull --rebase` and then `git push`. If the push fails, repeat `git pull --rebase && git push` once. If it still fails, stop: report the error and **skip step 11**, so no ping points at a page that never went live.
11. Only after a successful push (or when there's no remote): run `python3 tools/brief.py notify <slug> picks.tmp.json`.
12. Delete `*.tmp.json`. Reply in one line: the page URL, the item count and the ntfy status.
