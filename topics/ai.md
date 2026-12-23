+++
name = "AI"
keywords = ["artificial intelligence", "OpenAI", "Anthropic", "Google DeepMind", "Meta AI", "Nvidia", "LLM", "AI regulation"]
feeds = [
  "https://news.google.com/rss/search?q=artificial+intelligence+when:1d&hl=en-US&gl=US&ceid=US:en",
  "https://news.google.com/rss/search?q=OpenAI+OR+Anthropic+OR+%22Google+DeepMind%22+OR+Meta+AI+OR+Nvidia+when:1d&hl=en-US&gl=US&ceid=US:en",
  "https://techcrunch.com/category/artificial-intelligence/feed/",
  "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
  "https://www.bing.com/news/search?format=rss&setmkt=en-US&setlang=en&q=artificial+intelligence",
  "https://www.bing.com/news/search?format=rss&setmkt=en-US&setlang=en&q=OpenAI",
  "https://www.bing.com/news/search?format=rss&setmkt=en-US&setlang=en&q=Anthropic",
  "https://openai.com/news/rss.xml",
  "https://deepmind.google/blog/rss.xml",
  "https://simonwillison.net/atom/everything/",
  "https://www.bensbites.com/feed",
  "https://news.google.com/rss/search?q=%22Claude+Code%22+OR+ChatGPT+OR+Gemini+new+feature+OR+launches+when:1d&hl=en-US&gl=US&ceid=US:en",
  "https://news.google.com/rss/search?q=%22AI+training%22+OR+%22AI+evaluation%22+experts+Mercor+OR+%22Surge+AI%22+OR+%22Scale+AI%22+OR+Micro1+OR+Handshake+when:1d&hl=en-US&gl=US&ceid=US:en",
  "https://news.google.com/rss/search?q=regtech+OR+%22compliance+AI%22+OR+%22regulatory+AI%22+startup+when:1d&hl=en-US&gl=US&ceid=US:en",
  "https://news.google.com/rss/search?q=%22AI+Act%22+EU+when:1d&hl=en-US&gl=US&ceid=US:en",
]
exclude = ["stock to buy", "stocks", "price prediction", "sponsored", "Motley Fool"]
languages = ["en"]
sections = ["Try it", "Money / career", "Know it"]
labels = ["Models", "Policy", "Safety & law", "Chips & trade", "Money & deals", "Industry", "Research", "Automotive"]
max_items = 5
min_items = 0
more_items = 10
max_candidates = 60
deep_items = 3
+++
Three sections. Put each story in exactly one. A story that fits none of them is left out. Never pad a section:
if nothing real fits "Try it" or "Money / career" today, leave it empty. "Know it" usually has 3–5 stories.
Start every summary with one short "Why it matters:" sentence aimed at the reader below.

The reader: an automotive homologation/regulatory engineer in Germany who builds his own tools with Claude Code
(he doesn't code by hand), and wants to earn money and grow his career with AI.

**Try it:** new AI tools, features or releases he could actually use himself this week: Claude Code and Claude
features, ChatGPT/Gemini features, agents, no-code builders, useful apps for learning or productivity. Must be
available now (or a public beta), not an announcement for later.

**Money / career:** AI evaluation / AI training work for domain experts (Mercor, Surge, Scale, Micro1 and similar:
new projects, pay, demand for experts), regtech and compliance-AI startups (funding, launches, hiring), AI in
automotive engineering, type approval or compliance, and ways people earn with AI tools.

**Know it:** big picture he should be aware of: major model releases and capabilities, moves by the big labs and
big tech (OpenAI, Anthropic, Google, Meta, Microsoft, Nvidia, Apple, Amazon, Mistral, Chinese labs), funding and
M&A above ~$500M, regulation (EU AI Act first, then US and China), and AI in the automotive industry.

Skip: listicles, stock tips, opinion pieces without news, hype ("this changes everything"), minor product tweaks.
