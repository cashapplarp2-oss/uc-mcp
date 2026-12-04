import os
import re
import httpx
from urllib.parse import unquote
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

mcp = FastMCP(
    "unknowncheats",
    host="0.0.0.0",
    port=int(os.getenv("PORT", "8000")),
)


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"},
        timeout=30.0,
        follow_redirects=True,
    )


@mcp.tool()
async def uc_search(query: str, limit: int = 15) -> str:
    """Search unknowncheats.me via DuckDuckGo HTML. Returns title + url lines."""
    q = f"site:unknowncheats.me {query}"
    async with _client() as c:
        r = await c.post("https://html.duckduckgo.com/html/", data={"q": q})
    soup = BeautifulSoup(r.text, "html.parser")
    out = []
    for a in soup.select("a.result__a")[:limit]:
        href = a.get("href", "")
        m = re.search(r"uddg=([^&]+)", href)
        real = unquote(m.group(1)) if m else href
        if "unknowncheats.me" in real:
            out.append(f"- {a.get_text(strip=True)}\n  {real}")
    return "\n".join(out) if out else "no hits"


@mcp.tool()
async def uc_fetch(url: str, max_posts: int = 10) -> str:
    """Fetch a UC thread or page. Returns cleaned post text."""
    if "unknowncheats.me" not in url:
        return "refuse: non-UC url"
    async with _client() as c:
        r = await c.get(url)
    soup = BeautifulSoup(r.text, "html.parser")
    title_el = soup.select_one("title")
    title = title_el.get_text(strip=True) if title_el else url

    blocks = soup.select("div.post_body, blockquote.postcontent, div.postcontent")
    posts = []
    for i, blk in enumerate(blocks):
        if i >= max_posts:
            break
        for tag in blk.select("script, style"):
            tag.decompose()
        txt = re.sub(r"\n{3,}", "\n\n", blk.get_text("\n", strip=True))
        if txt:
            posts.append(f"--- post {i + 1} ---\n{txt}")

    body = "\n\n".join(posts) or re.sub(
        r"\n{3,}", "\n\n", soup.get_text("\n", strip=True)
    )[:8000]
    return f"# {title}\n{url}\n\n{body}"


if __name__ == "__main__":
    mcp.run(transport="sse")
