import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    telegram_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")
    initial_equity: float = float(os.getenv("INITIAL_EQUITY", "1000"))
    risk_pct: float = float(os.getenv("RISK_PCT", "0.02"))
    max_total_open_risk_pct: float = float(os.getenv("MAX_TOTAL_OPEN_RISK_PCT", "0.06"))
    max_open_positions: int = int(os.getenv("MAX_OPEN_POSITIONS", "5"))
    max_new_signals: int = int(os.getenv("MAX_NEW_SIGNALS", "3"))
    max_markets: int = int(os.getenv("MAX_MARKETS", "250"))
    min_score: int = int(os.getenv("MIN_SCORE", "75"))
    min_rr: float = float(os.getenv("MIN_RR", "2.0"))
    timeframe: str = os.getenv("TIMEFRAME", "15m")
    candle_limit: int = int(os.getenv("CANDLE_LIMIT", "250"))
    min_quote_volume: float = float(os.getenv("MIN_QUOTE_VOLUME", "1000000"))
    min_price: float = float(os.getenv("MIN_PRICE", "0.000001"))
    max_spread_pct: float = float(os.getenv("MAX_SPREAD_PCT", "0.8"))
    taker_fee_pct: float = float(os.getenv("TAKER_FEE_PCT", "0.001"))
    slippage_pct: float = float(os.getenv("SLIPPAGE_PCT", "0.0005"))
    daily_report_utc_hour: int = int(os.getenv("DAILY_REPORT_UTC_HOUR", "13"))
    db_path: str = os.getenv("DB_PATH", "data/trading.db")
    scan_mode: str = os.getenv("SCAN_MODE", "both")
    allow_short: bool = os.getenv("ALLOW_SHORT", "true").lower() == "true"
    paper_leverage: float = float(os.getenv("PAPER_LEVERAGE", "1"))
    telegram_poll_seconds: int = int(os.getenv("TELEGRAM_POLL_SECONDS", "1"))

settings = Settings()
