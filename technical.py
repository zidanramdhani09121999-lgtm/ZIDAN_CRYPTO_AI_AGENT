import math

def ema(values, period):
    if len(values)<period: return [None]*len(values)
    k=2/(period+1); out=[None]*(period-1)
    current=sum(values[:period])/period; out.append(current)
    for v in values[period:]:
        current=v*k+current*(1-k); out.append(current)
    return out

def rsi(values, period=14):
    if len(values)<=period: return [None]*len(values)
    gains=[0.0]; losses=[0.0]
    for i in range(1,len(values)):
        d=values[i]-values[i-1]; gains.append(max(d,0)); losses.append(max(-d,0))
    out=[None]*period
    avg_gain=sum(gains[1:period+1])/period
    avg_loss=sum(losses[1:period+1])/period
    def calc(g,l): return 100.0 if l==0 else 100-(100/(1+g/l))
    out.append(calc(avg_gain,avg_loss))
    for i in range(period+1,len(values)):
        avg_gain=((avg_gain*(period-1))+gains[i])/period
        avg_loss=((avg_loss*(period-1))+losses[i])/period
        out.append(calc(avg_gain,avg_loss))
    return out

def atr(candles, period=14):
    trs=[]
    for i,c in enumerate(candles):
        if i==0: tr=c["high"]-c["low"]
        else:
            prev=candles[i-1]["close"]
            tr=max(c["high"]-c["low"],abs(c["high"]-prev),abs(c["low"]-prev))
        trs.append(tr)
    out=[None]*period
    if len(trs)<=period: return [None]*len(trs)
    cur=sum(trs[1:period+1])/period; out.append(cur)
    for tr in trs[period+1:]:
        cur=(cur*(period-1)+tr)/period; out.append(cur)
    return out

def macd(values, fast=12, slow=26, signal=9):
    ef,es=ema(values,fast),ema(values,slow)
    line=[(a-b if a is not None and b is not None else None) for a,b in zip(ef,es)]
    valid=[x for x in line if x is not None]
    sig_valid=ema(valid,signal)
    sig=[None]*len(line); j=0
    for i,x in enumerate(line):
        if x is not None:
            if sig_valid[j] is not None: sig[i]=sig_valid[j]
            j+=1
    hist=[(a-b if a is not None and b is not None else None) for a,b in zip(line,sig)]
    return line,sig,hist

def pivots(vals, left=3, right=3, kind="low"):
    out=[]
    for i in range(left,len(vals)-right):
        window=vals[i-left:i+right+1]
        if kind=="low" and vals[i]==min(window): out.append(i)
        if kind=="high" and vals[i]==max(window): out.append(i)
    return out

def analyze_technical(candles):
    closes=[c["close"] for c in candles]; highs=[c["high"] for c in candles]
    lows=[c["low"] for c in candles]; vols=[c["volume"] for c in candles]
    r7,r14,r21=rsi(closes,7),rsi(closes,14),rsi(closes,21)
    e9,e21,e50,e200=[ema(closes,p) for p in (9,21,50,200)]
    ml,ms,mh=macd(closes); at=atr(candles,14)
    idx=len(closes)-1; prev=idx-1
    avgvol=sum(vols[-21:-1])/20 if len(vols)>=21 else sum(vols)/max(1,len(vols))
    # Divergence: compare the two latest confirmed swing pivots.
    lowp=pivots(lows[-80:],kind="low"); highp=pivots(highs[-80:],kind="high")
    bull_div=bear_div=hidden_bull=hidden_bear=False
    if len(lowp)>=2:
        a,b=lowp[-2],lowp[-1]; offset=len(lows)-80
        ia,ib=a+offset,b+offset
        bull_div=lows[ib]<lows[ia] and r14[ib] is not None and r14[ia] is not None and r14[ib]>r14[ia]
        hidden_bull=lows[ib]>lows[ia] and r14[ib] is not None and r14[ia] is not None and r14[ib]<r14[ia]
    if len(highp)>=2:
        a,b=highp[-2],highp[-1]; offset=len(highs)-80
        ia,ib=a+offset,b+offset
        bear_div=highs[ib]>highs[ia] and r14[ib] is not None and r14[ia] is not None and r14[ib]<r14[ia]
        hidden_bear=highs[ib]<highs[ia] and r14[ib] is not None and r14[ia] is not None and r14[ib]>r14[ia]
    # RSI failure swing approximation: break of intervening swing level after an RSI extreme.
    recent=r14[-12:]
    failure_bull=bool(len(recent)>=8 and min(x for x in recent if x is not None)<30 and r14[-1]>50 and r14[-2] is not None and r14[-2]<=50)
    failure_bear=bool(len(recent)>=8 and max(x for x in recent if x is not None)>70 and r14[-1]<50 and r14[-2] is not None and r14[-2]>=50)
    return {
      "close":closes[-1],"rsi7":r7[-1],"rsi14":r14[-1],"rsi21":r21[-1],
      "rsi_center_bull":bool(r14[-1] is not None and r14[-1]>50),
      "rsi_center_bear":bool(r14[-1] is not None and r14[-1]<50),
      "rsi_overbought":bool(r14[-1] is not None and r14[-1]>=70),
      "rsi_oversold":bool(r14[-1] is not None and r14[-1]<=30),
      "bull_divergence":bull_div,"bear_divergence":bear_div,
      "hidden_bull_divergence":hidden_bull,"hidden_bear_divergence":hidden_bear,
      "failure_swing_bull":failure_bull,"failure_swing_bear":failure_bear,
      "ema9":e9[-1],"ema21":e21[-1],"ema50":e50[-1],"ema200":e200[-1],
      "macd":ml[-1],"macd_signal":ms[-1],"macd_hist":mh[-1],
      "atr":at[-1],"volume":vols[-1],"volume_ma20":avgvol,
      "volume_ratio":vols[-1]/avgvol if avgvol else 0,
      "trend_bull":bool(e9[-1] and e21[-1] and e50[-1] and closes[-1]>e21[-1]>e50[-1]),
      "trend_bear":bool(e9[-1] and e21[-1] and e50[-1] and closes[-1]<e21[-1]<e50[-1]),
      "recent_low":min(lows[-20:]),"recent_high":max(highs[-20:])
    }
