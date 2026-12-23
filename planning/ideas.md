# Ideas for the news briefing

*Ideas for the briefing. Added 2026-12-23.*

**Status key:** 💡 idea · 🔨 building · ✅ done · ❌ dropped

---

## 1. "What matters to me" sorting (AI topic) ✅ built 2026-12-23
**Problem:** the daily AI briefing lists the news, but I still have to work out what is relevant to me.
**Idea:** sort every story in the `ai` briefing into three buckets:
- **Try it:** new tools or features I could use this week
- **Money / career:** AI evaluation gigs, regtech/compliance-AI startups, AI jobs in automotive and regulation
- **Know it:** big model releases, AI regulation (EU AI Act etc.)

Leave out everything that fits none of the three. Each story gets one line on why it matters to me.
**How:** mostly a change to the text in `topics/ai.md` (what I care about) plus the bucket headings in the briefing template.

## 2. Weekly AI review (Sunday) ✅ built 2026-12-23 (Sundays 18:00)
**Problem:** daily news is easy to forget; nothing adds up over time.
**Idea:** every Sunday, one extra page built from the week's AI briefings:
- **What changed this week that matters to me** (top 3–5 from the "matters to me" buckets)
- **One thing to try** this week (a concrete tool or feature, with a link)
- **Topic for a deep dive** if something keeps coming up (hand over to `/learn` in 06_Learning)

Push it to the phone like the daily briefings. Optional: also add three lines to an "AI Radar" note in Obsidian (what changed · what I tried · what I want to try next), so I can see what I've learned over the months.
**How:** a new cloud schedule on Sundays that reads the last 7 daily `ai` pages and writes a short summary page.

## 3. Better sources for the AI topic ✅ built 2026-12-23 (OpenAI, DeepMind, Simon Willison, Ben's Bites; The Batch not added yet)
**Idea:** add the original sources as feeds in `topics/ai.md`: Anthropic, OpenAI and Google DeepMind blogs, *The Batch* (Andrew Ng), *Ben's Bites*, and Simon Willison's blog. Fewer hype outlets.

## 4. Claude Code weekly (Sunday) ✅ built 2026-12-23 (Sundays 18:00)
**Idea:** every Sunday, what Boris Cherny (creator of Claude Code) is doing and building, what people built with
Claude Code (and whether it earns money), plus new Claude Code features. Sources: news, Hacker News, GitHub
releases, dev.to, and web searches for X and Reddit (both block feed readers).
**How:** new topic `topics/claude-code.md` with a 7-day window (`window_days`), own phone channel.
