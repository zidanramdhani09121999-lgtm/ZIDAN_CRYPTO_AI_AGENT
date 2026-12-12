import requests, time
from config import settings

BASE="https://api.dexscreener.com"

def fetch_dex_candidates():
    # Public discovery feed. This is a discovery/watchlist layer, not a claim of
    # complete coverage of every chain or every on-chain wallet.
    try:
        r=requests.get(BASE+"/token-profiles/latest/v1",timeout=15)
        r.raise_for_status()
        rows=r.json()[:300]
        out=[]
        for x in rows:
            chain=x.get("chainId"); address=x.get("tokenAddress")
            if chain and address: out.append({"chain":chain,"address":address,"url":x.get("url")})
        return out
    except Exception as e:
        print("DEX discovery error:",e); return []

def enrich_with_dex(base, candidates):
    # DEX Screener search is used as a low-cost proxy for activity/market context.
    try:
        r=requests.get(BASE+"/latest/dex/search",params={"q":base},timeout=12)
        r.raise_for_status()
        pairs=r.json().get("pairs") or []
        pairs=[p for p in pairs if (p.get("baseToken") or {}).get("symbol","").upper()==base.upper()]
        if not pairs: return {"available":False}
        p=max(pairs,key=lambda z:float((z.get("liquidity") or {}).get("usd") or 0))
        liq=float((p.get("liquidity") or {}).get("usd") or 0)
        vol=float((p.get("volume") or {}).get("h24") or 0)
        tx=p.get("txns") or {}; h1=tx.get("h1") or {}
        buys=int(h1.get("buys") or 0); sells=int(h1.get("sells") or 0)
        return {"available":True,"chain":p.get("chainId"),"dex":p.get("dexId"),
                "liquidity_usd":liq,"volume_24h_usd":vol,"buys_1h":buys,"sells_1h":sells,
                "pair_address":p.get("pairAddress"),"price_usd":float(p.get("priceUsd") or 0)}
    except Exception:
        return {"available":False}
