import datetime
import json
import subprocess
import time
import xml.etree.ElementTree as ET
from xml.dom import minidom

# ================= 7 組帳號設定區 =================
ACCOUNTS = [
    {
        "username": "gurulungdu",
        "title": "金剛心 (@gurulungdu) - TikTok",
        "output": "gurulungdu.xml",
    },
    {
        "username": "buddhismgys",
        "title": "龍德上師講法 (@buddhismgys) - TikTok",
        "output": "buddhismgys.xml",
    },
    {
        "username": "dabeifazang",
        "title": "觀音山 吉祥洲 (@dabeifazang) - TikTok",
        "output": "dabeifazang.xml",
    },
    {
        "username": "taragys",
        "title": "般若月-可以勇敢可以美麗 (@taragys) - TikTok",
        "output": "taragys.xml",
    },
    {
        "username": "lungdurinpoche",
        "title": "龍德上師 (@lungdurinpoche) - TikTok",
        "output": "lungdurinpoche.xml",
    },
    {
        "username": "dzogchengys",
        "title": "大圆满 (@dzogchengys) - TikTok",
        "output": "dzogchengys.xml",
    },
    {
        "username": "amitabhagys",
        "title": "佛王誓約 (@amitabhagys) - TikTok",
        "output": "amitabhagys.xml",
    },
]
MAX_ITEMS = 15  # 每個帳號保留最新幾部貼文
# =================================================


def build_tiktok_url(username):
    slash = chr(47)
    return f"https:{slash}{slash}www.tiktok.com{slash}@{username}"


def fetch_videos(url, limit):
    cmd = [
        "yt-dlp",
        "--flat-playlist",
        "--dump-json",
        "--playlist-end",
        str(limit),
        "--extractor-args",
        "tiktok:api_hostname=tiktokv.com",
        "--user-agent",
        (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            " (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
        url,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    videos = []
    for line in result.stdout.strip().splitlines():
        if line:
            try:
                videos.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return videos


def generate_rss(videos, account_info, tiktok_url):
    slash = chr(47)
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")

    ET.SubElement(channel, "title").text = account_info["title"]
    ET.SubElement(channel, "link").text = tiktok_url
    ET.SubElement(channel, "description").text = (
        f"{account_info['title']} 自動更新訂閱源"
    )
    ET.SubElement(channel, "lastBuildDate").text = datetime.datetime.now(
        datetime.timezone.utc
    ).strftime("%a, %d %b %Y %H:%M:%S +0000")

    for v in videos:
        video_id = v.get("id", "")
        video_url = v.get("url") or f"{tiktok_url}{slash}video{slash}{video_id}"
        full_text = (
            v.get("description") or v.get("title") or f"TikTok 貼文 {video_id}"
        )

        first_line = next(
            (line.strip() for line in full_text.splitlines() if line.strip()),
            full_text,
        )
        title = first_line[:80] + ("..." if len(first_line) > 80 else "")
        timestamp = v.get("timestamp")

        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = title
        ET.SubElement(item, "link").text = video_url
        ET.SubElement(item, "guid", isPermaLink="true").text = video_url
        formatted_desc = full_text.replace("\n", "<br>")
        ET.SubElement(item, "description").text = (
            f'<p>{formatted_desc}</p><p><a href="{video_url}">前往 TikTok'
            " 查看原文</a></p>"
        )

        if timestamp:
            dt = datetime.datetime.fromtimestamp(timestamp, tz=datetime.timezone.utc)
            ET.SubElement(item, "pubDate").text = dt.strftime(
                "%a, %d %b %Y %H:%M:%S +0000"
            )

    xml_str = minidom.parseString(ET.tostring(rss, encoding="utf-8")).toprettyxml(
        indent="  "
    )
    with open(account_info["output"], "w", encoding="utf-8") as f:
        f.write(xml_str)


if __name__ == "__main__":
    for acc in ACCOUNTS:
        url = build_tiktok_url(acc["username"])
        video_list = fetch_videos(url, MAX_ITEMS)
        print(f"[{acc['username']}] 共抓取到 {len(video_list)} 筆貼文")
        if video_list:
            generate_rss(video_list, acc, url)
        else:
            print(f"[{acc['username']}] 本次未抓取到資料，保留既有檔案不覆蓋")
        time.sleep(4)  # 每個帳號間隔 4 秒，降低連續請求被 TikTok 擋下的機率
