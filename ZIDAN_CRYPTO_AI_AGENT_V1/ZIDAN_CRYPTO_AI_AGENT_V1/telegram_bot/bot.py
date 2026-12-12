import requests, time
from config import settings
from db import equity, get_open_positions, get_history, get_stats, get_state, set_state

API="https://api.telegram.org/bot{}/".format(settings.telegram_token)

class TelegramBot:
    def __init__(self):
        self.enabled=bool(settings.telegram_token and settings.telegram_chat_id)

    def send_text(self,text):
        if not self.enabled: return
        try:
            requests.post(API+"sendMessage",json={"chat_id":settings.telegram_chat_id,"text":text,
                "disable_web_page_preview":True},timeout=15).raise_for_status()
        except Exception as e: print("Telegram send error:",e)

    def send_signal(self,s):
        text=(f"🧠 ZIDAN CRYPTO AI — PAPER SIGNAL\\n"
              f"{s['symbol']} | {s['market_type'].upper()} | {s['direction']}\\n"
              f"Score: {s['score']}/100 | RR: 1:{s['rr']:.2f}\\n"
              f"Entry: {s['entry']:.8g}\\nSL: {s['sl']:.8g}\\nTP: {s['tp']:.8g}\\n"
              f"RSI 7/14/21: {s['technical']['rsi7']:.1f}/{s['technical']['rsi14']:.1f}/{s['technical']['rsi21']:.1f}\\n"
              f"Alasan: {', '.join(s.get('reasons',[])[:4]) or 'Market/liquidity filter'}\\n"
              f"Data: {s.get('data_coverage')}\\nMode: PAPER — bukan order nyata")
        self.send_text(text)

    def send_close(self,p):
        icon="✅" if p["reason"]=="TP" else "🛑"
        self.send_text(f"{icon} PAPER POSITION CLOSED — {p['reason']}\\n{p['symbol']} {p['market_type']} {p['direction']}\\n"
                       f"Entry: {p['entry']:.8g}\\nExit: {p['exit_price']:.8g}\\n"
                       f"Net P/L: {p['pnl']:+.4f} USDT\\nSaldo virtual: {equity():.2f} USDT")

    def poll_commands(self):
        if not self.enabled: return
        offset=int(get_state("tg_offset","0"))
        try:
            data=requests.get(API+"getUpdates",params={"offset":offset,"timeout":1},timeout=5).json()
            for upd in data.get("result",[]):
                set_state("tg_offset",upd["update_id"]+1)
                msg=upd.get("message") or {}
                chat=str((msg.get("chat") or {}).get("id",""))
                if chat!=str(settings.telegram_chat_id): continue
                cmd=(msg.get("text") or "").split()[0].lower()
                if cmd=="/start" or cmd=="/help":
                    self.send_text("ZIDAN CRYPTO AI COMMANDS\\n/status /scan /positions /balance /history /performance /report /pause /resume")
                elif cmd=="/status":
                    self.send_text(f"Agent aktif. Saldo virtual: {equity():.2f} USDT. Posisi terbuka: {len(get_open_positions())}")
                elif cmd=="/balance":
                    self.send_text(f"Virtual equity: {equity():.2f} USDT")
                elif cmd=="/positions":
                    ps=get_open_positions()
                    self.send_text("Posisi terbuka:\\n"+("\\n".join(f"{p['symbol']} {p['direction']} entry {p['entry']} SL {p['sl']} TP {p['tp']}" for p in ps) if ps else "Tidak ada posisi terbuka."))
                elif cmd=="/history":
                    hs=get_history()
                    self.send_text("Riwayat terakhir:\\n"+("\\n".join(f"{p['symbol']} {p['reason']} P/L {p['pnl']:+.2f}" for p in hs) if hs else "Belum ada transaksi selesai."))
                elif cmd=="/performance" or cmd=="/report":
                    st=get_stats(); n=st["n"] or 0; wins=st["wins"] or 0
                    wr=100*wins/n if n else 0
                    pf=(st["gross_profit"]/st["gross_loss"]) if st["gross_loss"] else 0
                    self.send_text(f"PERFORMANCE\\nClosed: {n} | Win: {wins} | Loss: {st['losses'] or 0}\\nWin rate: {wr:.1f}%\\nNet P/L: {st['pnl']:+.2f}\\nProfit factor: {pf:.2f}\\nEquity: {equity():.2f} USDT")
                elif cmd=="/pause":
                    set_state("paused","1"); self.send_text("Pembukaan posisi baru dijeda. Monitoring posisi tetap berjalan saat workflow berjalan.")
                elif cmd=="/resume":
                    set_state("paused","0"); self.send_text("Pembukaan posisi baru diaktifkan.")
                elif cmd=="/scan":
                    self.send_text("Scan manual akan berjalan pada eksekusi workflow berikutnya. Gunakan GitHub Actions untuk menjalankan workflow.")
        except Exception as e:
            print("Telegram poll error:",e)
