import datetime
import hashlib
import json
import subprocess
import sys
import time
from xml.dom import minidom

# ================= 8 組帳號設定區 =================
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
        "username": "lungduyungjing_rinpoche",
        "title": "龍德嚴淨仁波切 (@lungduyungjing_rinpoche) - TikTok",
        "output": "lungduyungjing_rinpoche.xml",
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
    return f"https:{slash}{slash}" + "www." + f"tiktok.com{slash}@{username}"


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
    if not videos and result.stderr.strip():
        # 抓不到時把 yt-dlp 的錯誤印在執行記錄裡，方便查原因
        print(result.stderr.strip()[-500:])
    return videos


def extract_thumbnail(v):
    if v.get("thumbnail"):
        return v["thumbnail"]
    thumbs = v.get("thumbnails")
    if isinstance(thumbs, list) and thumbs:
        return thumbs[-1].get("url", "")
    return ""


def add_text_node(doc, parent, tag_name, text):
    el = doc.createElement(tag_name)
    el.appendChild(doc.createTextNode(str(text)))
    parent.appendChild(el)
    return el


def add_cdata_node(doc, parent, tag_name, text):
    safe_text = str(text).replace("]]>", "]] >")
    el = doc.createElement(tag_name)
    el.appendChild(doc.createCDATASection(safe_text))
    parent.appendChild(el)
    return el


def generate_rss(videos, account_info, tiktok_url):
    slash = chr(47)
    username = account_info["username"]

    doc = minidom.Document()

    rss = doc.createElement("rss")
    rss.setAttribute(
        "xmlns:dc", f"http:{slash}{slash}purl.org{slash}dc{slash}elements{slash}1.1{slash}"
    )
    rss.setAttribute(
        "xmlns:content",
        f"http:{slash}{slash}purl.org{slash}rss{slash}1.0{slash}modules{slash}content{slash}",
    )
    rss.setAttribute("xmlns:atom", f"http:{slash}{slash}www.w3.org{slash}2005{slash}Atom")
    rss.setAttribute("version", "2.0")
    rss.setAttribute(
        "xmlns:media", f"http:{slash}{slash}" + "search." + f"yahoo.com{slash}mrss{slash}"
    )
    doc.appendChild(rss)

    channel = doc.createElement("channel")
    rss.appendChild(channel)

    add_cdata_node(doc, channel, "title", f"@{username} | TikTok")
    add_cdata_node(doc, channel, "description", f"@{username} | TikTok")
    add_text_node(doc, channel, "link", tiktok_url)

    image = doc.createElement("image")
    channel.appendChild(image)
    logo_url = (
        f"https:{slash}{slash}"
        + "lf16-tiktok-web."
        + f"ttwstatic.com{slash}obj{slash}tiktok-web-common-sg{slash}mtact{slash}static{slash}images{slash}logo_144c91a.png"
    )
    add_text_node(doc, image, "url", logo_url)
    add_text_node(doc, image, "title", f"@{username} | TikTok")
    add_text_node(doc, image, "link", tiktok_url)

    add_text_node(doc, channel, "generator", "GitHub Actions TikTok RSS")
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime(
        "%a, %d %b %Y %H:%M:%S GMT"
    )
    add_text_node(doc, channel, "lastBuildDate", now_str)

    atom_link = doc.createElement("atom:link")
    self_url = (
        f"https:{slash}{slash}"
        + "raw."
        + f"githubusercontent.com{slash}chuang0429{slash}tiktok-rss{slash}main{slash}{account_info['output']}"
    )
    atom_link.setAttribute("href", self_url)
    atom_link.setAttribute("rel", "self")
    atom_link.setAttribute("type", "application/rss+xml")
    channel.appendChild(atom_link)

    add_cdata_node(doc, channel, "language", "en")

    for v in videos:
        video_id = v.get("id", "")
        video_url = v.get("url") or f"{tiktok_url}{slash}video{slash}{video_id}"
        full_text = (
            v.get("description") or v.get("title") or f"TikTok 貼文 {video_id}"
        )
        thumb_url = extract_thumbnail(v)
        timestamp = v.get("timestamp")

        item = doc.createElement("item")
        channel.appendChild(item)

        add_cdata_node(doc, item, "title", full_text)

        img_html = (
            f'<img src="{thumb_url}" style="width: 100%;" />'
            if thumb_url
            else ""
        )
        desc_html = f"<div>{img_html}<div>{full_text}</div></div>"
        add_cdata_node(doc, item, "description", desc_html)

        add_text_node(doc, item, "link", video_url)

        guid_hash = hashlib.md5(video_url.encode("utf-8")).hexdigest()
        guid_el = add_text_node(doc, item, "guid", guid_hash)
        guid_el.setAttribute("isPermaLink", "false")

        add_cdata_node(doc, item, "dc:creator", f"@{username}")

        if timestamp:
            dt = datetime.datetime.fromtimestamp(timestamp, tz=datetime.timezone.utc)
            add_text_node(
                doc, item, "pubDate", dt.strftime("%a, %d %b %Y %H:%M:%S GMT")
            )

        if thumb_url:
            media_el = doc.createElement("media:content")
            media_el.setAttribute("medium", "image")
            media_el.setAttribute("url", thumb_url)
            item.appendChild(media_el)

    xml_bytes = doc.toprettyxml(indent="  ", encoding="utf-8")
    with open(account_info["output"], "wb") as f:
        f.write(xml_bytes)


if __name__ == "__main__":
    success = 0
    for acc in ACCOUNTS:
        url = build_tiktok_url(acc["username"])
        video_list = fetch_videos(url, MAX_ITEMS)
        print(f"[{acc['username']}] 共抓取到 {len(video_list)} 筆貼文")
        if video_list:
            success += 1
            generate_rss(video_list, acc, url)
        else:
            print(f"[{acc['username']}] 本次未抓取到資料，保留既有檔案不覆蓋")
        time.sleep(4)

    # 全部帳號都抓不到時，讓這次執行顯示為失敗（紅色），GitHub 才會通知
    if success == 0:
        sys.exit("所有帳號都抓不到影片，請查看上面的錯誤訊息")
