from config import settings
from db import equity, get_open_positions

def calculate_size(entry, sl, direction):
    eq=equity()
    risk_budget=eq*settings.risk_pct
    distance=abs(entry-sl)
    if entry<=0 or distance<=0: return None
    qty=risk_budget/distance
    notional=qty*entry
    # Cap gross notional to 25% of equity * paper leverage for conservative simulation.
    cap=eq*0.25*settings.paper_leverage
    if notional>cap:
        qty=cap/entry
        risk_budget=qty*distance
        notional=cap
    return {"qty":qty,"notional":notional,"risk_usdt":risk_budget}

def can_open():
    positions=get_open_positions()
    if len(positions)>=settings.max_open_positions: return False
    eq=equity()
    total=sum(float(p["risk_usdt"]) for p in positions)
    return total + eq*settings.risk_pct <= eq*settings.max_total_open_risk_pct + 1e-8
