import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import pymupdf
import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

ROOT = "https://iiitp.ac.in/"
HOSTS = ("iiitp.ac.in", "placement.iiitp.ac.in", "www.iiitp.ac.in")
DATA = Path(__file__).resolve().parents[2] / "data"
UA = "CampusDesk/1.0"


def normalize(link, base=ROOT):
    try:
        p = urlsplit(urljoin(base, link.strip()))
        if p.scheme not in ("http", "https") or p.netloc.lower() not in HOSTS:
            return
        if re.search(
            r"\.(jpg|png|svg|zip|webp|jpeg|mp4|docx?|xlsx?)$|/(login|dashboard|admin|portal)(/|$)",
            p.path,
            re.I,
        ):
            return
        return (
            "https://"
            + p.hostname
            + quote(p.path.rstrip("/") or "/", safe="/%&()+,=:@")
            + ("?" + p.query if p.query and not p.query.startswith("utm_") else "")
        )
    except ValueError:
        return


def extract(html):
    soup = BeautifulSoup(html, "html.parser")
    links = [a["href"] for a in soup.select("a[href]")]
    for el in soup.select(
        "script,style,nav,header,footer,aside,noscript,svg,[role=navigation]"
    ):
        el.decompose()
    main = soup.find("main") or soup
    h = main.find("h1") or main.find("h2") or soup.title
    for row in main.select("tr"):
        row.replace_with(
            " | ".join(c.get_text(" ", strip=True) for c in row.select("th,td"))
        )
    return (
        h.get_text(" ", strip=True) if h else "",
        main.get_text("\n", strip=True),
        links,
    )


def pdf(raw):
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        return "\n".join(p.get_text(sort=True) for p in doc)


def save(name, obj):
    tmp = DATA / (name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2), "utf8")
    tmp.replace(DATA / (name + ".json"))


def crawl(limit):
    cache = DATA / ".cache"
    cache.mkdir(exist_ok=True)
    rules = {}
    queue = [
        ROOT + x
        for x in (
            "",
            "contact",
            "academics/ug-pg-schemes",
            "academics/calendar",
            "notice",
        )
    ] + ["https://" + h + "/" for h in HOSTS[1:]]
    docs = []
    failed = {}
    seen = set()
    pdfs = set()

    def fetch(url):
        if not normalize(url):
            raise ValueError("external redirect")
        time.sleep(0.65)
        r = requests.get(
            url, timeout=14, allow_redirects=False, headers={"User-Agent": UA}
        )
        if r.is_redirect:
            target = normalize(r.headers["Location"], url)
            if target and target != url:
                queue.append(target)
            raise ValueError("redirect")
        return r

    for host in HOSTS:
        try:
            r = fetch("https://" + host + "/robots.txt")
            if r.status_code != 404:
                r.raise_for_status()
            rule = RobotFileParser()
            rule.parse(r.text.splitlines() if r.ok else [])
            rules[host] = rule
            for site in rule.site_maps() or ["https://" + host + "/sitemap.xml"]:
                if normalize(site) and rule.can_fetch(UA, site):
                    s = fetch(site)
                    if s.ok:
                        queue.extend(re.findall(r"<loc>([^<]+)</loc>", s.text))
        except Exception as e:
            failed[host] = str(e)

    def allowed(u):
        rule = rules.get(urlsplit(u).hostname)
        return rule and rule.can_fetch(UA, u)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(user_agent=UA)
        page.route(
            "**/*",
            lambda route: (
                route.continue_()
                if normalize(route.request.url)
                and allowed(route.request.url)
                and route.request.resource_type
                in ["document", "script", "xhr", "fetch", "stylesheet"]
                and route.request.method == "GET"
                else route.abort()
            ),
        )
        for raw in queue:
            url = normalize(raw)
            if not url or url in seen:
                continue
            if len(seen) >= limit:
                break
            seen.add(url)
            try:
                if not allowed(url):
                    raise ValueError("robots unavailable or denied")
                file = cache / hashlib.sha256(url.encode()).hexdigest()
                if file.exists() and time.time() - file.stat().st_mtime < 86400:
                    doc, links = json.loads(file.read_text("utf8"))
                else:
                    r = fetch(url)
                    r.raise_for_status()
                    kind = "html"
                    if r.content.startswith(b"%PDF"):
                        kind = "pdf"
                        title = url.split("/")[-1]
                        body = pdf(r.content)
                        links = []
                    else:
                        title, body, links = extract(r.content)
                        if len(body) < 100:
                            page.goto(url, wait_until="domcontentloaded", timeout=18000)
                            page.wait_for_timeout(1600)
                            title, body, links = extract(page.content())
                    body = re.sub("[ \t]+", " ", body).strip()
                    if len(body) < 40 or "404 Page Not Found" in body:
                        raise ValueError("empty or missing page")
                    doc = dict(
                        url=url,
                        title=title or url,
                        type=kind,
                        text=body,
                        date=datetime.now(timezone.utc).isoformat(),
                    )
                    file.write_text(json.dumps([doc, links]), "utf8")
                for link in links:
                    target = normalize(link, url)
                    if target:
                        if ".pdf" in target.lower():
                            pdfs.add(target)
                        queue.append(target)
                if not any(d["text"] == doc["text"] for d in docs):
                    docs.append(doc)
                else:
                    failed[url] = "duplicate"
                print(url, len(doc["text"]), flush=True)
            except Exception as e:
                failed[url] = str(e)[:140]
                print(url, failed[url], flush=True)
            save("sources", docs)
            save(
                "report",
                dict(
                    failed=failed,
                    pdfs=sorted(pdfs),
                    extracted=len(docs),
                    searchable=sum("₹0 LPA" not in d["text"] for d in docs),
                    chunks=sum(
                        1 + max(0, len(d["text"].split()) - 480 + 404) // 405
                        for d in docs
                        if "₹0 LPA" not in d["text"]
                    ),
                    characters=sum(len(d["text"]) for d in docs),
                ),
            )
        browser.close()


if __name__ == "__main__":
    crawl(int(sys.argv[1]) if len(sys.argv) > 1 else 120)
