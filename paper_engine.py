from config import settings
from db import get_open_positions, insert_position, close_position, get_state
from trading.risk_manager import calculate_size, can_open
from scanners.market import fetch_ohlcv

def open_position(signal):
    if get_state("paused", "0") == "1": return False
    if signal["direction"] not in ("LONG", "SHORT"):
        return False
    if signal["score"]<settings.min_score or signal["rr"]<settings.min_rr or not can_open():
        return False
    # Avoid stacking same symbol + market + direction.
    for p in get_open_positions():
        if p["symbol"]==signal["symbol"] and p["market_type"]==signal["market_type"] and p["direction"]==signal["direction"]:
            return False
    size=calculate_size(signal["entry"],signal["sl"],signal["direction"])
    if not size: return False
    p={**signal,**size}
    insert_position(p)
    return True

def monitor_positions():
    closed=[]
    for p in get_open_positions():
        candles=fetch_ohlcv(p["symbol"],p["market_type"],settings.timeframe,3)
        if not candles: continue
        candle=candles[-1]
        # Conservative intrabar rule: if both SL and TP are touched in the same candle,
        # assume SL first (worst-case). Use high/low, not candle close only.
        exit_price=None; reason=None
        if p["direction"]=="LONG":
            sl_hit=candle["low"]<=p["sl"]; tp_hit=candle["high"]>=p["tp"]
            if sl_hit: exit_price=p["sl"]; reason="SL"
            elif tp_hit: exit_price=p["tp"]; reason="TP"
        else:
            sl_hit=candle["high"]>=p["sl"]; tp_hit=candle["low"]<=p["tp"]
            if sl_hit: exit_price=p["sl"]; reason="SL"
            elif tp_hit: exit_price=p["tp"]; reason="TP"
        if reason:
            entry=float(p["entry"]); qty=float(p["qty"])
            gross=(exit_price-entry)*qty if p["direction"]=="LONG" else (entry-exit_price)*qty
            fee=(float(p["notional"])+qty*exit_price)*settings.taker_fee_pct
            slip=(float(p["notional"])+qty*exit_price)*settings.slippage_pct
            pnl=gross-fee-slip
            close_position(p["id"],exit_price,pnl,reason)
            closed.append({**p,"exit_price":exit_price,"pnl":pnl,"reason":reason})
    return closed
