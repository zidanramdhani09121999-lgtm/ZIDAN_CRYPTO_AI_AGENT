import sqlite3, json, os
from datetime import datetime, timezone
from config import settings

def conn():
    os.makedirs(os.path.dirname(settings.db_path) or ".", exist_ok=True)
    c = sqlite3.connect(settings.db_path, timeout=30)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS positions (
          id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT, market_type TEXT, direction TEXT,
          entry REAL, sl REAL, tp REAL, qty REAL, notional REAL, risk_usdt REAL,
          score INTEGER, rr REAL, opened_at TEXT, closed_at TEXT, exit_price REAL,
          pnl REAL, pnl_pct REAL, status TEXT, reason TEXT, meta TEXT
        );
        CREATE TABLE IF NOT EXISTS signals (
          id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, symbol TEXT, market_type TEXT,
          direction TEXT, score INTEGER, entry REAL, sl REAL, tp REAL, rr REAL, details TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_positions_status ON positions(status);
        """)
        if not c.execute("SELECT 1 FROM state WHERE key='equity'").fetchone():
            c.execute("INSERT INTO state(key,value) VALUES('equity',?)", (str(settings.initial_equity),))

def get_state(key, default=None):
    with conn() as c:
        r=c.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
        return r["value"] if r else default

def set_state(key, value):
    with conn() as c:
        c.execute("INSERT INTO state(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                  (key, str(value)))

def equity():
    return float(get_state("equity", settings.initial_equity))

def get_open_positions():
    with conn() as c:
        return [dict(x) for x in c.execute("SELECT * FROM positions WHERE status='OPEN' ORDER BY id")]

def save_signal(s):
    with conn() as c:
        c.execute("""INSERT INTO signals(created_at,symbol,market_type,direction,score,entry,sl,tp,rr,details)
        VALUES(?,?,?,?,?,?,?,?,?,?)""",
        (datetime.now(timezone.utc).isoformat(), s["symbol"], s["market_type"], s["direction"],
         s["score"], s["entry"], s["sl"], s["tp"], s["rr"], json.dumps(s, default=str)))

def insert_position(p):
    with conn() as c:
        cur=c.execute("""INSERT INTO positions(symbol,market_type,direction,entry,sl,tp,qty,notional,risk_usdt,
        score,rr,opened_at,status,meta) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (p["symbol"],p["market_type"],p["direction"],p["entry"],p["sl"],p["tp"],p["qty"],p["notional"],
         p["risk_usdt"],p["score"],p["rr"],datetime.now(timezone.utc).isoformat(),"OPEN",json.dumps(p,default=str)))
        return cur.lastrowid

def close_position(pid, exit_price, pnl, reason):
    with conn() as c:
        row=c.execute("SELECT notional FROM positions WHERE id=? AND status='OPEN'", (pid,)).fetchone()
        if not row:
            return
        pnl_pct=(pnl/row["notional"]*100) if row["notional"] else 0
        c.execute("""UPDATE positions SET status='CLOSED',closed_at=?,exit_price=?,pnl=?,pnl_pct=?,reason=?
                     WHERE id=? AND status='OPEN'""",
                  (datetime.now(timezone.utc).isoformat(),exit_price,pnl,pnl_pct,reason,pid))
        current=c.execute("SELECT value FROM state WHERE key='equity'").fetchone()
        current_equity=float(current['value']) if current else settings.initial_equity
        c.execute("INSERT INTO state(key,value) VALUES('equity',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                  (str(round(current_equity+pnl,8)),))

def get_daily_stats():
    with conn() as c:
        return [dict(x) for x in c.execute("""
          SELECT * FROM positions WHERE status='CLOSED'
          AND date(closed_at)=date('now')
          ORDER BY closed_at DESC
        """)]

def get_history(limit=20):
    with conn() as c:
        return [dict(x) for x in c.execute("SELECT * FROM positions WHERE status='CLOSED' ORDER BY id DESC LIMIT ?",(limit,))]

def get_stats():
    with conn() as c:
        r=c.execute("""SELECT COUNT(*) n, SUM(CASE WHEN pnl>0 THEN 1 ELSE 0 END) wins,
        SUM(CASE WHEN pnl<=0 THEN 1 ELSE 0 END) losses, COALESCE(SUM(pnl),0) pnl,
        COALESCE(SUM(CASE WHEN pnl>0 THEN pnl ELSE 0 END),0) gross_profit,
        ABS(COALESCE(SUM(CASE WHEN pnl<0 THEN pnl ELSE 0 END),0)) gross_loss
        FROM positions WHERE status='CLOSED'""").fetchone()
        return dict(r)
