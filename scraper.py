import sqlite3, sys, time, urllib.robotparser
from collections import deque
from urllib.parse import urljoin, urldefrag, urlparse
import requests
from bs4 import BeautifulSoup

DB = "scrapeai.db"
DELAY = 1.0                                   # seconds between requests (be polite)
HEADERS = {"User-Agent": "scrapeAI-student-project/0.1 (vummintalavishwa@gmail.com)"}
SKIP_EXT = (".pdf", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".zip", ".css", ".js", ".ico", ".xml")

# --- get the link and page limit from the user ---
start = sys.argv[1] if len(sys.argv) > 1 else input("Enter the URL to scrape: ").strip()
if not start.startswith("http"):
    start = "https://" + start
limit = input("Max pages to scrape [60]: ").strip()
max_pages = int(limit) if limit.isdigit() else 60

# --- work out which pages count as "inside" the section (same site, same folder) ---
p = urlparse(start)
folder = p.path if p.path.endswith("/") else p.path.rsplit("/", 1)[0] + "/"
prefix = f"{p.scheme}://{p.netloc}{folder}"
print("Crawling only pages under:", prefix)

# --- respect robots.txt (fetched with our own User-Agent) ---
rp = urllib.robotparser.RobotFileParser()
robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
try:
    rr = requests.get(robots_url, headers=HEADERS, timeout=15)
except requests.RequestException as e:
    sys.exit(f"Could not fetch robots.txt ({e}). Stopping to be safe.")
if rr.status_code == 200:
    rp.parse(rr.text.splitlines())            # use the site's real rules
elif rr.status_code == 404:
    rp.parse([])                              # no robots.txt means no restrictions
else:
    sys.exit(f"robots.txt returned {rr.status_code}. The site doesn't allow us in, so stopping.")

# --- database ---
con = sqlite3.connect(DB)
con.execute("""CREATE TABLE IF NOT EXISTS pages (
    url TEXT PRIMARY KEY, title TEXT, text TEXT, scraped_at TEXT)""")
con.execute("DELETE FROM pages")              # start fresh so different sites don't mix
con.commit()

# --- crawl ---
queue, seen, saved = deque([start]), {start}, 0
while queue and saved < max_pages:
    url = queue.popleft()
    if not rp.can_fetch(HEADERS["User-Agent"], url):
        print("blocked by robots.txt:", url)
        continue
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200 or "text/html" not in r.headers.get("Content-Type", ""):
            print("skipped (status", r.status_code, "):", url)
            continue
    except requests.RequestException as e:
        print("error:", url, e)
        continue

    soup = BeautifulSoup(r.text, "html.parser")
    main = soup.find("article") or soup.find("main") or soup.body
    for tag in main(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()                       # remove menus and boilerplate
    text = main.get_text("\n", strip=True)
    title = soup.title.get_text(strip=True) if soup.title else url

    if len(text) > 200:                       # skip nearly empty pages
        con.execute("INSERT OR REPLACE INTO pages VALUES (?,?,?,datetime('now'))",
                    (url, title, text))
        con.commit()
        saved += 1
        print(f"[{saved}] {title[:60]}  ({len(text)} chars)")

    for a in main.find_all("a", href=True):   # only links inside the article body
        link = urldefrag(urljoin(url, a["href"]))[0]
        if (link.startswith(prefix) and link not in seen
                and ":" not in link[len(prefix):]    # skip File:, Category:, Help:, Talk: pages
                and not link.lower().endswith(SKIP_EXT)):
            seen.add(link)
            queue.append(link)
    time.sleep(DELAY)

print("done:", saved, "pages saved to", DB)