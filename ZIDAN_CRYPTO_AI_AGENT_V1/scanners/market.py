import requests, time
from config import settings

BINANCE="https://api.binance.com"
FAPI="https://fapi.binance.com"

def _get(url, params=None):
    r=requests.get(url,params=params,timeout=15,headers={"User-Agent":"ZidanCryptoAgent/1.0"})
    r.raise_for_status()
    return r.json()

def fetch_market_universe():
    markets=[]
    try:
        info=_get(BINANCE+"/api/v3/exchangeInfo")
        tickers={x["symbol"]:x for x in _get(BINANCE+"/api/v3/ticker/24hr")}
        for x in info.get("symbols",[]):
            sym=x["symbol"]
            if x.get("status")!="TRADING" or x.get("quoteAsset")!="USDT" or x.get("isSpotTradingAllowed") is False:
                continue
            if x.get("baseAsset") in {"USDT","USDC","BUSD","FDUSD","TUSD","DAI"}: continue
            t=tickers.get(sym,{})
            qv=float(t.get("quoteVolume",0))
            price=float(t.get("lastPrice",0))
            if qv < settings.min_quote_volume or price < settings.min_price: continue
            markets.append({"symbol":sym,"base":x["baseAsset"],"market_type":"spot","price":price,
                            "quote_volume":qv,"change_pct":float(t.get("priceChangePercent",0))})
    except Exception as e:
        print("Binance spot universe error:",e)
    # Futures universe: same quote asset, liquid perpetual contracts.
    try:
        info=_get(FAPI+"/fapi/v1/exchangeInfo")
        tickers={x["symbol"]:x for x in _get(FAPI+"/fapi/v1/ticker/24hr")}
        for x in info.get("symbols",[]):
            sym=x["symbol"]
            if x.get("status")!="TRADING" or x.get("quoteAsset")!="USDT" or x.get("contractType")!="PERPETUAL": continue
            t=tickers.get(sym,{})
            qv=float(t.get("quoteVolume",0)); price=float(t.get("lastPrice",0))
            if qv < settings.min_quote_volume or price < settings.min_price: continue
            markets.append({"symbol":sym,"base":x["baseAsset"],"market_type":"futures","price":price,
                            "quote_volume":qv,"change_pct":float(t.get("priceChangePercent",0))})
    except Exception as e:
        print("Binance futures universe error:",e)
    markets.sort(key=lambda x:x["quote_volume"],reverse=True)
    return markets

def fetch_ohlcv(symbol, market_type, interval="15m", limit=250):
    url=(FAPI if market_type=="futures" else BINANCE)+("/fapi/v1/klines" if market_type=="futures" else "/api/v3/klines")
    try:
        data=_get(url,{"symbol":symbol,"interval":interval,"limit":limit})
        return [{"time":int(x[0]),"open":float(x[1]),"high":float(x[2]),"low":float(x[3]),
                 "close":float(x[4]),"volume":float(x[5]),"close_time":int(x[6])} for x in data]
    except Exception as e:
        print("OHLCV error",symbol,e); return []
