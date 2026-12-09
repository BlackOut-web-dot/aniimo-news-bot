
import json
import os
import re
import urllib.request
from html import unescape

WEBHOOK_URL = os.environ["DISCORD_WEBHOOK_URL"]
APP_ID = "4126040"
STATE_FILE = "seen_news.json"


def clean_html(text):
    text = re.sub(r"<[^>]+>", "", text or "")
    return unescape(text).strip()


def get_news():
    url = (
        "https://api.steampowered.com/"
        f"ISteamNews/GetNewsForApp/v2/"
        f"?appid={APP_ID}&count=10&maxlength=3000"
    )

    with urllib.request.urlopen(url, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    return data["appnews"]["newsitems"]


def load_seen():
    if not os.path.exists(STATE_FILE):
        return None

    with open(STATE_FILE, "r", encoding="utf-8") as file:
        return set(json.load(file))


def save_seen(seen):
    with open(STATE_FILE, "w", encoding="utf-8") as file:
        json.dump(sorted(seen), file, indent=2)


def send_news(item):
    title = clean_html(item.get("title", "Aniimo News"))
    description = clean_html(item.get("contents", ""))

    if len(description) > 3500:
        description = description[:3500] + "..."

    embed = {
        "title": title[:256],
        "url": item.get("url"),
        "description": description or "Neue Aniimo-Ankündigung!",
        "color": 5793266,
        "footer": {"text": "Aniimo News Bot"},
    }

    payload = json.dumps({
        "username": "Aniimo News Bot",
        "embeds": [embed]
    }).encode("utf-8")

    request = urllib.request.Request(
        WEBHOOK_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        response.read()


def main():
    news = get_news()

    if not news:
        print("Keine News gefunden.")
        return

    seen = load_seen()

    if seen is None:
        save_seen({str(item["gid"]) for item in news})
        print("Erster Start: Aktuelle News wurden gespeichert.")
        return

    new_items = [
        item for item in reversed(news)
        if str(item["gid"]) not in seen
    ]

    for item in new_items:
        send_news(item)
        seen.add(str(item["gid"]))
        print("Veröffentlicht:", item.get("title"))

    save_seen(seen)
    print("Bot-Durchlauf abgeschlossen.")


if __name__ == "__main__":
    main()
