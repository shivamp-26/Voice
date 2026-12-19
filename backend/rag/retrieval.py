import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from rank_bm25 import BM25Okapi

data = Path(__file__).resolve().parents[2] / "data"


def load(name, default):
    file = data / (name + ".json")
    return json.loads(file.read_text("utf8")) if file.exists() else default


def tokens(text):
    text = re.sub(r"\b([bm])\.? ?tech\b", r"\1tech", text.lower())
    text = re.sub(r"बीटेक|बी टेक", "btech", text)
    for pattern, word in [
        ("शुल्क|फीसें|फीस|fees", "fee"),
        ("संपर्क|फोन|number", "contact"),
        ("छात्रावास", "hostel"),
        ("पता|location|located", "address"),
        ("प्रवेश|admissions", "admission"),
        ("branches|courses|programmes|programs|ब्रांच|कोर्स", "programme"),
        ("छात्रवृत्ति", "scholarship"),
        ("परीक्षा", "exam"),
    ]:
        text = re.sub(r"(?<![a-z0-9])(" + pattern + r")(?![a-z0-9])", word, text)
    return [
        w
        for w in re.findall("[a-z0-9]+", text)
        if len(w) > 1
        and w
        not in "is are there how what which who when where for do does it give tell about show my me can in of on at and the to iiit iiitp pune indian institute information technology offer offered please hai kya ka ki ke se ko mein hain batao mujhe aur hai".split()
    ]


raw = load("sources", [])
report = load("report", {})
docs = []
sources = []
chunks = []
corpus = []
for d in raw:
    if "₹0 LPA" in d["text"] or urlsplit(d["url"]).hostname not in (
        "iiitp.ac.in",
        "www.iiitp.ac.in",
        "placement.iiitp.ac.in",
    ):
        continue
    if d["title"].startswith("https:"):
        d["title"] = "IIIT Pune"
    if d["type"] == "pdf":
        d["title"] = unquote(d["title"])
    meta = {k: v for k, v in d.items() if k != "text"}
    sources.append(meta)
    docs.append(d)
    words = list(re.finditer(r"\S+", d["text"]))
    for i in range(0, len(words), 405):
        body = d["text"][words[i].start() : words[min(i + 479, len(words) - 1)].end()]
        chunks.append((meta, body))
        corpus.append(tokens(meta["title"] + " " + body))
        if i + 480 >= len(words):
            break
index = BM25Okapi(corpus) if corpus else None


def stats():
    return dict(
        pages=sum(s["type"] == "html" for s in sources),
        pdfs=sum(s["type"] == "pdf" for s in sources),
        chunks=len(chunks),
        domains=sorted(set(urlsplit(s["url"]).hostname for s in sources)),
        failed=len(report.get("failed", {})) + len(raw) - len(sources),
        discovered=len(report.get("pdfs", [])),
        updated=max((s["date"] for s in sources), default=None),
    )


def search_knowledge(query):
    q = set(tokens(query))
    if not q or index is None:
        return []
    if "btech" in q and q <= set(
        "btech programme available list all different many specializations options".split()
    ):
        for d in docs:
            if d["url"].endswith("/ug-pg-schemes"):
                names = re.findall(r"B\. Tech\. \(([^)]+)\)", d["text"])
                if names:
                    return [
                        dict(
                            url=d["url"],
                            title=d["title"],
                            excerpt="B.Tech — " + ", ".join(names) + ".",
                        )
                    ]
    if q <= set(
        "contact address phone email general enquiry reach campus timings hours".split()
    ):
        for d in docs:
            if d["url"].endswith("/contact"):
                return [
                    dict(
                        url=d["url"],
                        title=d["title"],
                        excerpt=d["text"].split("Satellite View")[0].strip(),
                    )
                ]
    if (
        "fee" in q
        and "btech" in q
        and not q.intersection({"late", "registration", "hostel", "mess"})
    ):
        # Use only the annual total. Flattened tables mix different seat balances.
        requested = {x for x in q if x.isdigit() and len(x) == 4}
        for doc in sorted(docs, key=lambda d: d["date"], reverse=True):
            heading = doc["text"][:500]
            year = re.search(r"JoSAA/CSAB (20[0-9]{2})", heading)
            if not year or requested != {year[1]} or "B.Tech" not in heading:
                continue
            amount = re.search(
                r"Institute Fee \(INR ([0-9,]+) per year for all Remaining Amount Remaining Amount\s+category candidates",
                doc["text"],
            )
            if amount:
                return [
                    dict(
                        title=doc["title"],
                        url=doc["url"],
                        excerpt=f"JoSAA/CSAB {year[1]} B.Tech admissions. Institute fee INR {amount[1]} per year for all categories. See the PDF for remaining balances and separate hostel charges.",
                    )
                ]
    scores = index.get_scores(list(q))
    ranked = []
    for i, (meta, body) in enumerate(chunks):
        found = q.intersection(corpus[i])
        if (
            not found
            or len(found) < len(q) * 0.65
            or any(x.isdigit() and x not in found for x in q)
        ):
            continue
        years = re.findall(r"\b20[12]\d\b", meta["title"] + " " + body[:200])
        bonus = (int(max(years)) - 2020) * 0.25 if years else 0
        ranked.append(
            (scores[i] + bonus + 4 * len(q.intersection(tokens(meta["title"]))), i)
        )
    results = []
    for _, i in sorted(ranked, reverse=True):
        meta, body = chunks[i]
        if any(r["url"] == meta["url"] for r in results):
            continue
        lines = body.splitlines()
        best = max(
            range(len(lines)), key=lambda j: len(q.intersection(tokens(lines[j])))
        )
        excerpt = "\n".join(lines[max(0, best - 1) : best + 8])[:750]
        results.append(dict(url=meta["url"], title=meta["title"], excerpt=excerpt))
        if len(results) == 3:
            break
    return results


def find_department(query):
    return search_knowledge(query + " email") or search_knowledge("general contact")
