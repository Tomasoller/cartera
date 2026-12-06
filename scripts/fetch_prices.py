"""Descarga precios de Yahoo Finance y los guarda en prices.json (en EUR)."""
import json, urllib.request, datetime, pathlib, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
# {"id": {"isin": ..., "yahoo": [símbolos por orden de preferencia]}}
symbols = json.loads((ROOT / "symbols.json").read_text())
UA = {"User-Agent": "Mozilla/5.0"}


def quote(sym):
    time.sleep(0.3)
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1d&interval=1d"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        meta = json.load(r)["chart"]["result"][0]["meta"]
    return meta["regularMarketPrice"], meta.get("currency", "EUR"), meta.get("chartPreviousClose")


fx = {"EUR": 1.0}


def to_eur(cur):
    if cur not in fx:
        p, _, _ = quote(f"EUR{cur}=X")  # unidades de cur por 1 EUR
        fx[cur] = 1 / p
    return fx[cur]


old = {}
try:
    old = json.loads((ROOT / "prices.json").read_text()).get("prices", {})
except Exception:
    pass

out = {"updated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "prices": {}}
for pid, cfg in symbols.items():
    done = False
    for sym in cfg["yahoo"]:
        try:
            price, cur, prev = quote(sym)
            k = 0.01 if cur == "GBp" else 1.0
            cur = "GBP" if cur == "GBp" else cur
            r = to_eur(cur) * k
            out["prices"][pid] = {"eur": round(price * r, 4), "prev": round(prev * r, 4) if prev else None,
                                  "symbol": sym, "isin": cfg.get("isin")}
            done = True
            break
        except Exception as e:
            print("fallo", pid, sym, e)
    if not done and pid in old:  # conserva el último precio conocido
        out["prices"][pid] = {**old[pid], "stale": True}

(ROOT / "prices.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))


# ---- Histórico diario (una vez al día): history.json ----
def hist(sym):
    time.sleep(0.3)
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        res = json.load(r)["chart"]["result"][0]
    cur = res["meta"].get("currency", "EUR")
    days = [datetime.datetime.fromtimestamp(t, datetime.timezone.utc).date().isoformat() for t in res["timestamp"]]
    closes = res["indicators"]["quote"][0]["close"]
    return cur, {d: c for d, c in zip(days, closes) if c is not None}


today = datetime.date.today().isoformat()
hp = ROOT / "history.json"
try:
    have = json.loads(hp.read_text()).get("built")
except Exception:
    have = None
if have != today:
    fxh = {}

    def fx_series(cur):
        if cur not in fxh:
            fxh[cur] = hist(f"EUR{cur}=X")[1]
        return fxh[cur]

    raw = {}
    for pid, cfg in symbols.items():
        for sym in cfg["yahoo"]:
            try:
                cur, ser = hist(sym)
                k = 0.01 if cur == "GBp" else 1.0
                cur = "GBP" if cur == "GBp" else cur
                if cur != "EUR":
                    fs, last = fx_series(cur), None
                    conv = {}
                    for d in sorted(set(ser) | set(fs)):
                        last = fs.get(d, last)
                        if d in ser and last:
                            conv[d] = ser[d] * k / last
                    ser = conv
                raw[pid] = ser
                break
            except Exception as e:
                print("fallo histórico", pid, sym, e)
    dates = sorted({d for s in raw.values() for d in s})
    series = {}
    for pid, ser in raw.items():
        last, col = None, []
        for d in dates:
            last = ser.get(d, last)
            col.append(round(last, 4) if last is not None else None)
        series[pid] = col
    hp.write_text(json.dumps({"built": today, "dates": dates, "series": series}))
    print("histórico:", len(dates), "días,", len(series), "activos")
