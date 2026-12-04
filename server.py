import os, re, httpx
from urllib.parse import quote_plus
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36")
COOKIE = os.getenv("UC_COOKIE", "")

mcp = FastMCP("unknowncheats", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))

def _client() -> httpx.AsyncClient:
    headers = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"}
    if COOKIE:
        headers["Cookie"] = COOKIE
    return httpx.AsyncClient(headers=headers, timeout=30.0, follow_redirects=True)

@mcp.tool()
async def uc_search(query: str, limit: int = 15) -> str:
    """Search unknowncheats.me via Bing. Returns title + url lines."""
    q = f"site:unknowncheats.me {query}"
    url = f"https://www.bing.com/search?q={quote_plus(q)}&count={limit}"
    async with _client() as c:
        r = await c.get(url)
    soup = BeautifulSoup(r.text, "html.parser")
    out = []
    for li in soup.select("li.b_algo")[:limit]:
        a = li.select_one("h2 a")
        if not a: continue
        href = a.get("href", "")
        if "unknowncheats.me" in href:
            out.append(f"- {a.get_text(strip=True)}\n  {href}")
    return "\n".join(out) if out else "no hits"

@mcp.tool()
async def uc_fetch(url: str, max_posts: int = 10) -> str:
    """Fetch a UC thread or page. Returns cleaned text."""
    if "unknowncheats.me" not in url:
        return "refuse: non-UC url"
    async with _client() as c:
        r = await c.get(url)
    if "Checking your browser" in r.text or "Verifying your browser" in r.text:
        return "blocked by UC anti-bot — refresh UC_COOKIE env var with a fresh cf_clearance"
    soup = BeautifulSoup(r.text, "html.parser")
    title_el = soup.select_one("title")
    title = title_el.get_text(strip=True) if title_el else url
    blocks = soup.select("div.post_body, blockquote.postcontent, div.postcontent")
    posts = []
    for i, blk in enumerate(blocks):
        if i >= max_posts: break
        for tag in blk.select("script, style"): tag.decompose()
        txt = re.sub(r"\n{3,}", "\n\n", blk.get_text("\n", strip=True))
        if txt: posts.append(f"--- post {i+1} ---\n{txt}")
    body = "\n\n".join(posts) or re.sub(r"\n{3,}", "\n\n", soup.get_text("\n", strip=True))[:8000]
    return f"# {title}\n{url}\n\n{body}"

if __name__ == "__main__":
    mcp.run(transport="sse")
