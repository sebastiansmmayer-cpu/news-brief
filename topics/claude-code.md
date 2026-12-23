+++
name = "Claude Code weekly"
keywords = ["Claude Code", "Boris Cherny", "built with Claude Code", "Anthropic"]
feeds = [
  "https://news.google.com/rss/search?q=%22Boris+Cherny%22+when:7d&hl=en-US&gl=US&ceid=US:en",
  "https://hnrss.org/newest?q=%22Boris+Cherny%22",
  "https://news.google.com/rss/search?q=%22Claude+Code%22+when:7d&hl=en-US&gl=US&ceid=US:en",
  "https://news.google.com/rss/search?q=%22built+with+Claude+Code%22+OR+%22using+Claude+Code%22+when:7d&hl=en-US&gl=US&ceid=US:en",
  "https://www.bing.com/news/search?format=rss&setmkt=en-US&setlang=en&q=%22Claude+Code%22",
  "https://hnrss.org/newest?q=%22Claude+Code%22&points=20",
  "https://hnrss.org/show?q=%22Claude+Code%22",
  "https://github.com/anthropics/claude-code/releases.atom",
  "https://simonwillison.net/tags/claude-code.atom",
  "https://dev.to/feed/tag/claudecode",
]
exclude = ["stock to buy", "stocks", "price prediction", "sponsored", "Motley Fool"]
languages = ["en"]
window_days = 7
sections = ["Boris Cherny", "Built with Claude Code", "News & features"]
labels = ["Boris", "Project", "Made money", "Feature", "Release", "Tip"]
min_items = 0
max_items = 5
more_items = 8
max_candidates = 60
deep_items = 3
+++
Weekly (Sundays). Covers the last 7 days. Three sections; put each story in exactly one, leave out what fits none.
Never pad a section. Start every summary with one short "Why it matters:" sentence aimed at the reader below.

The reader: a non-coder who builds his own tools with Claude Code and is looking for side-business ideas. He wants
to know what people build with it, what earns money, and what the Claude Code team is doing.

**Search budget for this topic (replaces the normal step-3 rule):** always run exactly these 4 WebSearches, even
if the feeds look full, because X and Reddit can't be read as feeds. Keep only results from the last 7 days.
1. `Boris Cherny Claude Code` (news, talks, podcasts, interviews this week)
2. `site:x.com bcherny` (his posts on X)
3. `site:reddit.com "built with Claude Code" OR "made with Claude Code"`
4. `site:x.com "built with Claude Code" OR "shipped with Claude Code"`
Write the results to `extra.tmp.json` and re-run gather with `--extra`, as step 3 describes.

**Boris Cherny:** what Boris Cherny (creator and head of Claude Code at Anthropic, @bcherny on X) said, shipped,
announced or built this week: posts, talks, podcasts, interviews, his own side projects, how he uses Claude Code.
If nothing new from him this week, give this section exactly one item titled "Nothing new from Boris this week"
with url null and summary "No new posts, talks or interviews found in the last 7 days."

**Built with Claude Code:** real projects people built with Claude Code: apps, tools, products, side businesses,
Show HN posts. Each summary says in plain words what it is, who it's for, and whether it earns money (and how much,
if the source says). Label "Made money" when there is revenue, sales or paying users; otherwise "Project".
Prefer things a non-coder could copy or learn from.

**News & features:** new Claude Code releases and features (from the GitHub releases feed: only real new features,
not bug fixes), Anthropic announcements about Claude Code, and genuinely useful workflow tips (skills, hooks,
subagents, MCP) that he could try this week.

Skip: "Claude vs GPT/Cursor" opinion pieces, outage or rate-limit complaints, prompt listicles, hype, and minor
release-note lines (bug fixes, small UI tweaks).
