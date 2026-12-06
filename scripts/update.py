#!/usr/bin/env python3
"""works.json の各作品について、DLsite と FANZA の現在価格を取得して data.json を書き出す。"""
import json, os, re, sys, time, urllib.parse, urllib.request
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

def dlsite_price(workno):
    # DLsiteの商品情報JSON。maniax(同人)以外のフロアは "maniax" を差し替える
    url = f"https://www.dlsite.com/maniax/api/=/product.json?workno={workno}"
    data = get_json(url)
    if not data:
        return None, None
    w = data[0]
    price = to_int(w.get("price"))
    return price, f"https://www.dlsite.com/maniax/work/=/product_id/{workno}.html"

def fanza_price(cid):
    # DMM Affiliate API v3 (FANZA同人)
    q = urllib.parse.urlencode({
        "api_id": API_ID, "affiliate_id": AFF_ID, "site": "FANZA",
        "service": "doujin", "floor": "digital_doujin",
        "cid": cid, "hits": 1, "output": "json",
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
    out = []
    for w in works:
        row = {"t": w["title"], "c": w.get("category", "")}
        for key, fn, ident in (("d", dlsite_price, w.get("dlsite")), ("f", fanza_price, w.get("fanza"))):
            try:
                price, url = fn(ident) if ident else (None, None)
            except Exception as e:
                print(f"取得失敗 {w['title']} [{key}]: {e}", file=sys.stderr)
                price, url = None, None
            row[key], row[key + "_url"] = price, url
            time.sleep(1)  # 相手先への負荷を避ける
        out.append(row)
    ok = [r for r in out if r["d"] and r["f"]]
    if not ok:
        sys.exit("1件も取得できなかったため data.json を更新しません")
    json.dump({"updated_at": datetime.now(timezone.utc).isoformat(), "items": out},
              open("data.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(ok)}/{len(out)} 件の両ストア価格を取得")

main()
