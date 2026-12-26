#!/usr/bin/env python3
"""Turn Instagram or Facebook Messenger messages (Meta JSON data download) into printable HTML. Offline, no dependencies.

  python3 instagram_to_html.py instagram-export.zip --list             # list conversations
  python3 instagram_to_html.py instagram-export.zip --with anna > chat.html
  python3 instagram_to_html.py part1.zip part2.zip --with anna > chat.html

Takes one or more .zip files, unzipped folders, or message_1.json files.
Then open the HTML file in a browser and use Print > Save as PDF.
"""
import argparse, base64, datetime, hashlib, html, json, os, re, sys, zipfile

IMAGES = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "gif": "gif", "webp": "webp"}
MEDIA = ("photos", "videos", "audio_files", "files", "gifs", "media")


def fix(s):
    """Meta writes UTF-8 bytes as if they were Latin-1 letters, so é becomes Ã©. Undo it."""
    if not isinstance(s, str):
        return ""
    if re.search("[\u00c0-\u00ff][\u0080-\u00bf]", s):
        try:
            return s.encode("latin-1").decode("utf-8")
        except UnicodeError:
            pass
    return s


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def open_sources(paths):
    """Return ({path inside export: function that reads it}, [(name, sha256)])."""
    files, sources = {}, []
    for p in paths:
        if os.path.isdir(p):
            for root, _, names in os.walk(p):
                for n in names:
                    full = os.path.join(root, n)
                    files[os.path.relpath(full, p).replace(os.sep, "/")] = lambda full=full: open(full, "rb").read()
        elif zipfile.is_zipfile(p):
            z = zipfile.ZipFile(p)
            for n in z.namelist():
                if not n.endswith("/"):
                    files[n] = lambda z=z, n=n: z.read(n)
            sources.append((os.path.basename(p), sha_file(p)))
        else:
            files[os.path.abspath(p).replace(os.sep, "/")] = lambda p=p: open(p, "rb").read()
            sources.append((os.path.basename(p), sha_file(p)))
    return files, sources


def load(files):
    threads, bad = {}, []
    names = [n for n in files if n.lower().endswith(".json") and "__MACOSX/" not in n and not n.split("/")[-1].startswith("._")]
    for n in sorted(names):
        numbered = re.search(r"(^|/)message_\d+\.json$", n)
        try:
            d = json.loads(files[n]().decode("utf-8-sig"))
        except ValueError:
            if numbered:
                bad.append(n)
            continue
        msgs = d.get("messages") if isinstance(d, dict) else None
        if not isinstance(msgs, list) or not msgs or not isinstance(msgs[0], dict) or not ("sender_name" in msgs[0] or "senderName" in msgs[0]):
            continue
        t = threads.setdefault(n.rpartition("/")[0] if numbered else n, {"title": "", "msgs": [], "files": []})
        people = [fix(p.get("name")) if isinstance(p, dict) else fix(p) for p in d.get("participants") or []]
        t["title"] = t["title"] or fix(d.get("title") or d.get("threadName")) or ", ".join(people) or n
        t["files"].append((n, hashlib.sha256(files[n]()).hexdigest()))
        # Meta lists newest first: reverse, so messages with the same time keep their order
        t["msgs"] += [m for m in reversed(msgs) if isinstance(m, dict)]
    skipped = 0
    for t in threads.values():
        ok = []
        for m in t["msgs"]:
            try:
                m["when"] = datetime.datetime.fromtimestamp(int(m.get("timestamp_ms") or m["timestamp"]) / 1000).astimezone()
                ok.append(m)
            except (KeyError, TypeError, ValueError, OverflowError, OSError):
                skipped += 1
        t["msgs"] = sorted(ok, key=lambda m: m["when"])
    return sorted((t for t in threads.values() if t["msgs"]), key=lambda t: t["msgs"][-1]["when"], reverse=True), skipped, bad


def body(m, find):
    e = html.escape
    lines = []
    if m.get("is_unsent") or m.get("isUnsent"):
        lines.append("[message unsent]")
    text = fix(m.get("content", m.get("text")))
    if text:
        lines.append(text)
    share = m.get("share") or {}
    for k in ("share_text", "link"):
        if share.get(k) and fix(share[k]) not in text:
            lines.append(fix(share[k]))
    out = e("\n".join(lines)).replace("\n", "<br>")
    media = [x for k in MEDIA for x in m.get(k) or []] + ([m["sticker"]] if m.get("sticker") else [])
    for x in media:
        uri = (x.get("uri") or x.get("url") or "") if isinstance(x, dict) else ""
        data, ext = find(uri), uri.rpartition(".")[2].lower()
        if data and ext in IMAGES:
            out += f"<img alt='' src='data:image/{IMAGES[ext]};base64,{base64.b64encode(data).decode()}'>"
        note = "" if data or uri.startswith("http") else ", file not in this export"
        out += f" <span class='f'>[attachment: {e(uri.split('/')[-1] or 'unnamed')}{note}]</span>"
    if m.get("reactions"):
        out += " <span class='f'>[" + e(", ".join(f"{fix(r.get('reaction'))} {fix(r.get('actor'))}" for r in m["reactions"])) + "]</span>"
    return out or "<span class='f'>[no text in the export]</span>"


def render(threads, sources, files):
    e = html.escape

    def find(uri):
        name = next((n for n in (uri, uri.lstrip("./")) if n in files), None)
        if not name and uri and not uri.startswith("http"):  # e.g. a single thread folder: match on the end of the path
            tail = "/".join(uri.split("/")[-2:])
            hits = [n for n in files if n == tail or n.endswith("/" + tail)]
            name = hits[0] if len(hits) == 1 else None
        return files[name]() if name else None

    yield ("<!doctype html><meta charset='utf-8'><title>Messages</title><style>body{font:14px/1.45 system-ui,sans-serif;"
           "max-width:800px;margin:2em auto}.m{margin:.4em 0;page-break-inside:avoid}.d{color:#666;font-size:12px}.n{font-weight:600}"
           "img{display:block;max-width:300px;max-height:360px;margin:.3em 0}.f{color:#666}code{word-break:break-all}</style>")
    for name, digest in sources:
        yield f"<p class='d'>Source file: {e(name)}<br>SHA-256: <code>{digest}</code></p>"
    for t in threads:
        yield f"<h2>{e(t['title'])}</h2>"
        if not sources:
            for name, digest in t["files"]:
                yield f"<p class='d'>{e(name)}<br>SHA-256: <code>{digest}</code></p>"
        for m in t["msgs"]:
            who = fix(m.get("sender_name") or m.get("senderName")) or "Unknown"
            yield f"<div class='m'><span class='d'>{m['when']:%Y-%m-%d %H:%M:%S %z}</span> <span class='n'>{e(who)}:</span> {body(m, find)}</div>"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", nargs="+")
    ap.add_argument("--list", action="store_true", help="list conversations and stop")
    ap.add_argument("--with", dest="person", metavar="TEXT", help="only conversations whose title contains TEXT")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    files, sources = open_sources(a.path)
    threads, skipped, bad = load(files)
    for n in bad:
        print(f"Could not read {n}: its messages are missing below", file=sys.stderr)
    if skipped:
        print(f"{skipped} message(s) left out: no readable date", file=sys.stderr)
    if not threads and any(re.search(r"(^|/)message_\d+\.html$", n) for n in files):
        sys.exit("This is the HTML version of the download. Ask Meta for it again and choose the JSON format.")
    if a.person:
        threads = [t for t in threads if a.person.lower() in t["title"].lower()]
    if not threads:
        sys.exit("No matching conversation found.")
    if a.list:
        for t in threads:
            print(f"{len(t['msgs']):6}  {t['msgs'][-1]['when']:%Y-%m-%d}  {t['title']}")
        return
    for line in render(threads, sources, files):
        print(line)


if __name__ == "__main__":
    main()
