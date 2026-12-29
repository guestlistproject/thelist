"""Събира събития от източниците в sources.json в events.json.
Типове: "jsonld" (schema.org Event в страницата и в линковете от нея), "ics" (iCal фийд)."""
import json, re, time, datetime as dt
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup
from icalendar import Calendar

ROOT = Path(__file__).resolve().parent
TZ = ZoneInfo("Europe/Sofia")
UA = {"User-Agent": "TheListBot/1.0"}
robots = {}

def get(url):
    host = "{0.scheme}://{0.netloc}".format(urlparse(url))
    if host not in robots:
        rp = RobotFileParser()
        r = requests.get(host + "/robots.txt", headers=UA, timeout=20)
        rp.parse(r.text.splitlines() if r.ok else [])
        robots[host] = rp
    if not robots[host].can_fetch(UA["User-Agent"], url):
        raise RuntimeError("забранено от robots.txt")
    time.sleep(1)
    r = requests.get(url, headers=UA, timeout=20)
    r.raise_for_status()
    return r.content

def walk(x):
    if isinstance(x, dict):
        yield x
        x = list(x.values())
    if isinstance(x, list):
        for v in x:
            yield from walk(v)

def when(value):
    value = str(value)
    if len(value) <= 10:
        return dt.date.fromisoformat(value).isoformat(), ""
    d = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if d.tzinfo:
        d = d.astimezone(TZ)
    return d.date().isoformat(), d.strftime("%H:%M")

def jsonld(soup, page):
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except ValueError:
            continue
        for n in walk(data):
            if not str(n.get("@type", "")).endswith(("Event", "Festival")) or not n.get("startDate"):
                continue
            try:
                date, clock = when(n["startDate"])
                end = when(n["endDate"])[0] if n.get("endDate") else ""
            except ValueError:
                continue
            loc = n.get("location") or {}
            loc = loc[0] if isinstance(loc, list) else loc
            offer = n.get("offers") or {}
            offer = offer[0] if isinstance(offer, list) else offer
            price = offer.get("price") or offer.get("lowPrice")
            yield {"title": str(n.get("name", "")).strip(), "date": date, "end": end, "time": clock,
                   "venue": loc.get("name", "") if isinstance(loc, dict) else str(loc),
                   "price": f"{price} {offer.get('priceCurrency', '')}".strip() if price else "",
                   "url": urljoin(page, str(n.get("url") or page)),
                   "where": json.dumps(loc, ensure_ascii=False)}

def from_jsonld(url):
    soup = BeautifulSoup(get(url), "html.parser")
    yield from jsonld(soup, url)
    links = {urljoin(url, a["href"]).split("#")[0] for a in soup.find_all("a", href=True)}
    links = sorted(l for l in links if urlparse(l).netloc == urlparse(url).netloc and re.search(r"event|sabit|calendar", l, re.I))
    for link in links[:100]:
        try:
            yield from jsonld(BeautifulSoup(get(link), "html.parser"), link)
        except Exception as e:
            print("  пропуснато", link, e)

def from_ics(url):
    for v in Calendar.from_ical(get(url)).walk("VEVENT"):
        start = v.decoded("dtstart")
        date, clock = when(start.isoformat())
        cats = v.get("categories") or []
        cats = cats[0] if isinstance(cats, list) and cats else cats
        cats = [str(c) for c in getattr(cats, "cats", [])]
        yield {"category": cats[0] if cats else "",
               "title": str(v.get("summary", "")), "date": date, "end": "", "time": clock,
               "venue": str(v.get("location", "")), "price": "", "url": str(v.get("url", "") or "https://plovdiv.events/"), "where": ""}

def main():
    path = ROOT / "events.json"
    old = json.loads(path.read_text(encoding="utf-8"))
    today = dt.datetime.now(TZ).date().isoformat()
    found = {}
    for s in json.loads((ROOT / "sources.json").read_text(encoding="utf-8")):
        n = 0
        try:
            for e in {"jsonld": from_jsonld, "ics": from_ics}[s["type"]](s["url"]):
                where = e.pop("where") + e["venue"]
                if s.get("city_filter") and not re.search("пловдив|plovdiv", where, re.I):
                    continue
                e.update(category=s.get("category") or e.get("category", ""), source=s["url"])
                found[(e["title"].lower(), e["date"], e["time"])] = e
                n += 1
        except Exception as err:
            print("ГРЕШКА", s["url"], err)
        print(s["url"], n)
        if n == 0:  # при срив пазим старите събития от този източник
            for e in old:
                if e.get("source") == s["url"]:
                    found.setdefault((e["title"].lower(), e["date"], e["time"]), e)
    events = [e for e in found.values() if (e["end"] or e["date"]) >= today]
    path.write_text(json.dumps(events, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Общо:", len(events))

if __name__ == "__main__":
    main()
