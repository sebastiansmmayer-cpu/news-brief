---
name: weekly-brief
description: Produce the Sunday "AI weekly" review (topics/ai-weekly.md) from the last 7 days of daily "ai" briefings, publish it to GitHub Pages and push a phone notification. Use for "/weekly-brief" or "run the weekly AI review".
---

# weekly-brief

Run from the repo root. Use `python3`, or `python` if `python3` is missing.

## Budget (hard rules)
- No WebSearch and no WebFetch. Everything comes from the week's published pages. No subagents.
- Don't read `docs/` pages yourself; `brief.py week` prints them compactly.

## Steps
1. Read only the body (the text after the second `+++`) of `topics/ai.md`. It describes the reader and the three
   sections (**Try it**, **Money / career**, **Know it**). The weekly review uses the same reader and sections.
2. Run `python3 tools/brief.py week ai`. Each line is `day|kind|section|label|title|summary|url|meta`
   (`kind` = main or more; `meta` = "source · date"; older days may have no section).
3. Pick the week's stories that matter most to this reader: per section 0 to 5, most important first. Never pad:
   an empty section is fine. Merge follow-ups of the same story into one item with the latest facts (use the newest
   line's url). Prefer stories that were `main`; a `more` story only if it clearly matters. Assign every pick to
   exactly one section as `topics/ai.md` describes, even if its line had another or no section.
4. Write `picks.tmp.json`:
   `{"tldr": [5 bullets], "items": [{"title","url","source","published","summary","label","section","orig_title","orig_url"}], "more": []}`
   - `tldr` (shown as "Top 5"), each one sentence of at most ~20 words:
     1–3: the three most important things this week **for this reader**;
     4: "Try this week: …", one concrete tool or feature to try, from the Try it picks (if none, the most
        useful thing to explore);
     5: "Deep dive idea: <topic>", a topic that came up several times this week and is worth one `/learn` session.
   - `summary`: 2 sentences. First "Why it matters: …" for this reader, then the key facts. Never state what no
     line said.
   - `source`: from `meta` (the part before " · "). `published`: the line's `day` as `YYYY-MM-DDT12:00:00+00:00`.
     `orig_title`/`orig_url`: the same as `title`/`url`. `url`: null if the line had none.
   - `label`: exactly one entry of the `labels` list in `topics/ai-weekly.md` (closest; "Tools" for Try it picks
     that fit nothing else).
5. Run `python3 tools/brief.py publish ai-weekly picks.tmp.json`.
6. Run `git add docs state && git commit -m "brief: ai-weekly <YYYY-MM-DD>"`. If a remote exists, run
   `git pull --rebase` and then `git push`. If the push fails, repeat `git pull --rebase && git push` once. If it
   still fails, stop: report the error and skip step 7.
7. Only after a successful push (or when there's no remote): run `python3 tools/brief.py notify ai-weekly picks.tmp.json`.
   It pushes to the "ai" phone channel (`notify_as` in the topic file).
8. Delete `*.tmp.json`. Reply in one line: the page URL, the item count and the ntfy status.
