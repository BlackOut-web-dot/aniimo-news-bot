
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from html import unescape

WEBHOOK_URL = os.environ["DISCORD_WEBHOOK_URL"]
APP_ID = "4126040"
YOUTUBE_CHANNEL = "UC2YdJw53sP73T-lffzrqTZA"
STATE_FILE = "seen_news.json"

HEADERS = {
    "User-Agent": "AniimoNewsBot/1.0"
}


def fetch(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def clean(text):
    text = re.sub(r"<[^>]+>", "", text or "")
    return unescape(text).strip()


def get_steam_news():
    url = (
        "https://api.steampowered.com/"
        "ISteamNews/GetNewsForApp/v2/"
        f"?appid={APP_ID}&count=20&maxlength=3000"
    )

    data = json.loads(fetch(url).decode("utf-8"))
    results = []

    for item in data["appnews"]["newsitems"]:
        results.append({
            "id": "steam_" + str(item["gid"]),
            "title": item.get("title", "Aniimo News"),
            "description": clean(item.get("contents", "")),
            "url": item.get("url", ""),
            "source": "Aniimo auf Steam"
        })

    return results


def get_youtube_news():
    url = (
        "https://www.youtube.com/feeds/videos.xml"
        f"?channel_id={YOUTUBE_CHANNEL}"
    )

    root = ET.fromstring(fetch(url))
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015"
    }

    results = []

    for entry in root.findall("atom:entry", ns):
        video_id = entry.findtext("yt:videoId", namespaces=ns)
        title = entry.findtext("atom:title", namespaces=ns)
        link = entry.find("atom:link", ns)

        if not video_id or link is None:
            continue

        results.append({
            "id": "youtube_" + video_id,
            "title": title or "Aniimo Video",
            "description": "Neues Video auf dem offiziellen Aniimo-YouTube-Kanal.",
            "url": link.attrib.get("href", ""),
            "source": "Offizieller Aniimo YouTube-Kanal"
        })

    return results


def load_seen():
    if not os.path.exists(STATE_FILE):
        return None

    with open(STATE_FILE, "r", encoding="utf-8") as file:
        return set(json.load(file))


def save_seen(seen):
    with open(STATE_FILE, "w", encoding="utf-8") as file:
        json.dump(sorted(seen), file, indent=2)


def send_news(item):
    description = item["description"] or "Neue Aniimo-Ankündigung!"

    if len(description) > 3500:
        description = description[:3500] + "..."

    embed = {
        "title": item["title"][:256],
        "url": item["url"],
        "description": description,
        "color": 5793266,
        "footer": {"text": item["source"] + " • Aniimo News Bot"}
    }

    payload = json.dumps({
        "username": "Aniimo News Bot",
        "embeds": [embed]
    }).encode("utf-8")

    request = urllib.request.Request(
        WEBHOOK_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        response.read()


def main():
    all_news = []

    for name, function in [
        ("Steam", get_steam_news),
        ("YouTube", get_youtube_news)
    ]:
        try:
            news = function()
            all_news.extend(news)
            print(f"{name}: {len(news)} Meldungen gefunden.")
        except Exception as error:
            print(f"{name}-Fehler: {error}")

    if not all_news:
        print("Keine Quellen erreichbar.")
        return

    seen = load_seen()

    if seen is None:
        save_seen({item["id"] for item in all_news})
        print("Erster Start: Nachrichtenbestand gespeichert.")
        return

    new_items = [
        item for item in reversed(all_news)
        if item["id"] not in seen
    ]

    for item in new_items:
        send_news(item)
        seen.add(item["id"])
        print("Veröffentlicht:", item["title"])

    save_seen(seen)
    print("Bot-Durchlauf abgeschlossen.")


if __name__ == "__main__":
    main()
