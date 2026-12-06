#!/usr/bin/env python3
"""works.json をキーワード検索で補完し、DLsite と FANZA の現在価格を取得して data.json を書き出す。"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API_ID = os.environ.get("DMM_API_ID", "")
AFF_ID = os.environ.get("DMM_AFFILIATE_ID", "")
UA = {"User-Agent": "price-compare/1.0 (personal price tracker)"}


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def to_int(v):
    m = re.sub(r"[^\d]", "", str(v or ""))
    return int(m) if m else None


def fanza_search(keyword, hits):
    q = urllib.parse.urlencode({
        "api_id": API_ID,
        "affiliate_id": AFF_ID,
        "site": "FANZA",
        "service": "doujin",
        "floor": "digital_doujin",
        "keyword": keyword,
        "hits": hits,
        "sort": "-date",
        "output": "json",
    })
    data = get_json("https://api.dmm.com/affiliate/v3/ItemList?" + q)
    return data.get("result", {}).get("items", [])


def discover_works(works):
    """DMM API の検索結果から works.json に新しい作品を追加する。"""
    env_keywords = os.environ.get("FANZA_SEARCH_KEYWORDS", "乳首開発")
    keywords = [v.strip() for v in env_keywords.split(",") if v.strip()]
    try:
        limit = int(os.environ.get("FANZA_SEARCH_LIMIT", "30"))
    except ValueError:
        limit = 30
    limit = max(1, min(limit, 100))

    known = {w.get("fanza") for w in works if w.get("fanza")}
    added = 0
    for keyword in keywords:
        try:
            items = fanza_search(keyword, limit)
        except Exception as e:
            print(f"検索失敗 [{keyword}]: {e}", file=sys.stderr)
            continue

        for item in items:
            cid = item.get("content_id") or item.get("cid")
            if not cid or cid in known:
                continue
            title = item.get("title") or cid
            works.append({
                "title": title,
                "category": "同人",
                "dlsite": "",
                "fanza": cid,
            })
            known.add(cid)
            added += 1

    if added:
        json.dump(works, open("works.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"works.json に {added} 件を自動登録")
    else:
        print("新規作品はありません")
    return works


def dlsite_price(workno):
    url = f"https://www.dlsite.com/maniax/api/=/product.json?workno={workno}"
    data = get_json(url)
    if not data:
        return None, None
    w = data[0]
    price = to_int(w.get("price"))
    return price, f"https://www.dlsite.com/maniax/work/=/product_id/{workno}.html"


def fanza_price(cid):
    q = urllib.parse.urlencode({
        "api_id": API_ID,
        "affiliate_id": AFF_ID,
        "site": "FANZA",
        "service": "doujin",
        "floor": "digital_doujin",
        "cid": cid,
        "hits": 1,
        "output": "json",
    })
    data = get_json("https://api.dmm.com/affiliate/v3/ItemList?" + q)
    items = data.get("result", {}).get("items", [])
    if not items:
        return None, None
    it = items[0]
    price = to_int(it.get("prices", {}).get("price"))
    return price, it.get("affiliateURL") or it.get("URL")


def main():
    if not API_ID or not AFF_ID:
        sys.exit("DMM_API_ID / DMM_AFFILIATE_ID が未設定です")

    works = json.load(open("works.json", encoding="utf-8"))
    works = discover_works(works)

    out = []
    for w in works:
        row = {"t": w["title"], "c": w.get("category", "")}
        for key, fn, ident in (
            ("d", dlsite_price, w.get("dlsite") or ""),
            ("f", fanza_price, w.get("fanza") or ""),
        ):
            try:
                price, url = fn(ident) if ident else (None, None)
            except Exception as e:
                print(f"取得失敗 {w['title']} [{key}]: {e}", file=sys.stderr)
                price, url = None, None
            row[key], row[key + "_url"] = price, url
            time.sleep(1)
        out.append(row)

    available = [r for r in out if r["d"] or r["f"]]
    if not available:
        sys.exit("1件も取得できなかったため data.json を更新しません")
    json.dump(
        {"updated_at": datetime.now(timezone.utc).isoformat(), "items": out},
        open("data.json", "w", encoding="utf-8"),
        ensure_ascii=False,
        indent=1,
    )
    print(f"{len(available)}/{len(out)} 件の価格を取得")


main()
