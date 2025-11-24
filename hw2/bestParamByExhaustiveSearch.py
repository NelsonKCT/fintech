import sys
import numpy as np
import pandas as pd
import heapq


EMA_CACHE = {}
RSI_CACHE = {}


def _ema_series(prices, period):
    ema = np.full(len(prices), np.nan, dtype=float)
    if len(prices) < period:
        return ema
    ema[period - 1] = np.mean(prices[:period])
    alpha = 2 / (period + 1)
    for idx in range(period, len(prices)):
        ema[idx] = alpha * prices[idx] + (1 - alpha) * ema[idx - 1]
    return ema


def _rsi_series(prices, period):
    rsi = np.full(len(prices), np.nan, dtype=float)
    if len(prices) <= period:
        return rsi

    deltas = np.diff(prices)
    gains = np.maximum(deltas, 0)
    losses = np.maximum(-deltas, 0)

    avg_gain = np.mean(gains[:period])
    avg_loss = np.mean(losses[:period])
    if avg_loss == 0:
        rsi[period] = 100.0
    else:
        rs = avg_gain / avg_loss
        rsi[period] = 100 - 100 / (1 + rs)

    for idx in range(period + 1, len(prices)):
        gain = gains[idx - 1]
        loss = losses[idx - 1]
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
        if avg_loss == 0:
            rsi[idx] = 100.0
        else:
            rs = avg_gain / avg_loss
            rsi[idx] = 100 - 100 / (1 + rs)

    return rsi


def computeReturnRate(
    priceVec,
    fast_period,
    slow_period,
    rsi_period,
    buy_rsi_max,
    sell_rsi_min,
):
    fast_ema = EMA_CACHE[fast_period]
    slow_ema = EMA_CACHE[slow_period]
    rsi = RSI_CACHE[rsi_period]

    capital = 1000.0
    stock_holding = 0.0

    for idx, price in enumerate(priceVec):
        if idx == 0:
            continue

        fast_today = fast_ema[idx]
        slow_today = slow_ema[idx]
        fast_prev = fast_ema[idx - 1]
        slow_prev = slow_ema[idx - 1]

        if np.isnan(fast_today) or np.isnan(slow_today) or np.isnan(fast_prev) or np.isnan(slow_prev):
            continue

        cross_up = fast_today > slow_today and fast_prev <= slow_prev
        cross_down = fast_today < slow_today and fast_prev >= slow_prev

        rsi_today = rsi[idx]

        if stock_holding == 0 and cross_up:
            rsi_ok = np.isnan(rsi_today) or rsi_today <= buy_rsi_max
            if rsi_ok:
                stock_holding = capital / price
                capital = 0.0
                continue

        if stock_holding > 0:
            rsi_exit = np.isnan(rsi_today) or rsi_today >= sell_rsi_min
            if cross_down and rsi_exit:
                capital = stock_holding * price
                stock_holding = 0.0

    final_capital = capital + stock_holding * priceVec[-1]
    return (final_capital - 1000.0) / 1000.0


if __name__ == '__main__':
    df = pd.read_csv(sys.argv[1])
    prices = df["Adj Close"].values.astype(float)

    fast_periods = list(range(2, 12))
    slow_periods = list(range(6, 40))
    rsi_periods = [2, 3, 4, 5, 7, 10]
    buy_rsi_maxes = list(range(48, 62, 2))
    sell_rsi_mins = list(range(28, 42, 2))

    ema_periods_needed = set(fast_periods + slow_periods)
    for period in ema_periods_needed:
        EMA_CACHE[period] = _ema_series(prices, period)

    for period in rsi_periods:
        RSI_CACHE[period] = _rsi_series(prices, period)

    best = None
    returnRateBest = -np.inf
    top_heap = []  # min-heap storing the top 5 return rates

    total = 0

    for fast_period in fast_periods:
        for slow_period in slow_periods:
            if slow_period <= fast_period:
                continue
            for rsi_period in rsi_periods:
                for buy_rsi_max in buy_rsi_maxes:
                    for sell_rsi_min in sell_rsi_mins:
                        if sell_rsi_min >= buy_rsi_max:
                            continue
                        total += 1
                        rr = computeReturnRate(
                            prices,
                            fast_period,
                            slow_period,
                            rsi_period,
                            buy_rsi_max,
                            sell_rsi_min,
                        )

                        if rr > returnRateBest:
                            returnRateBest = rr
                            best = (
                                fast_period,
                                slow_period,
                                rsi_period,
                                buy_rsi_max,
                                sell_rsi_min,
                            )
                            print(
                                "New best: fast=%d slow=%d rsi=%d buy<=%d sell>=%d ==> rr=%f"
                                % (
                                    fast_period,
                                    slow_period,
                                    rsi_period,
                                    buy_rsi_max,
                                    sell_rsi_min,
                                    rr,
                                )
                            )

                        entry = (rr, fast_period, slow_period, rsi_period, buy_rsi_max, sell_rsi_min)
                        if len(top_heap) < 5:
                            heapq.heappush(top_heap, entry)
                        else:
                            if rr > top_heap[0][0]:
                                heapq.heapreplace(top_heap, entry)

    print("Evaluated %d combinations" % total)
    print("Top 5 settings:")
    for rr, fast_period, slow_period, rsi_period, buy_rsi_max, sell_rsi_min in sorted(top_heap, reverse=True):
        print(
            "rr=%f :: fast=%d slow=%d rsi=%d buy<=%d sell>=%d"
            % (
                rr,
                fast_period,
                slow_period,
                rsi_period,
                buy_rsi_max,
                sell_rsi_min,
            )
        )

    (fast_best, slow_best, rsi_best, buy_best, sell_best) = best
    print(
        "Best settings: fast_period=%d, slow_period=%d, rsi_period=%d, buy_rsi_max=%d, sell_rsi_min=%d ==> returnRate=%f"
        % (
            fast_best,
            slow_best,
            rsi_best,
            buy_best,
            sell_best,
            returnRateBest,
        )
    )
