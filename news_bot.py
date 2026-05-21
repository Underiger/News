import os
import time
import feedparser
import requests

FEEDS = {
    "BBC": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "CNN": "http://rss.cnn.com/rss/edition_world.rss",
    "Fox": "http://feeds.foxnews.com/foxnews/latest?format=xml",
}

TOP_N = 10
MAX_MSG_LEN = 4000  # Telegram 上限 4096，保留緩衝


def fetch_news(source_name: str, url: str) -> list[dict]:
    feed = feedparser.parse(url)
    items = []
    for entry in feed.entries[:TOP_N]:
        title = entry.get("title", "").strip()
        link = entry.get("link", "").strip()
        published = entry.get("published_parsed")  # time.struct_time or None
        if title and link:
            items.append({
                "source": source_name,
                "title": title,
                "link": link,
                "published": published,
            })
    return items


def merge_and_sort(all_articles: list[dict]) -> list[dict]:
    seen = set()
    unique = []
    for article in all_articles:
        key = article["title"].lower().strip()
        if key not in seen:
            seen.add(key)
            unique.append(article)

    # 無發布時間的排到最後
    unique.sort(
        key=lambda x: x["published"] if x["published"] else time.gmtime(0),
        reverse=True,
    )
    return unique


def escape_md(text: str) -> str:
    reserved = r"\_*[]()~`>#+-=|{}.!"
    return "".join(f"\\{c}" if c in reserved else c for c in text)


def build_messages(articles: list[dict]) -> list[str]:
    header = "📰 *今日全球新聞快報*\n\n"
    lines = [
        f"\\[{escape_md(a['source'])}\\] [{escape_md(a['title'])}]({a['link']})"
        for a in articles
    ]

    messages = []
    current = header
    for line in lines:
        candidate = current + line + "\n"
        if len(candidate) > MAX_MSG_LEN:
            messages.append(current.rstrip())
            current = line + "\n"
        else:
            current = candidate
    if current.strip():
        messages.append(current.rstrip())

    return messages


def send_telegram(message: str, bot_token: str, chat_id: str) -> None:
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "MarkdownV2",
        "disable_web_page_preview": True,
    }
    response = requests.post(url, json=payload, timeout=15)
    response.raise_for_status()


def main() -> None:
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if not bot_token or not chat_id:
        raise EnvironmentError(
            "缺少環境變數：請設定 TELEGRAM_BOT_TOKEN 與 TELEGRAM_CHAT_ID"
        )

    all_articles: list[dict] = []
    for source_name, url in FEEDS.items():
        print(f"正在抓取 {source_name}...")
        all_articles.extend(fetch_news(source_name, url))

    articles = merge_and_sort(all_articles)
    print(f"去重後共 {len(articles)} 則新聞")

    messages = build_messages(articles)
    for i, msg in enumerate(messages, 1):
        print(f"發送第 {i}/{len(messages)} 則訊息...")
        send_telegram(msg, bot_token, chat_id)

    print(f"完成 ✅ 共發送 {len(messages)} 則 Telegram 訊息")


if __name__ == "__main__":
    main()
