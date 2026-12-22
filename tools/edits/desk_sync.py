"""Compare Skuffed review, Skuffed posts and what is really on YouTube, so the desk never drifts.

    python desk_sync.py QUEUE.json VERDICTS.jsonl POSTS.jsonl [OPS.json]

VERDICTS and POSTS are the pages' database collections saved one document per line (db_list with as_file).
Prints what is live but not marked, approved but not on the desk, past due, and still waiting for a remake.
OPS.json gets the database writes that mark live videos as posted, with their real link and time.
Reads the channel's public feed (the newest 15 videos); it uploads and changes nothing itself.
"""
import datetime as dt
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=UCoWi6G-7cXsr8lKyD6Gd1wQ"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
CT = ZoneInfo("America/Chicago")


def docs(path):
    out = {}
    for line in open(path, encoding="utf-8"):
        if "{" in line:
            d = json.loads(line[line.index("{"):])
            out[d["id"]] = d
    return out


def key(title):  # titles match even if an emoji, a tag or the punctuation was changed
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"#\w+", "", title.lower())).strip()


def live():
    root = ET.fromstring(urllib.request.urlopen(FEED, timeout=20).read())
    for e in root.findall("a:entry", NS):
        t = dt.datetime.fromisoformat(e.find("a:published", NS).text).astimezone(CT)
        yield key(e.find("a:title", NS).text), dict(link="https://www.youtube.com/watch?v=" + e.find("yt:videoId", NS).text,
                                                    when=t.strftime("%Y-%m-%dT%H:%M"))


def base(vid):  # 1_deepest_fear_v2 -> ("1_deepest_fear", 2)
    m = re.match(r"(.*)_v(\d+)$", vid)
    return (m[1], int(m[2])) if m else (vid, 0)


def main():
    queue = {q["id"]: q for q in json.load(open(sys.argv[1], encoding="utf-8"))}
    verdicts, posts, yt = docs(sys.argv[2]), docs(sys.argv[3]), dict(live())
    ops, now = [], dt.datetime.now(CT).strftime("%Y-%m-%dT%H:%M")
    print("LIVE ON YOUTUBE, NOT MARKED POSTED")
    for i, d in posts.items():
        p, v = d["data"], yt.get(key(d["data"]["yt"]["title"]))
        if v and p["status"] != "posted":
            print("  ", i, p["status"], "->", v["when"], v["link"])
            ops.append(dict(op="update", path=f"posts/{i}", ifVersion=d["version"],
                            data=dict(status="posted", selected=False, statusNote="", **v)))
        elif not v and p["status"] not in ("posted", "held") and p.get("when", "") < now:
            print("   PAST DUE, not in the newest 15:", i, p["status"], p.get("when"))
    print("APPROVED, NOT ON THE DESK")
    newest = {}
    for i in list(verdicts) + list(posts):
        b, n = base(i)
        newest[b] = max(n, newest.get(b, 0))
    for i, d in verdicts.items():
        b, n = base(i)
        if d["data"]["verdict"] == "approve" and i not in posts and not i.startswith("template_") and n == newest[b]:
            t = queue.get(i, d["data"])["title"]
            print("  ", i, "(already live)" if key(t) in yt else "", "|", t)
    print("WAITING FOR A REMAKE")
    for i, d in verdicts.items():
        b, n = base(i)
        if d["data"]["verdict"] == "remake" and n == newest[b]:
            print("  ", i, "|", d["data"].get("note", "")[:120])
    if len(sys.argv) > 4:
        json.dump(ops, open(sys.argv[4], "w"), indent=1)


if __name__ == "__main__":
    main()
