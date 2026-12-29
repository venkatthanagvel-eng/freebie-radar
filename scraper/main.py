from datetime import datetime, timezone
import hashlib
import json
import os
import feedparser
import httpx

SOURCES = [
    {"name": "Reddit r/freebies", "url": "https://www.reddit.com/r/freebies/.rss"},
    {"name": "Reddit r/freebies4free", "url": "https://www.reddit.com/r/freebies4free/.rss"},
]

CATEGORIES = {
    "Food & Drink": ["coffee", "snack", "tea", "drink", "chocolate", "food", "grocery"],
    "Beauty & Care": ["skincare", "shampoo", "perfume", "makeup", "lotion", "lip", "serum"],
    "Household": ["detergent", "sample", "freebie", "cleaning", "pet", "laundry"],
    "Digital": ["ebook", "course", "software", "game", "steam", "pdf", "app"],
}


def categorize(title: str) -> str:
    text = title.lower()
    for category, keywords in CATEGORIES.items():
        if any(kw in text for kw in keywords):
            return category
    return "General"


def verify_url(client: httpx.Client, url: str) -> bool:
    if not url.startswith(("http://", "https://")):
        return False
    try:
        resp = client.head(url, follow_redirects=True, timeout=6.0)
        return resp.status_code < 400
    except httpx.RequestError:
        return False


def main():
    os.makedirs("data", exist_ok=True)
    existing = []
    if os.path.exists("data/offers.json"):
        try:
            with open("data/offers.json", "r", encoding="utf-8") as f:
                existing = json.load(f)
        except json.JSONDecodeError:
            existing = []

    offers = []
    seen_ids = set()

    with httpx.Client(headers={"User-Agent": "FreebieRadarBot/1.0"}) as client:
        for src in SOURCES:
            try:
                resp = client.get(src["url"], timeout=10.0)
                feed = feedparser.parse(resp.text)
            except Exception:
                continue

            for entry in feed.entries[:20]:
                link = entry.get("link", "")
                if not link:
                    continue
                uid = hashlib.md5(link.encode()).hexdigest()[:12]
                if uid in seen_ids or not verify_url(client, link):
                    continue

                seen_ids.add(uid)
                title = entry.get("title", "Untitled Offer").strip()
                offers.append({
                    "id": uid,
                    "title": title,
                    "url": link,
                    "source": src["name"],
                    "category": categorize(title),
                    "type": "Giveaway" if "giveaway" in title.lower() else "Free Sample",
                    "verified_at": datetime.now(timezone.utc).isoformat(),
                })

    final_offers = offers if offers else existing
    with open("data/offers.json", "w", encoding="utf-8") as f:
        json.dump(final_offers, f, indent=2)

    print(f"Saved {len(final_offers)} offers.")


if __name__ == "__main__":
    main()
