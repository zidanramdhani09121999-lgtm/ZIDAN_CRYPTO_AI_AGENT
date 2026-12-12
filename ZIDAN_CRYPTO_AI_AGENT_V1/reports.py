from db import get_stats, equity, get_open_positions

def build_daily_report():
    s=get_stats(); n=s["n"] or 0; wins=s["wins"] or 0
    wr=(wins/n*100) if n else 0
    pf=(s["gross_profit"]/s["gross_loss"]) if s["gross_loss"] else 0
    openp=get_open_positions()
    return (f"📊 ZIDAN CRYPTO AI — DAILY REPORT\\n"
            f"Saldo virtual: {equity():.2f} USDT\\n"
            f"Total posisi selesai: {n}\\nWin: {wins} | Loss: {s['losses'] or 0}\\n"
            f"Win rate: {wr:.1f}%\\nNet P/L: {s['pnl']:+.2f} USDT\\n"
            f"Profit factor: {pf:.2f}\\nPosisi terbuka: {len(openp)}\\n"
            f"Mode: PAPER TRADING")
