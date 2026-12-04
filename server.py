import os, re
from urllib.parse import quote_plus
from bs4 import BeautifulSoup
from curl_cffi import requests as cffi
from mcp.server.fastmcp import FastMCP

COOKIE = os.getenv("UC_COOKIE", "")

mcp = FastMCP("unknowncheats", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))

def _get(url: str) -> str:
    headers = {}
    if COOKIE:
        headers["Cookie"] = COOKIE
    r = cffi.get(url, headers=headers, impersonate="chrome124", timeout=30)
    return r.text

@mcp.tool()
async def uc_search(query: str, limit: int = 15) -> str:
    """Search unknowncheats.me via Bing with Chrome TLS impersonation."""
    q = f"site:unknowncheats.me {query}"
    html = _get(f"https://www.bing.com/search?q={quote_plus(q)}&count={limit}")
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for a in soup.select("h2 a"):
        href = a.get("href", "")
        if "unknowncheats.me" in href:
            out.append(f"- {a.get_text(strip=True)}\n  {href}")
            if len(out) >= limit: break
    return "\n".join(out) if out else "no hits (bing likely served a bot page)"

@mcp.tool()
async def uc_fetch(url: str, max_posts: int = 10) -> str:
    """Fetch a UC thread or page with Chrome TLS impersonation."""
    if "unknowncheats.me" not in url:
        return "refuse: non-UC url"
    html = _get(url)
    if "Checking your browser" in html or "Verifying your browser" in html or "cf-browser-verification" in html:
        return "still blocked by cloudflare — cloud scraping of UC from datacenter IPs doesn't work reliably"
    soup = BeautifulSoup(html, "html.parser")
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
