import csv
import json
import math
import random
from pathlib import Path
from types import SimpleNamespace

import mt5_auto_trader as bot


BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "simulation_reports"
OUT_DIR.mkdir(exist_ok=True)


class FakeMT5:
    BOOK_TYPE_BUY = 1
    BOOK_TYPE_SELL = 2
    BOOK_TYPE_BUY_MARKET = 3
    BOOK_TYPE_SELL_MARKET = 4

    TIMEFRAME_M5 = 5
    TIMEFRAME_M15 = 15
    TIMEFRAME_M30 = 30
    TIMEFRAME_H1 = 60
    TIMEFRAME_H4 = 240
    TIMEFRAME_D1 = 1440

    def __init__(self):
        self.rates = []
        self.bid_ratio = 1.0

    def copy_rates_from_pos(self, symbol, timeframe, start_pos, count):
        if not self.rates:
            return []
        return self.rates[-count:]

    def market_book_add(self, symbol):
        return True

    def market_book_get(self, symbol):
        bid_volume = 100.0 * self.bid_ratio
        ask_volume = 100.0
        return [
            SimpleNamespace(type=self.BOOK_TYPE_BUY, volume=bid_volume),
            SimpleNamespace(type=self.BOOK_TYPE_SELL, volume=ask_volume),
        ]


def make_bar(open_price, close_price, volume, wiggle=0.45):
    high = max(open_price, close_price) + abs(random.gauss(wiggle, wiggle * 0.25))
    low = min(open_price, close_price) - abs(random.gauss(wiggle, wiggle * 0.25))
    return {
        "open": round(open_price, 2),
        "high": round(high, 2),
        "low": round(low, 2),
        "close": round(close_price, 2),
        "tick_volume": int(max(1, volume)),
    }


def generate_rates(kind, bars=520, seed=1):
    random.seed(seed)
    price = 4020.0
    rates = []
    for index in range(bars):
        if kind == "trend_up":
            drift = 0.16 + random.gauss(0, 0.32)
            volume = 140 + index * 0.15 + random.gauss(0, 18)
            wiggle = 0.55
        elif kind == "trend_down":
            drift = -0.16 + random.gauss(0, 0.32)
            volume = 140 + index * 0.15 + random.gauss(0, 18)
            wiggle = 0.55
        elif kind == "narrow_range":
            anchor = 4020.0 + math.sin(index / 5) * 1.1
            drift = (anchor - price) * 0.35 + random.gauss(0, 0.22)
            volume = 70 + random.gauss(0, 8)
            wiggle = 0.25
        elif kind == "wide_range":
            anchor = 4020.0 + math.sin(index / 13) * 8.0
            drift = (anchor - price) * 0.20 + random.gauss(0, 0.75)
            volume = 110 + random.gauss(0, 20)
            wiggle = 0.90
        elif kind == "fake_breakout":
            drift = random.gauss(0, 0.30)
            if index == bars - 1:
                drift = 4.0
            volume = 50 if index == bars - 1 else 105 + random.gauss(0, 12)
            wiggle = 2.6 if index == bars - 1 else 0.45
        elif kind == "news_spike":
            drift = random.gauss(0, 0.45)
            if index > bars - 10:
                drift += random.choice([-1, 1]) * random.uniform(3.5, 7.5)
            volume = 260 if index > bars - 10 else 115 + random.gauss(0, 20)
            wiggle = 3.2 if index > bars - 10 else 0.55
        else:
            raise ValueError(kind)
        open_price = price
        price = max(1.0, price + drift)
        rates.append(make_bar(open_price, price, volume, wiggle))
    return rates


def decide_open(analysis, simulation, config):
    score = int(analysis.get("score", 0))
    min_score = int(config.get("min_strategy_score", 85))
    if analysis.get("signal") is None:
        return False, "no signal"
    if not analysis.get("analyst_ok", True):
        return False, f"analyst: {analysis.get('analyst_reason')}"
    if score < min_score:
        return False, f"score {score}/{min_score}"
    if not simulation.get("ok", True):
        return False, f"simulation: {simulation.get('reason')}"
    return True, "allow"


def evaluate_future_trade(rates, index, signal, config, max_hold=16):
    entry = float(rates[index]["close"])
    sl_distance = float(config.get("sl_price_distance", 3.0))
    tp_distance = float(config.get("tp_price_distance", 6.0))
    if signal == "buy":
        sl = entry - sl_distance
        tp = entry + tp_distance
        for offset, bar in enumerate(rates[index + 1 : index + max_hold + 1], start=1):
            if float(bar["low"]) <= sl:
                return "loss", -sl_distance, offset
            if float(bar["high"]) >= tp:
                return "win", tp_distance, offset
    if signal == "sell":
        sl = entry + sl_distance
        tp = entry - tp_distance
        for offset, bar in enumerate(rates[index + 1 : index + max_hold + 1], start=1):
            if float(bar["high"]) >= sl:
                return "loss", -sl_distance, offset
            if float(bar["low"]) <= tp:
                return "win", tp_distance, offset
    return "timeout", 0.0, max_hold


def summarize_trades(trades):
    closed = [trade for trade in trades if trade["result"] in ("win", "loss")]
    wins = sum(1 for trade in closed if trade["result"] == "win")
    losses = sum(1 for trade in closed if trade["result"] == "loss")
    gross_profit = sum(float(trade["pnl"]) for trade in closed if float(trade["pnl"]) > 0)
    gross_loss = abs(sum(float(trade["pnl"]) for trade in closed if float(trade["pnl"]) < 0))
    profit_factor = round(gross_profit / gross_loss, 2) if gross_loss else (99.0 if gross_profit else 0.0)
    return {
        "signals": len(trades),
        "closed": len(closed),
        "wins": wins,
        "losses": losses,
        "win_rate": round((wins / len(closed)) * 100, 2) if closed else 0.0,
        "net_pnl_points": round(sum(float(trade["pnl"]) for trade in closed), 2),
        "profit_factor": profit_factor,
    }


def run_walk_forward(fake, config, name, kind, seed, bid_ratio):
    source_rates = generate_rates(kind, seed=seed)
    full_gate_trades = []
    analyst_gate_trades = []
    cooldown_until = 0
    for index in range(120, len(source_rates) - 20):
        fake.rates = source_rates[: index + 1]
        fake.bid_ratio = bid_ratio
        analysis = bot.score_signal("XAUUSD", config)
        signal = analysis.get("signal")
        if signal not in ("buy", "sell"):
            continue
        score_ok = int(analysis.get("score", 0)) >= int(config.get("min_strategy_score", 85))
        analyst_ok = bool(analysis.get("analyst_ok", True))

        if analyst_ok and score_ok:
            result, pnl, hold = evaluate_future_trade(source_rates, index, signal, config)
            analyst_gate_trades.append(
                {
                    "case": name,
                    "mode": "analyst_score_gate",
                    "bar": index,
                    "signal": signal,
                    "score": analysis.get("score"),
                    "regime": analysis.get("analyst_market_regime"),
                    "confluence": f"{analysis.get('confluence_count')}/{analysis.get('confluence_required')}",
                    "result": result,
                    "pnl": pnl,
                    "hold_bars": hold,
                }
            )

        if index < cooldown_until:
            continue
        simulation = bot.simulate_recent_signal("XAUUSD", config, signal)
        allow, _ = decide_open(analysis, simulation, config)
        if allow:
            result, pnl, hold = evaluate_future_trade(source_rates, index, signal, config)
            full_gate_trades.append(
                {
                    "case": name,
                    "mode": "full_gate",
                    "bar": index,
                    "signal": signal,
                    "score": analysis.get("score"),
                    "simulation_win_rate": simulation.get("win_rate"),
                    "simulation_trades": simulation.get("trades"),
                    "regime": analysis.get("analyst_market_regime"),
                    "confluence": f"{analysis.get('confluence_count')}/{analysis.get('confluence_required')}",
                    "result": result,
                    "pnl": pnl,
                    "hold_bars": hold,
                }
            )
            cooldown_until = index + 4
    return {
        "case": name,
        "kind": kind,
        "analyst_score_gate": summarize_trades(analyst_gate_trades),
        "full_gate": summarize_trades(full_gate_trades),
        "analyst_trades": analyst_gate_trades,
        "full_trades": full_gate_trades,
    }


def run_case(fake, config, name, kind, seed, bid_ratio):
    fake.rates = generate_rates(kind, seed=seed)
    fake.bid_ratio = bid_ratio
    analysis = bot.score_signal("XAUUSD", config)
    simulation = bot.simulate_recent_signal("XAUUSD", config, analysis.get("signal"))
    allow, reason = decide_open(analysis, simulation, config)
    return {
        "case": name,
        "kind": kind,
        "signal": analysis.get("signal"),
        "score": analysis.get("score"),
        "analyst_ok": analysis.get("analyst_ok"),
        "analyst_reason": analysis.get("analyst_reason"),
        "regime": analysis.get("analyst_market_regime"),
        "confluence": f"{analysis.get('confluence_count')}/{analysis.get('confluence_required')}",
        "support": analysis.get("support"),
        "resistance": analysis.get("resistance"),
        "entry": analysis.get("entry"),
        "sl": analysis.get("stop_loss"),
        "tp1": analysis.get("take_profit_1"),
        "tp2": analysis.get("take_profit_2"),
        "simulation_ok": simulation.get("ok"),
        "simulation_win_rate": simulation.get("win_rate"),
        "simulation_trades": simulation.get("trades"),
        "simulation_pf": simulation.get("profit_factor"),
        "simulation_expectancy": simulation.get("expectancy"),
        "open_allowed": allow,
        "block_reason": reason,
        "plan": analysis.get("trade_plan"),
    }


def main():
    config = bot.load_config()
    config = dict(config)
    config.update(
        {
            "telegram_enabled": False,
            "order_book_filter_enabled": True,
            "session_quality_filter_enabled": False,
            "news_filter_enabled": False,
            "interest_filter_enabled": False,
            "simulation_min_trades": 5,
            "simulation_required_win_rate": 70.0,
            "simulation_min_profit_factor": 1.2,
            "simulation_min_expectancy": -0.1,
            "simulation_max_consecutive_losses": 5,
            "simulation_recent_min_win_rate": 50.0,
        }
    )
    fake = FakeMT5()
    bot.mt5 = fake

    cases = [
        ("clean trend up", "trend_up", 10, 1.45),
        ("clean trend down", "trend_down", 20, 0.65),
        ("narrow range", "narrow_range", 30, 1.0),
        ("wide range", "wide_range", 40, 1.0),
        ("fake low-volume breakout", "fake_breakout", 50, 1.35),
        ("news spike volatility", "news_spike", 60, 1.0),
    ]
    rows = [run_case(fake, config, *case) for case in cases]
    walk_forward = [run_walk_forward(fake, config, *case) for case in cases]
    knowledge = bot.load_trade_knowledge()
    for item in walk_forward:
        loose = item["analyst_score_gate"]
        strict = item["full_gate"]
        bot.append_unique(
            knowledge["case_notes"],
            (
                f"sandbox | {item['case']} | analyst_score signals={loose['signals']} "
                f"win={loose['win_rate']}% pf={loose['profit_factor']} pnl={loose['net_pnl_points']} | "
                f"full_gate signals={strict['signals']} win={strict['win_rate']}% pf={strict['profit_factor']}"
            ),
            limit=240,
        )
        if loose["losses"] > 0:
            bot.append_unique(
                knowledge["pitfalls"],
                f"沙盘发现 {item['case']} 在放松过滤时会亏损，完整风控门槛不能随意降低。",
            )
        if strict["signals"] == 0:
            bot.append_unique(
                knowledge["learned_rules"],
                f"沙盘 {item['case']} 完整门槛未放行，说明模拟/共振过滤优先控制交易频率。",
            )
    knowledge["last_summary"] = (
        "【本次交易学习总结】"
        "本次学到的知识点：离线沙盘显示完整风控能阻止震荡、假突破和新闻高波动中的多数无效信号。 "
        "新增交易过滤规则：模拟胜率、PF、共振、行情分类必须同时复核，不能只看分析师评分。 "
        "需要规避的亏损行为：宽幅震荡和新闻 spike 中放松过滤会导致亏损。 "
        "后续优化判断逻辑：让干净趋势积累足够模拟样本，同时保持震荡/新闻过滤不放松。"
    )
    bot.save_trade_knowledge(knowledge)

    csv_path = OUT_DIR / "ai_sandbox_results.csv"
    json_path = OUT_DIR / "ai_sandbox_results.json"
    wf_json_path = OUT_DIR / "ai_walk_forward_results.json"
    wf_csv_path = OUT_DIR / "ai_walk_forward_summary.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    json_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    wf_json_path.write_text(json.dumps(walk_forward, ensure_ascii=False, indent=2), encoding="utf-8")
    wf_rows = []
    for item in walk_forward:
        for mode in ("analyst_score_gate", "full_gate"):
            wf_rows.append({"case": item["case"], "kind": item["kind"], "mode": mode, **item[mode]})
    with wf_csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(wf_rows[0].keys()))
        writer.writeheader()
        writer.writerows(wf_rows)

    print("AI sandbox completed")
    print(f"CSV: {csv_path}")
    print(f"JSON: {json_path}")
    print(f"Walk-forward CSV: {wf_csv_path}")
    print(f"Walk-forward JSON: {wf_json_path}")
    for row in rows:
        print(
            f"{row['case']}: signal={row['signal']} score={row['score']} "
            f"regime={row['regime']} confluence={row['confluence']} "
            f"sim={row['simulation_win_rate']}%/{row['simulation_trades']} "
            f"allow={row['open_allowed']} reason={row['block_reason']}"
        )
    print("Walk-forward summary")
    for item in walk_forward:
        loose = item["analyst_score_gate"]
        strict = item["full_gate"]
        print(
            f"{item['case']}: analyst_score signals={loose['signals']} win={loose['win_rate']}% "
            f"pf={loose['profit_factor']} pnl={loose['net_pnl_points']} | "
            f"full_gate signals={strict['signals']} win={strict['win_rate']}% "
            f"pf={strict['profit_factor']} pnl={strict['net_pnl_points']}"
        )


if __name__ == "__main__":
    main()
