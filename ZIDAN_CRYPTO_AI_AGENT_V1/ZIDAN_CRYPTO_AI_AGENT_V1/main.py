import logging
from datetime import datetime, timezone
from config import settings
from db import init_db, get_state, set_state, get_open_positions, save_signal, get_daily_stats
from scanners.market import fetch_market_universe, fetch_ohlcv
from scanners.dex import fetch_dex_candidates, enrich_with_dex
from analysis.technical import analyze_technical
from analysis.scoring import score_candidate
from trading.paper_engine import open_position, monitor_positions
from telegram_bot.bot import TelegramBot
from reports import build_daily_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("zidan-agent")

def run_scan(bot):
    log.info("Starting scan")
    dex_candidates = fetch_dex_candidates()
    markets = fetch_market_universe()
    # Prioritize liquid, actively traded USDT spot markets; derivatives are checked separately.
    candidates = markets[:settings.MAX_MARKETS]
    signals = []
    for market in candidates:
        try:
            candles = fetch_ohlcv(market["symbol"], market["market_type"], settings.TIMEFRAME, settings.CANDLE_LIMIT)
            if not candles or len(candles) < 210:
                continue
            tech = analyze_technical(candles)
            dex_data = enrich_with_dex(market["base"], dex_candidates)
            result = score_candidate(market, tech, dex_data)
            if result["score"] >= settings.MIN_SCORE and result["rr"] >= settings.MIN_RR:
                signal = {**market, **result, "technical": tech, "dex": dex_data}
                signals.append(signal)
                save_signal(signal)
        except Exception as exc:
            log.debug("Skip %s: %s", market.get("symbol"), exc)

    # Keep only the strongest distinct opportunities. Spot and futures can both appear,
    # but duplicate market+direction combinations are suppressed.
    signals.sort(key=lambda x: x["score"], reverse=True)
    opened = 0
    for signal in signals[:settings.MAX_NEW_SIGNALS]:
        if open_position(signal):
            opened += 1
            if bot:
                bot.send_signal(signal)

    closed = monitor_positions()
    if bot and closed:
        for item in closed:
            bot.send_close(item)
    log.info("Scan complete: %s markets, %s qualifying signals, %s opened, %s closed",
             len(candidates), len(signals), opened, len(closed))
    return {"markets": len(candidates), "signals": len(signals), "opened": opened, "closed": len(closed)}

def main():
    init_db()
    bot = TelegramBot()
    # Telegram commands are polled during each scheduled run; GitHub Actions is not a
    # persistent process, so commands are handled whenever a workflow run is active.
    bot.poll_commands()
    run_scan(bot)
    if datetime.now(timezone.utc).hour == settings.DAILY_REPORT_UTC_HOUR:
        key = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if get_state("last_daily_report") != key:
            bot.send_text(build_daily_report())
            set_state("last_daily_report", key)

if __name__ == "__main__":
    main()
