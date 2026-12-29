import datetime
import json
import subprocess
import xml.etree.ElementTree as ET
from xml.dom import minidom

# ================= 設定區 =================
USERNAME = "taragys"
TIKTOK_URL = "https:" + chr(47) + chr(47) + "tiktok.com" + chr(47) + "@" + USERNAME
FEED_TITLE = "般若月-可以勇敢可以美麗 (@taragys) - TikTok"
OUTPUT_FILE = "feed.xml"
MAX_ITEMS = 15
# ==========================================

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
    if result.stderr:
        print("yt-dlp 訊息:", result.stderr)

    videos = []
    for line in result.stdout.strip().splitlines():
        if line:
            try:
                videos.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return videos

def generate_rss(videos):
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")

    ET.SubElement(channel, "title").text = FEED_TITLE
    ET.SubElement(channel, "link").text = TIKTOK_URL
    ET.SubElement(channel, "description").text = (
        "般若月-可以勇敢可以美麗 (@taragys) TikTok 自動更新訂閱源"
    )
    ET.SubElement(channel, "lastBuildDate").text = datetime.datetime.now(
        datetime.timezone.utc
    ).strftime("%a, %d %b %Y %H:%M:%S +0000")

    for v in videos:
        video_id = v.get("id", "")
        video_url = v.get("url") or (TIKTOK_URL + "/video/" + str(video_id))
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
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(xml_str)

if __name__ == "__main__":
    video_list = fetch_videos(TIKTOK_URL, MAX_ITEMS)
    print(f"共抓取到 {len(video_list)} 筆貼文")
    generate_rss(video_list)
