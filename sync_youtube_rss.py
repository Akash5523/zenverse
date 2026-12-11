import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

CHANNEL_ID = "UChVTPkDu6nZAZ0kGZS0CRYw"  # Replace with your UC... YouTube Channel ID
SITE_URL = "https://akash5523.github.io/zenverse"  # e.g. https://zenverse.pages.dev

RSS_URL = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}

GAMING_KEYWORDS = ("cod", "codm", "call of duty", "sniper", "gameplay", "gaming", "battleground", "fart together", "fps")
TRAVEL_KEYWORDS = ("travel", "trip", "mountain", "hills", "wildlife", "bird", "stork", "pelican", "jaipur", "varanasi", "gurgaon")


def classify_video(title: str, link: str):
    lower_title = title.lower()
    is_short = "/shorts/" in link or bool(re.search(r"(^|\s)#shorts?\b", lower_title))
    vtype = "short" if is_short else "video"

    if any(k in lower_title for k in GAMING_KEYWORDS):
        category = "gaming"
    elif any(k in lower_title for k in TRAVEL_KEYWORDS):
        category = "travel"
    else:
        category = "gaming"

    return vtype, category


def fetch_feed():
    req = urllib.request.Request(RSS_URL, headers={"User-Agent": "ZENVERSE-RSS-Sync/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        xml_data = resp.read()

    root = ET.fromstring(xml_data)
    videos = []

    for entry in root.findall("atom:entry", NS):
        vid_el = entry.find("yt:videoId", NS)
        title_el = entry.find("atom:title", NS)
        published_el = entry.find("atom:published", NS)
        link_el = entry.find("atom:link", NS)
        desc_el = entry.find("media:group/media:description", NS)

        if vid_el is None or not vid_el.text:
            continue

        vid_id = vid_el.text.strip()
        title = (title_el.text or "").strip()
        link = link_el.attrib.get("href", f"https://www.youtube.com/watch?v={vid_id}") if link_el is not None else f"https://www.youtube.com/watch?v={vid_id}"
        published = (published_el.text or "")[:10] or datetime.now(timezone.utc).strftime("%Y-%m-%d")

        raw_desc = (desc_el.text or "").strip() if desc_el is not None else ""
        first_line = next((line.strip() for line in raw_desc.splitlines() if line.strip()), "")
        desc = re.sub(r"\s+", " ", first_line)[:160] or f"Watch {title} on ZENVERSE (@the_zentraveler)."

        vtype, category = classify_video(title, link)
        videos.append({
            "id": vid_id,
            "type": vtype,
            "category": category,
            "title": title,
            "desc": desc,
            "date": published,
        })

    return videos


def main():
    videos = fetch_feed()
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    payload = {
        "updated_at": now_utc,
        "videos": videos,
    }
    with open("videos.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{SITE_URL}/</loc>
    <lastmod>{today}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>
"""
    with open("sitemap.xml", "w", encoding="utf-8") as f:
        f.write(sitemap)

    print(f"Synced {len(videos)} videos at {now_utc}")


if __name__ == "__main__":
    main()