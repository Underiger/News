import os
import feedparser
import requests

FEEDS = {
    "BBC World": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "CNN World": "http://rss.cnn.com/rss/edition_world.rss",
    "Fox News": "http://feeds.foxnews.com/foxnews/latest?format=xml",
}

TOP_N = 3


def fetch_news(source_name: str, url: str) -> list[dict]:
    feed = feedparser.parse(url)
    items = []
    for entry in feed.entries[:TOP_N]:
        title = entry.get("title", "（無標題）").strip()
        link = entry.get("link", "").strip()
        items.append({"title": title, "link": link})
    return items


def build_message(all_news: dict[str, list[dict]]) -> str:
    lines = ["📰 *今日全球新聞快報*\n"]
    for source, articles in all_news.items():
        lines.append(f"*🔹 {source}*")
        for i, article in enumerate(articles, 1):
            lines.append(f"{i}\\. [{escape_md(article['title'])}]({article['link']})")
        lines.append("")
    return "\n".join(lines).strip()


def escape_md(text: str) -> str:
    """Escape MarkdownV2 reserved characters (except inside link text brackets)."""
    reserved = r"\_*[]()~`>#+-=|{}.!"
    return "".join(f"\\{c}" if c in reserved else c for c in text)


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
    print("訊息已成功送出 ✅")


def main() -> None:
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if not bot_token or not chat_id:
        raise EnvironmentError(
            "缺少環境變數：請設定 TELEGRAM_BOT_TOKEN 與 TELEGRAM_CHAT_ID"
        )

    all_news: dict[str, list[dict]] = {}
    for source_name, url in FEEDS.items():
        print(f"正在抓取 {source_name}...")
        articles = fetch_news(source_name, url)
        all_news[source_name] = articles

    message = build_message(all_news)
    send_telegram(message, bot_token, chat_id)


if __name__ == "__main__":
    main()
