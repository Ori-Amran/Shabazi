# מושך מיוטיוב את הסרטונים, השידורים החוזרים וכל הפליליסטים של הערוץ ושומר ל-data.json
# ללא מפתח API וללא מגבלת כניסות. רץ אוטומטית ב-GitHub Actions.
import json, os, subprocess, sys

CH = "https://www.youtube.com/@shabazi"
OUT = "data.json"
BAD = ("[Private video]", "[Deleted video]")


def ytdlp(url, n=80):
    r = subprocess.run(
        ["yt-dlp", "--flat-playlist", "-J", "--playlist-end", str(n),
         "--sleep-requests", "1", "--no-warnings", url],
        capture_output=True, text=True)
    if r.returncode != 0:
        print("FAIL", url, r.stderr[-300:], file=sys.stderr)
        return None
    return json.loads(r.stdout)


def videos(j):
    if not j:
        return None
    return [{"id": e["id"], "title": e.get("title") or ""}
            for e in j.get("entries", [])
            if e and len(e.get("id", "")) == 11 and e.get("title") not in BAD]


old = {}
if os.path.exists(OUT):
    try:
        old = json.load(open(OUT, encoding="utf-8"))
    except Exception:
        pass

new = {"videos": videos(ytdlp(CH + "/videos")),
       "streams": videos(ytdlp(CH + "/streams")),
       "playlists": None}

tab = ytdlp(CH + "/playlists")
if tab:
    pls = []
    for e in tab.get("entries", []):
        if not e or not e.get("id", "").startswith(("PL", "OL", "FL")):
            continue
        items = videos(ytdlp("https://www.youtube.com/playlist?list=" + e["id"]))
        if items:
            pls.append({"id": e["id"], "title": e.get("title") or "", "items": items})
    new["playlists"] = pls

# אם משיכה נכשלה, שומרים את הנתונים הקודמים
data = {k: (new[k] if new[k] is not None else old.get(k, [])) for k in new}
if not any(data.values()):
    sys.exit("nothing fetched, keeping old data")

prev = {k: old.get(k) for k in data}
if data != prev:
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("updated", {k: len(v) for k, v in data.items()})
else:
    print("no changes")
