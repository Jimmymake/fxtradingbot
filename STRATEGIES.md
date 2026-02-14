# Strategies and filters

## Strategy names (for `active_strategies` in config)

| Name | Description |
|------|-------------|
| `trend_following` | EMA + MACD trend |
| `mean_reversion` | RSI + Bollinger Bands (buy oversold, sell overbought) |
| `breakout` | Support/resistance breakout |
| `scalping` | Fast EMA scalping |
| `momentum` | Trade strong N-period momentum (BUY/SELL by return) |
| `range_grid` | Buy near support, sell near resistance when ADX is low (sideways) |
| `volatility_breakout` | Enter when price breaks ATR band (prior close ± k×ATR) |
| `carry_bias` | Configurable BUY/SELL bias per symbol (set in `carry_bias`) |
| `correlation_fade` | Fade when pair diverges from a correlated pair (set in `correlation_pairs`) |
| `liquidity` | Fade at round-number levels when RSI is extreme |

## Enabling strategies

In `config.json` → `strategy` → `active_strategies`, list the names you want:

```json
"active_strategies": [
  "mean_reversion",
  "breakout",
  "scalping",
  "momentum",
  "range_grid",
  "volatility_breakout",
  "liquidity"
]
```

To use **carry_bias**, add a direction per symbol:

```json
"carry_bias": {
  "AUDUSD": "BUY",
  "USDJPY": "SELL"
}
```

To use **correlation_fade**, define which pair to compare each symbol to (e.g. fade EURUSD when it diverges from GBPUSD):

```json
"correlation_pairs": {
  "EURUSD": "GBPUSD"
}
```

## Filters

- **`adx_min`** (number, default `0` = off): When set (e.g. `25`), trend_following and breakout only run when ADX ≥ this (avoids chop).
- **`session_trading_only`** (boolean): If `true`, only generate signals between `session_start_utc` and `session_end_utc` (UTC hours).
- **`session_start_utc`** / **`session_end_utc`**: Hour of day in UTC (e.g. `8` and `17` = 08:00–17:00 UTC).

Example: only allow trend/breakout when ADX ≥ 25 and only trade 08:00–17:00 UTC:

```json
"adx_min": 25,
"session_trading_only": true,
"session_start_utc": 8,
"session_end_utc": 17
```
