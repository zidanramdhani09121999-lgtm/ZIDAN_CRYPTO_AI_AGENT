# ZIDAN CRYPTO AI AGENT V1

Telegram-based, rule-based crypto market scanner and paper-trading simulator. V1 uses public market endpoints and does not submit real orders.

## Important scope and limitations

- This is a rules-based trading agent, not an LLM that predicts prices.
- Exchange paper-trading universe in V1: Binance USDT spot and USDT perpetual futures markets that pass the configured 24h quote-volume filter. Bybit adapter is not yet enabled in this V1 package; multi-exchange execution is a follow-up enhancement.
- DEX Screener latest token profiles are used for discovery/context. They do **not** mean every chain/token is fully scanned or tradable.
- V1 fundamental and social sentiment feeds are not integrated; unavailable data is explicitly not fabricated.
- Whale/smart-money attribution is not included in V1. DEX buy/sell transaction counts and liquidity are only rough market-activity proxies.
- RSI divergence and failure-swing detection are heuristic approximations, not guaranteed chart-pattern labels.
- Scheduled GitHub Actions can be delayed and is not a continuously running 24/7 server. Telegram commands are polled during workflow runs.
- GitHub repository storage is used to persist SQLite. Do not make the repository public if you do not want trading history exposed.
- Paper results are not equivalent to live execution. Gaps, latency, spread, liquidity, funding, liquidation, and actual fill behavior may differ.

## Features

- Binance spot and USDT perpetual futures market discovery.
- DEX Screener token discovery and DEX context lookup.
- RSI 7/14/21, centerline, OB/OS, regular/hidden divergence, failure-swing approximation.
- EMA 9/21/50/200, MACD, ATR, volume ratio.
- LONG/SHORT directional scoring; minimum score and RR filters.
- Risk sizing at 2% equity; maximum 6% combined open risk; max 5 positions.
- Paper TP/SL monitoring; worst-case SL-first if TP and SL are touched in the same candle.
- Fee and slippage estimate deducted from realized P/L.
- Telegram alerts, command polling, daily report.
- SQLite persistence.

## 1. Create Telegram bot

1. Open Telegram and contact `@BotFather`.
2. Send `/newbot`, follow the prompts, and copy the bot token.
3. Send a message to your new bot, e.g. `/start`.
4. Obtain your numeric Telegram chat ID. You can temporarily call `https://api.telegram.org/bot<TOKEN>/getUpdates` in a browser after sending `/start`; find `message.chat.id`.
5. Never publish the token. If exposed, revoke it through BotFather.

## 2. Create GitHub repository

1. Create a repository named `ZIDAN_CRYPTO_AI_AGENT`.
2. Upload all files from this package, preserving folder structure.
3. In repository Settings → Secrets and variables → Actions, add:
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
4. In Settings → Actions → General → Workflow permissions, allow **Read and write permissions** so the workflow can commit the SQLite database.
5. Ensure the repository is private if you want to keep the database/history private.

## 3. Run

1. Open Actions tab.
2. Select `Zidan Crypto AI Agent`.
3. Click `Run workflow`.
4. Check workflow logs and Telegram.
5. Scheduled run is configured every 15 minutes (UTC cron).

## 4. Telegram commands

`/start`, `/help`, `/status`, `/balance`, `/positions`, `/history`, `/performance`, `/report`, `/pause`, `/resume`, `/scan`.

Because GitHub Actions is ephemeral, commands are only polled while a workflow run executes. `/scan` reports that the next workflow run will scan. For a persistent command listener, use an always-on host; that may not be free/reliable.

## 5. Risk model

- Initial virtual equity: 1,000 USDT.
- Risk budget: 2% of current equity per position.
- Combined open risk ceiling: 6% of equity.
- Maximum concurrent positions: 5.
- Gross notional is capped at 25% of equity per position (1x paper leverage by default).
- RR target is at least 1:2 before costs. Fees/slippage can reduce realized RR.
- This is a paper simulator; there is no real exchange API key or wallet private key.

## 6. Local test

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # set environment variables in your shell; app does not auto-load .env
python main.py
```

## 7. Operational notes

- `MIN_QUOTE_VOLUME=1000000` excludes illiquid markets.
- `MAX_MARKETS=250` limits API load.
- `MIN_SCORE=75` is a starting threshold, not a proven profitable threshold.
- The workflow persists SQLite by committing `data/trading.db`. Concurrent workflow runs are disabled.
- For production-grade persistence, use a database service. Avoid relying on git commits for sensitive or high-volume data.
- Review logs, API terms, rate limits, and data coverage before relying on the scanner.
