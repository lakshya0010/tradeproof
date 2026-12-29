import numpy as np
from numba import njit

@njit(cache=True)
def trade_cost(value, is_buy, c):
    brokerage = value * c[0] / 100.0
    stt = value * c[1] / 100.0
    exch = value * c[2] / 100.0
    sebi = value * c[3] / 100.0
    gst = (brokerage + exch + sebi) * c[5] / 100.0
    total = brokerage + stt + exch + sebi + gst
    if is_buy:
        total += value * c[4] / 100.0
    else:
        total += c[6]
    return total

@njit(cache=True)
def simulate(o, h, l, cl, entry, exit_, fraction, stop_pct, init_cash, c):
    n = len(cl)
    slip = c[7]/10000.0
    equity = np.empty(n)
    held = np.zeros(n)
    m = n 
    t_in = np.zeros(m, np.int64); t_out = np.zeros(m, np.int64)
    t_inpx = np.zeros(m); t_outpx = np.zeros(m); t_sh = np.zeros(m)
    t_pnl = np.zeros(m); t_cost = np.zeros(m); t_why = np.zeros(m, np.int64)
    nt = 0
    cash = init_cash
    shares = 0.0
    entry_px = 0.0
    entry_cost = 0.0
    entry_i = 0
    pend_buy = False
    pend_sell = False

    for i in range(n):
        sell_px = 0.0
        why = -1
        # 1) orders decided yesterday are filled at today's OPEN
        if pend_sell and shares>0:
            sell_px = o[i]*(1-slip)
            why = 0
        elif pend_buy and shares == 0:
            px = o[i]*(1+slip)
            prev_eq = init_cash if i == 0 else equity[i-1]
            q = np.floor(min(fraction * prev_eq, cash) / px)
            while q > 0 and q * px + trade_cost(q * px, True, c) > cash:
                q -= 1
            if q>0:
                cost = trade_cost(q * px, True, c)
                cash -= q * px + cost
                shares = q
                entry_px = px
                entry_cost = cost
                entry_i = i
        pend_buy = False
        pend_sell = False

        # 2) stop-loss checked against today's low
        if why<0 and shares>0 and stop_pct>0:
            stop_px = entry_px * (1.0 - stop_pct / 100.0)
            if l[i] <= stop_px:
                raw = o[i] if o[i] < stop_px else stop_px   
                sell_px = raw * (1.0 - slip)
                why = 1

        # 3) force-close on the last bar so every trade is recorded
        if why < 0 and shares > 0 and i == n - 1:
            sell_px = cl[i] * (1.0 - slip)
            why = 2

        # 4) one place that sells and records the trade
        if why >= 0:
            val = shares * sell_px
            cost = trade_cost(val, False, c)
            cash += val - cost
            t_in[nt] = entry_i
            t_out[nt] = i
            t_inpx[nt] = entry_px
            t_outpx[nt] = sell_px
            t_sh[nt] = shares
            t_pnl[nt] = val - cost - shares * entry_px - entry_cost
            t_cost[nt] = cost + entry_cost
            t_why[nt] = why
            nt += 1
            shares = 0.0

        equity[i] = cash + shares * cl[i]
        held[i] = shares

        if shares > 0:
            if exit_[i]:
                pend_sell = True
        else:
            if entry[i]:
                pend_buy = True

    return (equity, held, t_in[:nt], t_out[:nt], t_inpx[:nt], t_outpx[:nt],
            t_sh[:nt], t_pnl[:nt], t_cost[:nt], t_why[:nt])




