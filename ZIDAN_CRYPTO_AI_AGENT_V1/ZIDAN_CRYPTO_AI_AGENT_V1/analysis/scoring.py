from config import settings

def score_candidate(market, t, dex):
    price=t["close"]; atr=t.get("atr") or price*0.01
    if price<=0 or atr<=0: raise ValueError("Invalid price/ATR")
    long_score=0; short_score=0; reasons_long=[]; reasons_short=[]
    # Technical 40 points
    if t["trend_bull"]: long_score+=12; reasons_long.append("EMA trend bullish")
    if t["trend_bear"]: short_score+=12; reasons_short.append("EMA trend bearish")
    if t["rsi14"] is not None:
        if 50<t["rsi14"]<70: long_score+=7; reasons_long.append("RSI14 bullish momentum")
        if 30<t["rsi14"]<50: short_score+=7; reasons_short.append("RSI14 bearish momentum")
        if t["rsi7"] and t["rsi7"]>t["rsi14"] and t["rsi14"]>t["rsi21"]: long_score+=5
        if t["rsi7"] and t["rsi7"]<t["rsi14"] and t["rsi14"]<t["rsi21"]: short_score+=5
    if t.get("macd_hist") is not None:
        if t["macd_hist"]>0: long_score+=6; reasons_long.append("MACD histogram positive")
        if t["macd_hist"]<0: short_score+=6; reasons_short.append("MACD histogram negative")
    if t["volume_ratio"]>=1.5:
        long_score+=5; short_score+=5
    if t["bull_divergence"] or t["hidden_bull_divergence"] or t["failure_swing_bull"]:
        long_score+=5; reasons_long.append("RSI bullish reversal/continuation pattern")
    if t["bear_divergence"] or t["hidden_bear_divergence"] or t["failure_swing_bear"]:
        short_score+=5; reasons_short.append("RSI bearish reversal/continuation pattern")
    # Liquidity/market 20 points; quote volume is real exchange-reported 24h volume.
    qv=market["quote_volume"]
    market_points=20 if qv>=20_000_000 else 16 if qv>=5_000_000 else 12 if qv>=1_000_000 else 0
    long_score+=market_points; short_score+=market_points
    # On-chain proxy 20 points only when DEX data exists; missing data is not fabricated.
    if dex.get("available"):
        liq=dex.get("liquidity_usd",0); vol=dex.get("volume_24h_usd",0)
        buys=dex.get("buys_1h",0); sells=dex.get("sells_1h",0)
        if liq>=250_000: long_score+=5; short_score+=5
        if vol>=100_000: long_score+=5; short_score+=5
        if buys+sells>0:
            ratio=buys/(buys+sells)
            if ratio>0.58: long_score+=10; reasons_long.append("DEX buy transactions lead")
            elif ratio<0.42: short_score+=10; reasons_short.append("DEX sell transactions lead")
            else: long_score+=4; short_score+=4
    # Fundamental and sentiment are deliberately marked unavailable in V1 unless a trustworthy
    # free feed is configured. They do not receive invented points.
    direction="LONG" if long_score>=short_score else "SHORT"
    # Spot holdings cannot open a short position in this simulator.
    if market.get("market_type") == "spot" and direction == "SHORT":
        return {"direction":"NO_TRADE","score":0,"entry":price,"sl":price,"tp":price,
                "rr":0,"reasons":["Bearish setup: spot short is not supported"],
                "data_coverage":"Exchange market data only; spot short disabled"}
    raw=max(long_score,short_score)
    # Normalize to a 100-point score based on evidence actually available.
    available_max=40+20+(20 if dex.get("available") else 0)
    score=int(round(raw/available_max*100)) if available_max else 0
    if direction=="SHORT" and not settings.allow_short: score=0
    # ATR-based protective stop, minimum 1.5 ATR; target uses at least 2R.
    if direction=="LONG":
        sl=min(t["recent_low"], price-1.5*atr)
        if sl>=price: sl=price-1.5*atr
        risk=price-sl; tp=price+max(2*risk,2*atr)
    else:
        sl=max(t["recent_high"], price+1.5*atr)
        if sl<=price: sl=price+1.5*atr
        risk=sl-price; tp=price-max(2*risk,2*atr)
    if tp <= 0:
        return {"direction":"NO_TRADE","score":0,"entry":price,"sl":sl,"tp":tp,"rr":0,
                "reasons":["Invalid target price"],"data_coverage":"Invalid risk geometry"}
    rr=abs(tp-price)/max(abs(price-sl),1e-12)
    # If structure-based SL is excessively wide, reject through risk sizing/score threshold downstream.
    return {"direction":direction,"score":score,"entry":price,"sl":sl,"tp":tp,"rr":rr,
            "reasons":reasons_long if direction=="LONG" else reasons_short,
            "data_coverage":"DEX context available" if dex.get("available") else "Exchange market data only; DEX context unavailable"}
