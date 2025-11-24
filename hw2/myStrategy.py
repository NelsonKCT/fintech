import numpy as np


def _ema_last_two(prices, period):
	"""Return the latest EMA and its previous value for the given period."""
	if len(prices) < period:
		return None, None
	alpha = 2 / (period + 1)
	# Seed EMA with the simple moving average of the first 'period' prices
	ema = np.mean(prices[:period])
	prev_ema = ema
	for price in prices[period:]:
		prev_ema = ema
		ema = alpha * price + (1 - alpha) * ema
	return ema, prev_ema


def _rsi_last(prices, period):
	"""Return the latest Wilder RSI value for the given period."""
	if len(prices) <= period:
		return None
	deltas = np.diff(prices)
	gains = np.maximum(deltas, 0)
	losses = np.maximum(-deltas, 0)
	avg_gain = np.mean(gains[:period])
	avg_loss = np.mean(losses[:period])
	if avg_loss == 0:
		rsi = 100.0
	else:
		rs = avg_gain / avg_loss
		rsi = 100 - 100 / (1 + rs)
	for change in deltas[period:]:
		gain = max(change, 0)
		loss = max(-change, 0)
		avg_gain = (avg_gain * (period - 1) + gain) / period
		avg_loss = (avg_loss * (period - 1) + loss) / period
		if avg_loss == 0:
			rsi = 100.0
		else:
			rs = avg_gain / avg_loss
			rsi = 100 - 100 / (1 + rs)
	return rsi


def myStrategy(pastPriceVec, currentPrice):
	"""Short-term EMA crossover with ultra-fast RSI guard for swing timing."""
	fast_period = 4
	slow_period = 16
	rsi_period = 2
	buy_rsi_max = 54
	sell_rsi_min = 36

	prices = np.append(pastPriceVec, currentPrice)
	if len(prices) < slow_period + 1:
		return 0

	fast_ema, fast_prev = _ema_last_two(prices, fast_period)
	slow_ema, slow_prev = _ema_last_two(prices, slow_period)
	if fast_ema is None or slow_ema is None:
		return 0
	rsi_value = _rsi_last(prices, rsi_period)

	# Detect crossovers and gate entries/exits with RSI extremes
	if fast_ema > slow_ema and fast_prev <= slow_prev:
		if rsi_value is None or rsi_value <= buy_rsi_max:
			return 1
	if fast_ema < slow_ema and fast_prev >= slow_prev:
		if rsi_value is None or rsi_value >= sell_rsi_min:
			return -1
	return 0
