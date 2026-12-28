
import json
import re
import urllib.request
from html.parser import HTMLParser
from datetime import datetime, timezone, timedelta
from urllib.parse import urljoin, urlparse

JST = timezone(timedelta(hours=9))

SOURCES = [
    {
        "region": "中札内村",
        "url": "https://www.vill.nakasatsunai.hokkaido.jp/"
    },
    {
        "region": "十勝",
        "url": "https://www.tokachi.pref.hokkaido.lg.jp/"
    },
    {
        "region": "北海道",
        "url": "https://www.pref.hokkaido.lg.jp/"
    },
    {
        "region": "国",
        "url": "https://www.maff.go.jp/"
    }
]

KEYWORDS = [
    "補助金", "助成金", "支援事業", "交付金",
    "農業機械", "農業施設", "ハウス", "農地",
    "新規就農", "経営改善", "後継者", "スマート農業",
    "畜産", "酪農", "園芸", "畑作", "肥料",
    "資材", "災害復旧", "募集", "公募"
]

class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            values = dict(attrs)
            href = values.get("href", "")
            self.current_href = href
        else:
            self.current_href = ""

    def handle_data(self, data):
        if getattr(self, "current_href", ""):
            text = data.strip()
            if text:
                self.links.append((self.current_href, text))

def collect():
    candidates = []
    checked = datetime.now(JST).strftime("%Y-%m-%d")
    seen = set()

    for source in SOURCES:
        try:
            request = urllib.request.Request(
                source["url"],
                headers={"User-Agent": "AgricultureSubsidyInfoChecker/1.0"}
            )
            with urllib.request.urlopen(request, timeout=20) as response:
                html = response.read().decode(
                    response.headers.get_content_charset() or "utf-8",
                    errors="replace"
                )

            parser = LinkParser()
            parser.feed(html)

            base_domain = urlparse(source["url"]).netloc

            for href, title in parser.links:
                url = urljoin(source["url"], href)
                parsed = urlparse(url)

                if parsed.scheme not in ("http", "https"):
                    continue
                if parsed.netloc != base_domain:
                    continue

                combined = (title + " " + url).lower()
                if not any(word.lower() in combined for word in KEYWORDS):
                    continue
                if url in seen:
                    continue

                seen.add(url)
                candidates.append({
                    "title": re.sub(r"\s+", " ", title).strip(),
                    "region": source["region"],
                    "url": url,
                    "target": "要確認",
                    "support": "要確認",
                    "period": "要確認",
                    "status": "未確認・候補",
                    "checked_date": checked,
                    "source": "公式サイト"
                })

        except Exception as error:
            print("確認できませんでした:", source["region"], str(error))

    with open("candidates.json", "w", encoding="utf-8") as file:
        json.dump(candidates, file, ensure_ascii=False, indent=2)

    print("確認日:", checked)
    print("収集候補:", len(candidates))

if __name__ == "__main__":
    collect()
