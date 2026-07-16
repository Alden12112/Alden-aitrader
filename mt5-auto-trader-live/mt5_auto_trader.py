import json
import math
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

import MetaTrader5 as mt5


BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.json"
STOP_FILE = BASE_DIR / "STOP"
LOG_DIR = BASE_DIR / "logs"
STATUS_FILE = BASE_DIR / "status.json"
NOTIFY_STATE_FILE = BASE_DIR / "notify_state.json"
RISK_STATE_FILE = BASE_DIR / "risk_state.json"
TRADE_KNOWLEDGE_FILE = BASE_DIR / "gold_xauusd_knowledge_base.json"
LOG_FILE = LOG_DIR / f"mt5_auto_trader_{datetime.now():%Y%m%d}.log"

SYMBOL = "XAUUSD"
VOLUME = 0.10
MAX_BOT_POSITIONS = 1
REAL_ACK = "\u6211\u786e\u8ba4\u771f\u5b9e\u8d26\u53f7\u98ce\u9669\u5e76\u5141\u8bb8\u81ea\u52a8\u4ea4\u6613"


def load_config():
    with CONFIG_FILE.open("r", encoding="utf-8-sig") as handle:
        config = json.load(handle)
    config.setdefault("symbol", SYMBOL)
    config.setdefault("volume", VOLUME)
    config.setdefault("max_bot_positions", MAX_BOT_POSITIONS)
    config.setdefault("poll_seconds", 30)
    config.setdefault("cooldown_minutes_after_order", 60)
    config.setdefault("sl_price_distance", 3.0)
    config.setdefault("tp_price_distance", 6.0)
    config.setdefault("deviation_points", 30)
    config.setdefault("magic", 870811)
    config.setdefault("allow_demo_only", False)
    config.setdefault("server_must_contain", "")
    config.setdefault("account_mode", "current")
    config.setdefault("dry_run", True)
    config.setdefault("real_account_ack", "")
    config.setdefault("required_real_account_ack", REAL_ACK)
    config.setdefault("max_daily_orders", 5)
    config.setdefault("dynamic_daily_orders", True)
    config.setdefault("min_daily_orders", 1)
    config.setdefault("max_dynamic_daily_orders", 10)
    config.setdefault("max_spread_points", 80)
    config.setdefault("telegram_enabled", False)
    config.setdefault("telegram_bot_token", "")
    config.setdefault("telegram_chat_id", "")
    config.setdefault("notify_on_order", True)
    config.setdefault("notify_on_error", False)
    config.setdefault("notify_on_start_stop", False)
    config.setdefault("telegram_realtime_enabled", False)
    config.setdefault("telegram_realtime_seconds", 60)
    config.setdefault("notify_on_status_change", False)
    config.setdefault("notify_on_close", True)
    config.setdefault("notify_daily_report", True)
    config.setdefault("notify_weekly_report", True)
    config.setdefault("notify_monthly_report", True)
    config.setdefault("daily_report_hour", 23)
    config.setdefault("weekly_report_weekday", 6)
    config.setdefault("monthly_report_day", 1)
    config.setdefault("high_confidence_mode", True)
    config.setdefault("min_ema_gap", 2.0)
    config.setdefault("min_momentum_points", 1.0)
    config.setdefault("rsi_buy_min", 52)
    config.setdefault("rsi_buy_max", 66)
    config.setdefault("rsi_sell_min", 34)
    config.setdefault("rsi_sell_max", 48)
    config.setdefault("trend_timeframe", "M15")
    config.setdefault("max_consecutive_losses", 2)
    config.setdefault("stop_after_consecutive_losses", True)
    config.setdefault("max_floating_loss_money", 50.0)
    config.setdefault("floating_loss_action", "notify_stop")
    config.setdefault("breakeven_enabled", True)
    config.setdefault("breakeven_trigger_price_distance", 3.0)
    config.setdefault("breakeven_lock_price_distance", 0.2)
    config.setdefault("trailing_stop_enabled", True)
    config.setdefault("trailing_start_price_distance", 4.0)
    config.setdefault("trailing_distance", 2.0)
    config.setdefault("partial_take_profit_enabled", False)
    config.setdefault("partial_take_profit_price_distance", 4.0)
    config.setdefault("partial_close_ratio", 0.5)
    config.setdefault("multi_timeframe_confirm", True)
    config.setdefault("confirm_timeframe", "H1")
    config.setdefault("news_filter_enabled", True)
    config.setdefault("blocked_trading_windows", ["20:25-21:10", "21:25-22:10"])
    config.setdefault("telegram_commands_enabled", True)
    config.setdefault("multi_symbol_enabled", False)
    config.setdefault("auto_switch_symbol_enabled", False)
    config.setdefault("symbol_candidates", ["XAUUSD"])
    config.setdefault("min_strategy_score", 85)
    config.setdefault("market_state_filter_enabled", True)
    config.setdefault("allow_choppy_market", False)
    config.setdefault("fake_breakout_filter_enabled", True)
    config.setdefault("min_atr_price_distance", 1.0)
    config.setdefault("max_tick_age_seconds", 120)
    config.setdefault("disconnect_pause_minutes", 30)
    config.setdefault("winrate_guard_enabled", True)
    config.setdefault("target_win_rate", 85.0)
    config.setdefault("min_winrate_sample", 10)
    config.setdefault("pause_on_low_winrate", True)
    config.setdefault("low_winrate_pause_hours", 24)
    config.setdefault("auto_raise_score_on_low_winrate", True)
    config.setdefault("max_auto_score", 95)
    config.setdefault("sentiment_filter_enabled", True)
    config.setdefault("volatility_filter_enabled", True)
    config.setdefault("max_atr_price_distance", 15.0)
    config.setdefault("session_quality_filter_enabled", True)
    config.setdefault("preferred_trading_windows", ["15:00-18:30", "20:30-23:30"])
    config.setdefault("interest_filter_enabled", True)
    config.setdefault("avoid_triple_swap_day", True)
    config.setdefault("min_reward_risk_ratio", 2.0)
    config.setdefault("news_interest_windows", ["20:25-21:10", "21:25-22:10", "02:45-03:30"])
    config.setdefault("daily_loss_limit_enabled", True)
    config.setdefault("max_daily_losing_trades", 3)
    config.setdefault("simulation_gate_enabled", True)
    config.setdefault("simulation_required_win_rate", 95.0)
    config.setdefault("simulation_min_trades", 20)
    config.setdefault("simulation_lookback_bars", 500)
    config.setdefault("simulation_min_profit_factor", 2.0)
    config.setdefault("simulation_min_expectancy", 0.5)
    config.setdefault("simulation_max_consecutive_losses", 2)
    config.setdefault("simulation_recent_trades", 20)
    config.setdefault("simulation_recent_min_win_rate", 90.0)
    config.setdefault("volume_filter_enabled", True)
    config.setdefault("volume_breakout_multiplier", 1.3)
    config.setdefault("chip_filter_enabled", True)
    config.setdefault("order_book_filter_enabled", True)
    config.setdefault("book_imbalance_threshold", 1.2)
    config.setdefault("direction_lock_enabled", True)
    config.setdefault("direction_fail_limit", 3)
    config.setdefault("direction_lock_minutes", 60)
    config.setdefault("four_layer_confirm_enabled", True)
    config.setdefault("analyst_filter_enabled", True)
    config.setdefault("analyst_min_confluence_groups", 2)
    config.setdefault("allow_range_trading", False)
    config.setdefault("min_reward_risk_ratio", 2.0)
    config.setdefault("max_consecutive_losses", 2)
    return config


def write_log(event, **fields):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    row = {"time": datetime.now().isoformat(timespec="seconds"), "event": event, **fields}
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
    print(json.dumps(row, ensure_ascii=False, default=str), flush=True)


def write_status(**fields):
    STATUS_FILE.write_text(
        json.dumps(
            {"updated_at": datetime.now().isoformat(timespec="seconds"), **fields},
            ensure_ascii=False,
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )


def send_telegram_message(config, text):
    # telegram_notify hook for MT5 status/order/error reporting.
    if not config.get("telegram_enabled"):
        return False
    token = str(config.get("telegram_bot_token", "")).strip()
    chat_id = str(config.get("telegram_chat_id", "")).strip()
    if not token or not chat_id:
        return False
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        request = urllib.request.Request(url, data=data, method="POST")
        with urllib.request.urlopen(request, timeout=10) as response:
            return 200 <= response.status < 300
    except Exception as exc:
        write_log("telegram_error", error=str(exc))
        return False


def save_runtime_config(config):
    CONFIG_FILE.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def load_notify_state():
    if not NOTIFY_STATE_FILE.exists():
        return {}
    try:
        return json.loads(NOTIFY_STATE_FILE.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def save_notify_state(state):
    NOTIFY_STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def load_risk_state():
    if not RISK_STATE_FILE.exists():
        return {}
    try:
        return json.loads(RISK_STATE_FILE.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def save_risk_state(state):
    RISK_STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def load_trade_knowledge():
    default = {
        "identity": "终身自主深度学习型黄金XAUUSD交易专家",
        "objective": "持续提升黄金交易胜率、降低连续亏损、优化盈亏比、剔除无效交易",
        "updated_at": None,
        "principles": [
            "只做XAUUSD，优先保护本金，不追求频繁交易",
            "震荡行情默认观望，只参与多重共振趋势机会",
            "单一指标信号无效，至少需要技术、宏观/时段、结构中的2类共振",
            "最低盈亏比2:1，连续亏损后冷却，禁止扛单、补仓、马丁、网格",
        ],
        "learned_rules": [],
        "pitfalls": [],
        "case_notes": [],
        "last_summary": "知识库初始化：等待行情分析、模拟和订单复盘持续写入。",
    }
    if not TRADE_KNOWLEDGE_FILE.exists():
        return default
    try:
        data = json.loads(TRADE_KNOWLEDGE_FILE.read_text(encoding="utf-8-sig"))
        for key, value in default.items():
            data.setdefault(key, value)
        return data
    except Exception:
        return default


def save_trade_knowledge(knowledge):
    knowledge["updated_at"] = datetime.now().isoformat(timespec="seconds")
    TRADE_KNOWLEDGE_FILE.write_text(json.dumps(knowledge, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def append_unique(items, value, limit=120):
    text = str(value).strip()
    if not text:
        return
    if text in items:
        items.remove(text)
    items.append(text)
    del items[:-limit]


def update_trade_knowledge_from_status(status, knowledge):
    symbol = str(status.get("symbol", "")).upper()
    if symbol != "XAUUSD":
        append_unique(knowledge["pitfalls"], f"忽略非XAUUSD品种：{symbol}，避免黄金策略参数误用于其它市场。")
    regime = str(status.get("analyst_market_regime") or status.get("market_state") or "")
    confluence = f"{status.get('confluence_count', '-')}/{status.get('confluence_required', '-')}"
    can_open_reason = str(status.get("can_open_reason") or "")
    simulation_ok = bool(status.get("simulation_ok"))
    simulation_wr = status.get("simulation_win_rate")
    simulation_pf = status.get("simulation_profit_factor")
    simulation_trades = status.get("simulation_trades")

    if "震荡" in regime:
        append_unique(knowledge["learned_rules"], f"{regime}优先观望：没有清晰趋势时不为了交易次数开仓。")
    if status.get("confluence_count") is not None and int(status.get("confluence_count") or 0) < int(status.get("confluence_required") or 2):
        append_unique(knowledge["learned_rules"], f"共振不足{confluence}时信号作废，单一技术信号不能开仓。")
    if not simulation_ok:
        append_unique(knowledge["learned_rules"], f"模拟未过时继续观察：样本={simulation_trades} 胜率={simulation_wr}% PF={simulation_pf}。")
    if status.get("daily_loss_guard_ok") is False:
        append_unique(knowledge["pitfalls"], "日内亏损达到上限后停止新开仓，避免亏损日越做越错。")
    if status.get("winrate_guard_ok") is False:
        append_unique(knowledge["pitfalls"], "阶段胜率低于目标时自动暂停，先复盘低胜率信号来源。")
    if "无量" in str(status.get("volume_quality") or ""):
        append_unique(knowledge["learned_rules"], "无量突破不追单，等待成交量确认或回踩结构确认。")
    if "盘口不支持" in str(status.get("order_book_quality") or ""):
        append_unique(knowledge["learned_rules"], "盘口不支持当前方向时降低信号可信度，避免被短线流动性反抽扫损。")

    note = (
        f"{datetime.now().isoformat(timespec='seconds')} | {symbol} | {regime} | "
        f"signal={status.get('signal')} score={status.get('strategy_score')}/"
        f"{status.get('effective_min_strategy_score', status.get('min_strategy_score'))} | "
        f"confluence={confluence} | sim={simulation_wr}%/{simulation_trades} PF={simulation_pf} | "
        f"decision={can_open_reason}"
    )
    append_unique(knowledge["case_notes"], note, limit=240)
    latest_rule = knowledge["learned_rules"][-1] if knowledge["learned_rules"] else "继续等待可复盘样本。"
    latest_pitfall = knowledge["pitfalls"][-1] if knowledge["pitfalls"] else "避免无共振、无止损、低盈亏比交易。"
    knowledge["last_summary"] = (
        "【本次交易学习总结】"
        f"本次学到的知识点：{latest_rule} "
        f"新增交易过滤规则：行情={regime}，共振={confluence}，模拟胜率={simulation_wr}%，未达标不放行。 "
        f"需要规避的亏损行为：{latest_pitfall} "
        "后续优化判断逻辑：继续统计不同行情分类下的胜率、PF、最大连亏，淘汰震荡和低样本信号。"
    )
    return knowledge


def today_key():
    return datetime.now().strftime("%Y-%m-%d")


def resolve_telegram_chat_id(config):
    if str(config.get("telegram_chat_id", "")).strip():
        return True
    token = str(config.get("telegram_bot_token", "")).strip()
    if not token:
        return False
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/getUpdates", timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
        for item in reversed(data.get("result", [])):
            message = item.get("message") or item.get("edited_message") or {}
            chat = message.get("chat") or {}
            chat_id = chat.get("id")
            if chat_id:
                config["telegram_chat_id"] = str(chat_id)
                config["telegram_enabled"] = True
                save_runtime_config(config)
                write_log("telegram_chat_id_resolved")
                return True
    except Exception as exc:
        write_log("telegram_chat_id_error", error=str(exc))
    return False


def as_dict(value):
    return value._asdict() if hasattr(value, "_asdict") else value


def account_mode_label(account):
    if account.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO:
        return "\u6a21\u62df"
    if account.trade_mode == mt5.ACCOUNT_TRADE_MODE_REAL:
        return "\u771f\u5b9e"
    return f"\u5176\u4ed6({account.trade_mode})"


def normalize_volume(symbol_info, requested):
    step = symbol_info.volume_step
    volume = max(symbol_info.volume_min, min(float(requested), symbol_info.volume_max))
    volume = math.floor(volume / step) * step
    return round(volume, 2)


def ensure_account_allowed(config):
    account = mt5.account_info()
    terminal = mt5.terminal_info()
    if account is None or terminal is None:
        raise RuntimeError(f"\u65e0\u6cd5\u8bfb\u53d6 MT5 \u8d26\u53f7/\u7ec8\u7aef\u4fe1\u606f: {mt5.last_error()}")

    mode = str(config.get("account_mode", "current")).lower()
    if mode == "demo":
        if account.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO:
            raise RuntimeError(f"\u5f53\u524d\u7535\u8111\u767b\u5f55\u7684\u4e0d\u662f\u6a21\u62df\u8d26\u53f7: login={account.login}, mode={account.trade_mode}")
        required_server = str(config.get("server_must_contain", "Demo"))
        if required_server and required_server.lower() not in account.server.lower():
            raise RuntimeError(f"\u670d\u52a1\u5668\u540d\u79f0\u4e0d\u5305\u542b {required_server!r}: {account.server}")
    elif mode == "live":
        if account.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO:
            raise RuntimeError("\u5f53\u524d\u7535\u8111\u767b\u5f55\u7684\u662f\u6a21\u62df\u8d26\u53f7\uff0c\u4f46\u9762\u677f\u9009\u62e9\u4e86\u771f\u5b9e\u8d26\u53f7\u6a21\u5f0f\u3002")
    elif mode != "current":
        raise RuntimeError(f"\u672a\u77e5\u8d26\u6237\u6a21\u5f0f: {mode}")

    if account.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO and not config.get("dry_run", True):
        if config.get("real_account_ack") != config.get("required_real_account_ack"):
            raise RuntimeError("\u771f\u5b9e\u8d26\u53f7\u81ea\u52a8\u4e0b\u5355\u88ab\u4fdd\u62a4\uff1a\u786e\u8ba4\u77ed\u8bed\u4e0d\u6b63\u786e\u3002")

    if not terminal.connected:
        raise RuntimeError("MT5 \u7ec8\u7aef\u6ca1\u6709\u8fde\u63a5\u3002")
    if not terminal.trade_allowed or not account.trade_allowed or not account.trade_expert:
        raise RuntimeError("MT5 \u4e0d\u5141\u8bb8\u4ea4\u6613\uff0c\u8bf7\u68c0\u67e5 Algo Trading \u548c\u8d26\u53f7 EA \u6743\u9650\u3002")
    return account, terminal


def get_bot_positions(symbol, magic):
    positions = mt5.positions_get(symbol=symbol) or []
    return [position for position in positions if int(position.magic) == int(magic)]


def summarize_positions(positions):
    if not positions:
        return "\u65e0"
    parts = []
    for pos in positions[:5]:
        side = "BUY" if pos.type == mt5.POSITION_TYPE_BUY else "SELL"
        parts.append(f"#{pos.ticket} {side} {pos.volume} \u76c8\u4e8f {pos.profit:.2f}")
    if len(positions) > 5:
        parts.append(f"...\u5171 {len(positions)} \u5355")
    return "\n".join(parts)


def daily_order_count(symbol, magic):
    now = datetime.now()
    day_start = datetime(now.year, now.month, now.day)
    deals = mt5.history_deals_get(day_start, now) or []
    tickets = set()
    for deal in deals:
        if deal.symbol == symbol and int(deal.magic) == int(magic) and deal.entry == mt5.DEAL_ENTRY_IN:
            tickets.add(deal.ticket)
    return len(tickets)


def dynamic_daily_order_limit(config, spread_points, signal, reason):
    if not config.get("dynamic_daily_orders", True):
        return int(config.get("max_daily_orders", 5))
    minimum = int(config.get("min_daily_orders", 1))
    maximum = int(config.get("max_dynamic_daily_orders", 10))
    limit = minimum
    if signal is None:
        return minimum
    max_spread = max(1, int(config.get("max_spread_points", 50)))
    reason_text = str(reason)
    limit += 1
    if spread_points <= max_spread * 0.6:
        limit += 1
    if "高置信" in reason_text or "\u9ad8\u7f6e\u4fe1" in reason_text:
        limit += 1
    if "RSI=" in reason_text and "动量" in reason_text:
        limit += 1
    return max(minimum, min(maximum, limit))


def history_profit(symbol, magic, start, end):
    deals = mt5.history_deals_get(start, end) or []
    profit = 0.0
    commission = 0.0
    swap = 0.0
    closed = 0
    for deal in deals:
        if deal.symbol != symbol or int(deal.magic) != int(magic):
            continue
        if deal.entry in (mt5.DEAL_ENTRY_OUT, mt5.DEAL_ENTRY_INOUT, mt5.DEAL_ENTRY_OUT_BY):
            closed += 1
            profit += float(deal.profit)
            commission += float(getattr(deal, "commission", 0.0))
            swap += float(getattr(deal, "swap", 0.0))
    return {
        "profit": round(profit + commission + swap, 2),
        "gross_profit": round(profit, 2),
        "commission": round(commission, 2),
        "swap": round(swap, 2),
        "closed_deals": closed,
    }


def trade_stats(symbol, magic, start, end):
    deals = mt5.history_deals_get(start, end) or []
    grouped = {}
    for deal in deals:
        if deal.symbol != symbol or int(deal.magic) != int(magic):
            continue
        if deal.entry in (mt5.DEAL_ENTRY_OUT, mt5.DEAL_ENTRY_INOUT, mt5.DEAL_ENTRY_OUT_BY):
            pnl = float(deal.profit) + float(getattr(deal, "commission", 0.0)) + float(getattr(deal, "swap", 0.0))
            position_id = int(getattr(deal, "position_id", 0) or getattr(deal, "order", 0) or deal.ticket)
            item = grouped.setdefault(position_id, {"time": int(deal.time), "ticket": int(deal.ticket), "position_id": position_id, "profit": 0.0})
            item["profit"] += pnl
            item["time"] = max(item["time"], int(deal.time))
    closed = list(grouped.values())
    closed.sort(key=lambda item: item["time"])
    wins = sum(1 for item in closed if item["profit"] > 0)
    losses = sum(1 for item in closed if item["profit"] < 0)
    consecutive_losses = 0
    for item in reversed(closed):
        if item["profit"] < 0:
            consecutive_losses += 1
        elif item["profit"] > 0:
            break
    total = len(closed)
    return {
        "closed_trades": total,
        "wins": wins,
        "losses": losses,
        "win_rate": round((wins / total) * 100, 2) if total else 0.0,
        "net_profit": round(sum(item["profit"] for item in closed), 2),
        "consecutive_losses": consecutive_losses,
    }


def period_bounds(period, now):
    if period == "day":
        start = datetime(now.year, now.month, now.day)
        end = start + timedelta(days=1)
    elif period == "week":
        start = datetime(now.year, now.month, now.day) - timedelta(days=now.weekday())
        end = start + timedelta(days=7)
    elif period == "month":
        start = datetime(now.year, now.month, 1)
        if now.month == 12:
            end = datetime(now.year + 1, 1, 1)
        else:
            end = datetime(now.year, now.month + 1, 1)
    else:
        raise ValueError(period)
    return start, min(end, now)


def format_report(title, account, symbol, stats, start, end):
    result = "\u8d5a" if stats["profit"] >= 0 else "\u4e8f"
    return (
        f"{title}\n"
        f"\u8d26\u53f7: {account.login} / {account.server} / {account_mode_label(account)}\n"
        f"\u54c1\u79cd: {symbol}\n"
        f"\u65f6\u95f4: {start:%Y-%m-%d %H:%M} - {end:%Y-%m-%d %H:%M}\n"
        f"\u7ed3\u679c: {result} {stats['profit']:.2f}\n"
        f"\u5e73\u4ed3\u6210\u4ea4: {stats['closed_deals']}\n"
        f"\u6bdb\u76c8\u4e8f: {stats['gross_profit']:.2f} | \u624b\u7eed\u8d39: {stats['commission']:.2f} | \u5e93\u5b58\u8d39: {stats['swap']:.2f}"
    )


def maybe_send_reports(config, account, symbol, state):
    now = datetime.now()
    if config.get("notify_daily_report", True) and now.hour >= int(config.get("daily_report_hour", 23)):
        key = now.strftime("%Y-%m-%d")
        if state.get("last_daily_report") != key:
            start, end = period_bounds("day", now)
            stats = history_profit(symbol, config["magic"], start, end)
            send_telegram_message(config, format_report("MT5 \u4eca\u65e5\u76c8\u4e8f\u62a5\u8868", account, symbol, stats, start, end))
            state["last_daily_report"] = key

    if config.get("notify_weekly_report", True) and now.weekday() == int(config.get("weekly_report_weekday", 6)) and now.hour >= int(config.get("daily_report_hour", 23)):
        iso = now.isocalendar()
        key = f"{iso.year}-W{iso.week}"
        if state.get("last_weekly_report") != key:
            start, end = period_bounds("week", now)
            stats = history_profit(symbol, config["magic"], start, end)
            send_telegram_message(config, format_report("MT5 \u672c\u5468\u76c8\u4e8f\u62a5\u8868", account, symbol, stats, start, end))
            state["last_weekly_report"] = key

    if config.get("notify_monthly_report", True) and now.day == int(config.get("monthly_report_day", 1)) and now.hour >= int(config.get("daily_report_hour", 23)):
        key = now.strftime("%Y-%m")
        if state.get("last_monthly_report") != key:
            start, end = period_bounds("month", now)
            stats = history_profit(symbol, config["magic"], start, end)
            send_telegram_message(config, format_report("MT5 \u672c\u6708\u76c8\u4e8f\u62a5\u8868", account, symbol, stats, start, end))
            state["last_monthly_report"] = key


def deal_net_profit(deal):
    return float(deal.profit) + float(getattr(deal, "commission", 0.0)) + float(getattr(deal, "swap", 0.0))


def closed_position_profit(symbol, magic, ticket, open_meta):
    now = datetime.now()
    open_time = int(open_meta.get("time", 0) or 0)
    start = datetime.fromtimestamp(open_time) - timedelta(hours=2) if open_time else now - timedelta(days=14)
    deals = mt5.history_deals_get(start, now) or []
    candidates = []
    match_ids = {
        str(ticket),
        str(open_meta.get("ticket", "")),
        str(open_meta.get("identifier", "")),
        str(open_meta.get("position_id", "")),
        str(open_meta.get("order", "")),
    }
    match_ids.discard("")
    match_ids.discard("0")
    for deal in deals:
        if deal.symbol != symbol or int(deal.magic) != int(magic):
            continue
        values = {
            str(getattr(deal, "position_id", "")),
            str(getattr(deal, "order", "")),
            str(getattr(deal, "ticket", "")),
        }
        if match_ids & values and deal.entry in (mt5.DEAL_ENTRY_OUT, mt5.DEAL_ENTRY_INOUT, mt5.DEAL_ENTRY_OUT_BY):
            candidates.append(deal)

    if not candidates and open_time:
        # Fallback: when a broker does not preserve position_id, use the first matching close after the known open time.
        candidates = [
            deal
            for deal in deals
            if deal.symbol == symbol
            and int(deal.magic) == int(magic)
            and int(getattr(deal, "time", 0)) >= open_time
            and deal.entry in (mt5.DEAL_ENTRY_OUT, mt5.DEAL_ENTRY_INOUT, mt5.DEAL_ENTRY_OUT_BY)
        ]

    profit = sum(float(deal.profit) for deal in candidates)
    commission = sum(float(getattr(deal, "commission", 0.0)) for deal in candidates)
    swap = sum(float(getattr(deal, "swap", 0.0)) for deal in candidates)
    return {
        "profit": round(profit + commission + swap, 2),
        "gross_profit": round(profit, 2),
        "commission": round(commission, 2),
        "swap": round(swap, 2),
        "deals": len(candidates),
    }


def notify_position_events(config, account, symbol, current_positions, state):
    known_open = set(str(ticket) for ticket in state.get("open_position_tickets", []))
    current = {str(pos.ticket): pos for pos in current_positions}
    open_meta = state.get("open_position_meta", {})

    for ticket, pos in current.items():
        open_meta[ticket] = {
            "ticket": int(pos.ticket),
            "identifier": int(getattr(pos, "identifier", 0) or 0),
            "position_id": int(getattr(pos, "identifier", 0) or 0),
            "time": int(getattr(pos, "time", 0) or 0),
            "order": int(getattr(pos, "ticket", 0) or 0),
            "price_open": float(pos.price_open),
            "volume": float(pos.volume),
            "type": int(pos.type),
        }
        if ticket not in known_open and config.get("notify_on_order", True):
            side = "BUY" if pos.type == mt5.POSITION_TYPE_BUY else "SELL"
            send_telegram_message(
                config,
                "MT5 \u5f00\u5355\u901a\u77e5\n"
                f"\u8d26\u53f7: {account.login} / {account.server} / {account_mode_label(account)}\n"
                f"\u54c1\u79cd: {symbol}\n"
                f"\u65b9\u5411: {side}\n"
                f"\u624b\u6570: {pos.volume}\n"
                f"\u5f00\u4ed3\u4ef7: {pos.price_open}\n"
                f"\u5355\u53f7: {ticket}",
            )

    closed = known_open - set(current.keys())
    for ticket in closed:
        if config.get("notify_on_close", True):
            pnl = closed_position_profit(symbol, config["magic"], ticket, open_meta.get(ticket, {}))
            send_telegram_message(
                config,
                "MT5 \u5e73\u4ed3/\u5355\u5b50\u7ed3\u675f\n"
                f"\u8d26\u53f7: {account.login} / {account.server} / {account_mode_label(account)}\n"
                f"\u54c1\u79cd: {symbol}\n"
                f"\u5355\u53f7: {ticket}\n"
                f"\u51c0\u76c8\u4e8f: {pnl['profit']:.2f}\n"
                f"\u6bdb\u76c8\u4e8f: {pnl['gross_profit']:.2f} | \u624b\u7eed\u8d39: {pnl['commission']:.2f} | \u5e93\u5b58\u8d39: {pnl['swap']:.2f}\n"
                f"\u5339\u914d\u6210\u4ea4: {pnl['deals']}",
            )
        open_meta.pop(ticket, None)

    state["open_position_tickets"] = sorted(current.keys())
    state["open_position_meta"] = {ticket: open_meta[ticket] for ticket in current.keys() if ticket in open_meta}


def spread_guard(config, symbol_info):
    spread = int(symbol_info.spread)
    max_spread = int(config.get("max_spread_points", 80))
    if spread > max_spread:
        raise RuntimeError(f"\u70b9\u5dee\u8fc7\u9ad8: {spread} > \u6700\u5927 {max_spread}")
    return spread


def timeframe_from_config(config):
    name = str(config.get("trend_timeframe", "M15")).upper()
    return {
        "M5": mt5.TIMEFRAME_M5,
        "M15": mt5.TIMEFRAME_M15,
        "M30": mt5.TIMEFRAME_M30,
        "H1": mt5.TIMEFRAME_H1,
    }.get(name, mt5.TIMEFRAME_M15)


def timeframe_by_name(name):
    return {
        "M5": mt5.TIMEFRAME_M5,
        "M15": mt5.TIMEFRAME_M15,
        "M30": mt5.TIMEFRAME_M30,
        "H1": mt5.TIMEFRAME_H1,
        "H4": mt5.TIMEFRAME_H4,
    }.get(str(name).upper(), mt5.TIMEFRAME_H1)


def in_blocked_trading_window(config, now=None):
    if not config.get("news_filter_enabled", True):
        return False, ""
    now = now or datetime.now()
    current = now.hour * 60 + now.minute
    for window in config.get("blocked_trading_windows", []):
        try:
            start_text, end_text = str(window).split("-", 1)
            sh, sm = [int(part) for part in start_text.split(":", 1)]
            eh, em = [int(part) for part in end_text.split(":", 1)]
            start = sh * 60 + sm
            end = eh * 60 + em
            if start <= current <= end:
                return True, f"\u65b0\u95fb/\u9ad8\u6ce2\u52a8\u65f6\u95f4\u7a97 {window}"
        except Exception:
            continue
    return False, ""


def in_time_windows(windows, now=None):
    now = now or datetime.now()
    current = now.hour * 60 + now.minute
    for window in windows or []:
        try:
            start_text, end_text = str(window).split("-", 1)
            sh, sm = [int(part) for part in start_text.split(":", 1)]
            eh, em = [int(part) for part in end_text.split(":", 1)]
            start = sh * 60 + sm
            end = eh * 60 + em
            if start <= end and start <= current <= end:
                return True, str(window)
            if start > end and (current >= start or current <= end):
                return True, str(window)
        except Exception:
            continue
    return False, ""


def session_quality(config, now=None):
    if not config.get("session_quality_filter_enabled", True):
        return 5, "\u65f6\u6bb5\u8fc7\u6ee4\u5173\u95ed"
    ok, window = in_time_windows(config.get("preferred_trading_windows", []), now)
    if ok:
        return 8, f"\u4f18\u9009\u65f6\u6bb5 {window}"
    return -8, "\u975e\u4f18\u9009\u65f6\u6bb5"


def interest_risk(symbol, config, now=None):
    if not config.get("interest_filter_enabled", True):
        return 0, "\u5229\u606f\u8fc7\u6ee4\u5173\u95ed"
    now = now or datetime.now()
    risk = 0
    reasons = []
    if config.get("avoid_triple_swap_day", True) and now.weekday() == 2 and now.hour >= 20:
        risk -= 8
        reasons.append("\u5468\u4e09\u9694\u591c\u8d39\u98ce\u9669")
    if str(symbol).upper().endswith("JPY") and now.hour < 6:
        risk -= 4
        reasons.append("\u4e9a\u76d8\u65e9\u6bb5\u6d41\u52a8\u6027\u4f4e")
    return risk, " ".join(reasons) if reasons else "\u5229\u606f/\u9694\u591c\u8d39\u98ce\u9669\u6b63\u5e38"


def reward_risk_ok(config):
    sl = max(0.00001, float(config.get("sl_price_distance", 3.0)))
    tp = float(config.get("tp_price_distance", 6.0))
    ratio = tp / sl
    return ratio >= float(config.get("min_reward_risk_ratio", 1.5)), ratio


def macd_snapshot(closes, fast_period=12, slow_period=26, signal_period=9):
    if len(closes) < slow_period + signal_period + 5:
        return 0.0, 0.0, 0.0
    macd_line = []
    for end in range(slow_period, len(closes) + 1):
        window = closes[:end]
        macd_line.append(ema_values(window[-fast_period * 3 :], fast_period) - ema_values(window[-slow_period * 3 :], slow_period))
    signal_line = ema_values(macd_line[-signal_period * 3 :], signal_period)
    macd_value = macd_line[-1]
    hist = macd_value - signal_line
    prev_hist = macd_line[-2] - ema_values(macd_line[-signal_period * 3 - 1 : -1], signal_period) if len(macd_line) > signal_period + 1 else hist
    return macd_value, signal_line, hist - prev_hist


def bollinger_snapshot(closes, period=20, multiplier=2.0):
    if len(closes) < period:
        close = closes[-1]
        return close, close, close
    recent = closes[-period:]
    middle = sum(recent) / period
    variance = sum((value - middle) ** 2 for value in recent) / period
    width = math.sqrt(variance) * multiplier
    return middle - width, middle, middle + width


def support_resistance_levels(rates, lookback=60):
    recent = rates[-min(len(rates), lookback) :]
    support = min(float(rate["low"]) for rate in recent)
    resistance = max(float(rate["high"]) for rate in recent)
    return support, resistance


def analyst_market_regime(rates, closes, ma5, ma20, ma60, atr, config):
    support, resistance = support_resistance_levels(rates)
    range_width = max(0.00001, resistance - support)
    min_atr = float(config.get("min_atr_price_distance", 1.0))
    trend_gap = abs(ma20 - ma60)
    if ma5 > ma20 > ma60 and trend_gap >= max(float(config.get("min_ema_gap", 2.0)), atr * 0.30):
        return "单边多头", support, resistance
    if ma5 < ma20 < ma60 and trend_gap >= max(float(config.get("min_ema_gap", 2.0)), atr * 0.30):
        return "单边空头", support, resistance
    if atr < min_atr or range_width <= max(min_atr * 3.0, atr * 2.5):
        return "窄幅震荡", support, resistance
    return "宽幅震荡", support, resistance


def analyst_filter(symbol, config, rates, signal, rr_ratio, breakout_ok):
    if not config.get("analyst_filter_enabled", True):
        return {
            "ok": True,
            "reason": "顶级分析师过滤关闭",
            "confluence_count": 0,
            "trade_plan": "分析师过滤关闭",
        }
    if signal not in ("buy", "sell") or rates is None or len(rates) < 90:
        return {
            "ok": False,
            "reason": "无有效方向或K线不足",
            "confluence_count": 0,
            "trade_plan": "观望：等待方向和K线数据完整",
        }

    closes = [float(rate["close"]) for rate in rates]
    close = closes[-1]
    ma5 = sum(closes[-5:]) / 5
    ma20 = sum(closes[-20:]) / 20
    ma60 = sum(closes[-60:]) / 60
    rsi = rsi_value(closes)
    atr = atr_value(rates)
    macd_value, macd_signal, macd_hist_delta = macd_snapshot(closes)
    bb_low, bb_mid, bb_high = bollinger_snapshot(closes)
    regime, support, resistance = analyst_market_regime(rates, closes, ma5, ma20, ma60, atr, config)
    blocked_news, blocked_news_window = in_blocked_trading_window(config)
    preferred_session, preferred_window = in_time_windows(config.get("preferred_trading_windows", []))
    interest_delta, interest_reason = interest_risk(symbol, config)

    ma_ok = (signal == "buy" and ma5 > ma20 > ma60) or (signal == "sell" and ma5 < ma20 < ma60)
    macd_ok = (signal == "buy" and macd_value > macd_signal and macd_hist_delta >= 0) or (
        signal == "sell" and macd_value < macd_signal and macd_hist_delta <= 0
    )
    rsi_ok = (signal == "buy" and 52 <= rsi <= 68) or (signal == "sell" and 32 <= rsi <= 48)
    boll_ok = (signal == "buy" and bb_mid <= close <= bb_high) or (signal == "sell" and bb_low <= close <= bb_mid)
    technical_hits = sum(1 for item in (ma_ok, macd_ok, rsi_ok, boll_ok) if item)
    technical_ok = technical_hits >= 3

    macro_hits = sum(1 for item in (not blocked_news, preferred_session, interest_delta >= 0) if item)
    macro_ok = macro_hits >= 2

    previous_high = max(float(rate["high"]) for rate in rates[-31:-1])
    previous_low = min(float(rate["low"]) for rate in rates[-31:-1])
    near_support = close <= support + max(atr * 0.8, float(config.get("sl_price_distance", 3.0)) * 0.35)
    near_resistance = close >= resistance - max(atr * 0.8, float(config.get("sl_price_distance", 3.0)) * 0.35)
    structure_buy = close > previous_high or near_support
    structure_sell = close < previous_low or near_resistance
    structure_ok = breakout_ok and ((signal == "buy" and structure_buy) or (signal == "sell" and structure_sell))

    groups = [
        ("技术共振", technical_ok, f"MA={'OK' if ma_ok else 'NO'} MACD={'OK' if macd_ok else 'NO'} RSI={'OK' if rsi_ok else 'NO'} BOLL={'OK' if boll_ok else 'NO'}"),
        ("宏观/时段共振", macro_ok, f"新闻={'OK' if not blocked_news else blocked_news_window} 时段={preferred_window if preferred_session else '非优选'} 利息={interest_reason}"),
        ("结构共振", structure_ok, f"支撑={support:.2f} 压力={resistance:.2f} 高低点={'OK' if structure_ok else 'NO'}"),
    ]
    confluence_count = sum(1 for _, ok, _ in groups if ok)
    min_groups = int(config.get("analyst_min_confluence_groups", 2))
    trend_ok = regime in ("单边多头", "单边空头") and ((signal == "buy" and regime == "单边多头") or (signal == "sell" and regime == "单边空头"))
    rr_ok = rr_ratio >= float(config.get("min_reward_risk_ratio", 2.0))
    ok = confluence_count >= min_groups and trend_ok and rr_ok
    if regime in ("窄幅震荡", "宽幅震荡") and not config.get("allow_range_trading", False):
        ok = False

    entry = close
    sl_dist = float(config.get("sl_price_distance", 3.0))
    tp_dist = float(config.get("tp_price_distance", 6.0))
    if signal == "buy":
        sl = entry - sl_dist
        tp1 = entry + tp_dist * 0.5
        tp2 = entry + tp_dist
        direction_text = "做多"
    else:
        sl = entry + sl_dist
        tp1 = entry - tp_dist * 0.5
        tp2 = entry - tp_dist
        direction_text = "做空"

    group_text = "；".join(f"{name}:{'通过' if ok_item else '未过'}({detail})" for name, ok_item, detail in groups)
    if not trend_ok:
        reason = f"{regime}不允许开仓，只观望趋势单"
    elif not rr_ok:
        reason = f"盈亏比不足 {rr_ratio:.2f} < {float(config.get('min_reward_risk_ratio', 2.0)):.2f}"
    elif confluence_count < min_groups:
        reason = f"共振不足 {confluence_count}/{min_groups}"
    else:
        reason = f"共振通过 {confluence_count}/3"
    trade_plan = (
        f"当前行情定性｜{regime}｜支撑位｜{support:.2f}｜压力位｜{resistance:.2f}｜"
        f"多空方向｜{direction_text if ok else '观望'}｜入场区间｜{entry:.2f}｜止损点位｜{sl:.2f}｜"
        f"止盈目标｜TP1 {tp1:.2f} / TP2 {tp2:.2f}｜盈亏比｜{rr_ratio:.2f}:1｜"
        f"胜率预估｜以模拟胜率为准｜操作建议｜{direction_text if ok else '观望'}"
    )
    return {
        "ok": ok,
        "reason": reason,
        "market_regime_detail": regime,
        "confluence_count": confluence_count,
        "confluence_required": min_groups,
        "technical_confluence": technical_ok,
        "macro_confluence": macro_ok,
        "structure_confluence": structure_ok,
        "confluence_detail": group_text,
        "support": round(support, 2),
        "resistance": round(resistance, 2),
        "entry": round(entry, 2),
        "stop_loss": round(sl, 2),
        "take_profit_1": round(tp1, 2),
        "take_profit_2": round(tp2, 2),
        "trade_plan": trade_plan,
    }


def daily_loss_guard(config, today_stats):
    if not config.get("daily_loss_limit_enabled", True):
        return True, "\u6bcf\u65e5\u4e8f\u635f\u9650\u5236\u5173\u95ed"
    losses = int(today_stats.get("losses", 0))
    limit = int(config.get("max_daily_losing_trades", 3))
    if losses >= limit:
        return False, f"\u4eca\u65e5\u4e8f\u635f {losses} \u5355 >= \u4e0a\u9650 {limit}\uff0c\u505c\u6b62\u5f53\u5929\u65b0\u5f00\u5355"
    return True, f"\u4eca\u65e5\u4e8f\u635f {losses}/{limit}"


def simulate_recent_signal(symbol, config, signal):
    if not config.get("simulation_gate_enabled", True):
        return {"ok": True, "win_rate": 0.0, "trades": 0, "reason": "\u6a21\u62df\u80dc\u7387\u95e8\u69db\u5173\u95ed"}
    if signal not in ("buy", "sell"):
        return {"ok": False, "win_rate": 0.0, "trades": 0, "reason": "\u65e0\u4fe1\u53f7\uff0c\u4e0d\u505a\u6a21\u62df"}
    lookback = int(config.get("simulation_lookback_bars", 500))
    rates = mt5.copy_rates_from_pos(symbol, timeframe_from_config(config), 0, max(120, lookback))
    if rates is None or len(rates) < 120:
        return {"ok": False, "win_rate": 0.0, "trades": 0, "reason": "\u6a21\u62df\u6570\u636e\u4e0d\u8db3"}

    sl_distance = float(config.get("sl_price_distance", 3.0))
    tp_distance = float(config.get("tp_price_distance", 6.0))
    results = []
    max_hold = 16
    min_gap = float(config.get("min_ema_gap", 2.0))
    min_momentum = float(config.get("min_momentum_points", 1.0))
    buy_min = float(config.get("rsi_buy_min", 52))
    buy_max = float(config.get("rsi_buy_max", 66))
    sell_min = float(config.get("rsi_sell_min", 34))
    sell_max = float(config.get("rsi_sell_max", 48))

    # Replay only historical candles that met the same style of setup as the current signal.
    for index in range(90, len(rates) - max_hold - 1):
        closes = [float(rate["close"]) for rate in rates[: index + 1]]
        fast = ema_values(closes[-60:], 20)
        slow = ema_values(closes[-100:], 50)
        ema_gap = abs(fast - slow)
        rsi = rsi_value(closes)
        momentum_3 = closes[-1] - closes[-4]
        momentum_8 = closes[-1] - closes[-9]
        candle_up_count = sum(1 for j in range(len(closes) - 3, len(closes)) if closes[j] > closes[j - 1])
        candle_down_count = sum(1 for j in range(len(closes) - 3, len(closes)) if closes[j] < closes[j - 1])
        historical_signal = None
        if ema_gap >= min_gap and fast > slow and buy_min <= rsi <= buy_max and momentum_3 >= min_momentum and momentum_8 > 0 and candle_up_count >= 2:
            historical_signal = "buy"
        elif ema_gap >= min_gap and fast < slow and sell_min <= rsi <= sell_max and momentum_3 <= -min_momentum and momentum_8 < 0 and candle_down_count >= 2:
            historical_signal = "sell"
        if historical_signal != signal:
            continue

        close = float(rates[index]["close"])
        future = rates[index + 1 : index + max_hold + 1]
        if signal == "buy":
            tp = close + tp_distance
            sl = close - sl_distance
            result = None
            for bar in future:
                low = float(bar["low"])
                high = float(bar["high"])
                if low <= sl:
                    result = "loss"
                    break
                if high >= tp:
                    result = "win"
                    break
        else:
            tp = close - tp_distance
            sl = close + sl_distance
            result = None
            for bar in future:
                low = float(bar["low"])
                high = float(bar["high"])
                if high >= sl:
                    result = "loss"
                    break
                if low <= tp:
                    result = "win"
                    break
        if result == "win":
            results.append(float(tp_distance))
        elif result == "loss":
            results.append(-float(sl_distance))

    wins = sum(1 for value in results if value > 0)
    losses = sum(1 for value in results if value < 0)
    trades = len(results)
    win_rate = round((wins / trades) * 100, 2) if trades else 0.0
    gross_profit = sum(value for value in results if value > 0)
    gross_loss = abs(sum(value for value in results if value < 0))
    profit_factor = round(gross_profit / gross_loss, 2) if gross_loss > 0 else (99.0 if gross_profit > 0 else 0.0)
    expectancy = round(sum(results) / trades, 2) if trades else 0.0
    max_consecutive_losses = 0
    current_losses = 0
    for value in results:
        if value < 0:
            current_losses += 1
            max_consecutive_losses = max(max_consecutive_losses, current_losses)
        else:
            current_losses = 0
    recent_count = int(config.get("simulation_recent_trades", 20))
    recent = results[-recent_count:] if recent_count > 0 else results
    recent_wins = sum(1 for value in recent if value > 0)
    recent_win_rate = round((recent_wins / len(recent)) * 100, 2) if recent else 0.0

    required = float(config.get("simulation_required_win_rate", 95.0))
    minimum = int(config.get("simulation_min_trades", 20))
    min_pf = float(config.get("simulation_min_profit_factor", 2.0))
    min_expectancy = float(config.get("simulation_min_expectancy", 0.5))
    max_sim_losses = int(config.get("simulation_max_consecutive_losses", 2))
    min_recent_wr = float(config.get("simulation_recent_min_win_rate", 90.0))
    if trades < minimum:
        return {"ok": False, "win_rate": win_rate, "trades": trades, "wins": wins, "losses": losses, "profit_factor": profit_factor, "expectancy": expectancy, "max_consecutive_losses": max_consecutive_losses, "recent_win_rate": recent_win_rate, "reason": f"\u540c\u7c7b\u4fe1\u53f7\u6a21\u62df\u6837\u672c\u4e0d\u8db3 {trades}/{minimum}"}
    checks = [
        (win_rate >= required, f"\u80dc\u7387 {win_rate:.2f}%/{required:.2f}%"),
        (profit_factor >= min_pf, f"PF {profit_factor:.2f}/{min_pf:.2f}"),
        (expectancy >= min_expectancy, f"\u671f\u671b {expectancy:.2f}/{min_expectancy:.2f}"),
        (max_consecutive_losses <= max_sim_losses, f"\u6700\u5927\u8fde\u4e8f {max_consecutive_losses}/{max_sim_losses}"),
        (recent_win_rate >= min_recent_wr, f"\u8fd1{len(recent)}\u5355\u80dc\u7387 {recent_win_rate:.2f}%/{min_recent_wr:.2f}%"),
    ]
    ok = all(item[0] for item in checks)
    reason = "\u6a21\u62df\u901a\u8fc7 " if ok else "\u6a21\u62df\u672a\u901a\u8fc7 "
    reason += " | ".join(item[1] for item in checks)
    return {
        "ok": ok,
        "win_rate": win_rate,
        "trades": trades,
        "wins": wins,
        "losses": losses,
        "profit_factor": profit_factor,
        "expectancy": expectancy,
        "max_consecutive_losses": max_consecutive_losses,
        "recent_win_rate": recent_win_rate,
        "reason": reason,
    }


def sentiment_score(symbol, signal, rsi, momentum_3, momentum_8, candle_up_count, candle_down_count):
    if signal is None:
        return 0, "\u65e0\u60c5\u7eea\u65b9\u5411"
    if signal == "buy":
        aligned = rsi >= 52 and momentum_3 > 0 and momentum_8 > 0 and candle_up_count >= 2
        overheated = rsi > 70
    else:
        aligned = rsi <= 48 and momentum_3 < 0 and momentum_8 < 0 and candle_down_count >= 2
        overheated = rsi < 30
    if aligned and not overheated:
        return 12, "\u5e02\u573a\u60c5\u7eea\u540c\u5411"
    if overheated:
        return -10, "\u60c5\u7eea\u8fc7\u70ed/\u8fc7\u51b7\uff0c\u9632\u8ffd\u5355"
    return -6, "\u60c5\u7eea\u4e0d\u4e00\u81f4"


def confirm_multi_timeframe(symbol, config, signal):
    if not config.get("multi_timeframe_confirm", True) or signal is None:
        return True, "\u4e0d\u9700\u8981\u591a\u5468\u671f\u786e\u8ba4"
    rates = mt5.copy_rates_from_pos(symbol, timeframe_by_name(config.get("confirm_timeframe", "H1")), 0, 80)
    if rates is None or len(rates) < 50:
        return False, "\u591a\u5468\u671f\u6570\u636e\u4e0d\u8db3"
    closes = [float(rate["close"]) for rate in rates]

    def ema(values, period):
        alpha = 2 / (period + 1)
        current = values[0]
        for value in values[1:]:
            current = alpha * value + (1 - alpha) * current
        return current

    fast = ema(closes[-40:], 20)
    slow = ema(closes[-70:], 50)
    if signal == "buy" and fast > slow:
        return True, f"H1\u786e\u8ba4BUY EMA20={fast:.2f}>EMA50={slow:.2f}"
    if signal == "sell" and fast < slow:
        return True, f"H1\u786e\u8ba4SELL EMA20={fast:.2f}<EMA50={slow:.2f}"
    return False, f"H1\u4e0d\u540c\u5411 EMA20={fast:.2f} EMA50={slow:.2f}"


def confirm_four_layer_timeframes(symbol, config, signal):
    if not config.get("four_layer_confirm_enabled", True) or signal is None:
        return True, "\u56db\u5c42\u5468\u671f\u786e\u8ba4\u5173\u95ed"
    checks = [("D1", mt5.TIMEFRAME_D1), ("H4", mt5.TIMEFRAME_H4), ("H1", mt5.TIMEFRAME_H1), ("M15", mt5.TIMEFRAME_M15)]
    details = []
    for name, timeframe in checks:
        rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, 90)
        if rates is None or len(rates) < 60:
            return False, f"{name}\u6570\u636e\u4e0d\u8db3"
        closes = [float(rate["close"]) for rate in rates]
        fast = ema_values(closes[-50:], 20)
        slow = ema_values(closes[-80:], 50)
        ok = fast > slow if signal == "buy" else fast < slow
        details.append(f"{name}:{'OK' if ok else 'NO'}")
        if not ok:
            return False, "\u56db\u5c42\u5468\u671f\u672a\u5171\u632f " + " ".join(details)
    return True, "\u56db\u5c42\u5468\u671f\u5171\u632f " + " ".join(details)


def ema_values(values, period):
    alpha = 2 / (period + 1)
    current = values[0]
    for value in values[1:]:
        current = alpha * value + (1 - alpha) * current
    return current


def rsi_value(closes, period=14):
    deltas = [closes[i] - closes[i - 1] for i in range(len(closes) - period, len(closes))]
    gains = [delta for delta in deltas if delta > 0]
    losses = [-delta for delta in deltas if delta < 0]
    avg_gain = sum(gains) / period if gains else 0.00001
    avg_loss = sum(losses) / period if losses else 0.00001
    return 100 - (100 / (1 + (avg_gain / avg_loss)))


def atr_value(rates, period=14):
    ranges = []
    start = max(1, len(rates) - period)
    for index in range(start, len(rates)):
        high = float(rates[index]["high"])
        low = float(rates[index]["low"])
        prev_close = float(rates[index - 1]["close"])
        ranges.append(max(high - low, abs(high - prev_close), abs(low - prev_close)))
    return sum(ranges) / len(ranges) if ranges else 0.0


def breakout_quality(rates, signal, atr):
    if len(rates) < 25 or atr <= 0:
        return True, "\u7a81\u7834\u6570\u636e\u4e0d\u8db3"
    close = float(rates[-1]["close"])
    previous_high = max(float(rate["high"]) for rate in rates[-21:-1])
    previous_low = min(float(rate["low"]) for rate in rates[-21:-1])
    candle_body = abs(float(rates[-1]["close"]) - float(rates[-1]["open"]))
    if signal == "buy" and close > previous_high and candle_body < atr * 0.35:
        return False, "\u7591\u4f3c\u5047\u7a81\u7834BUY"
    if signal == "sell" and close < previous_low and candle_body < atr * 0.35:
        return False, "\u7591\u4f3c\u5047\u7a81\u7834SELL"
    return True, "\u7a81\u7834\u8d28\u91cf\u6b63\u5e38"


def volume_quality(rates, config):
    if not config.get("volume_filter_enabled", True) or len(rates) < 25:
        return 0, "\u91cf\u80fd\u8fc7\u6ee4\u5173\u95ed/\u6570\u636e\u4e0d\u8db3"
    current = float(rates[-1]["tick_volume"])
    avg = sum(float(rate["tick_volume"]) for rate in rates[-21:-1]) / 20
    ratio = current / avg if avg > 0 else 0
    required = float(config.get("volume_breakout_multiplier", 1.3))
    prev = float(rates[-2]["tick_volume"])
    if ratio >= required and current >= prev * 0.8:
        return 10, f"\u91cf\u80fd\u786e\u8ba4 {ratio:.2f}x"
    if current > avg * 2.2 and prev < avg * 0.8:
        return -15, f"\u8109\u51b2\u653e\u91cf\u7591\u4f3c\u8bf1\u5355 {ratio:.2f}x"
    return -12, f"\u65e0\u91cf\u7a81\u7834 {ratio:.2f}x<{required:.2f}x"


def chip_zone_quality(rates, signal, config):
    if not config.get("chip_filter_enabled", True) or len(rates) < 80 or signal is None:
        return 0, "\u7b79\u7801\u8fc7\u6ee4\u5173\u95ed/\u6570\u636e\u4e0d\u8db3"
    recent = rates[-80:]
    close = float(rates[-1]["close"])
    weighted_price = sum(float(rate["close"]) * max(1.0, float(rate["tick_volume"])) for rate in recent)
    total_volume = sum(max(1.0, float(rate["tick_volume"])) for rate in recent)
    vwap = weighted_price / total_volume if total_volume else close
    high = max(float(rate["high"]) for rate in recent)
    low = min(float(rate["low"]) for rate in recent)
    if signal == "buy" and close > vwap and close > (low + (high - low) * 0.45):
        return 8, f"\u7ad9\u4e0a\u7b79\u7801\u4e2d\u5fc3 VWAP={vwap:.2f}"
    if signal == "sell" and close < vwap and close < (low + (high - low) * 0.55):
        return 8, f"\u8dcc\u7834\u7b79\u7801\u4e2d\u5fc3 VWAP={vwap:.2f}"
    return -10, f"\u7b79\u7801\u538b\u529b/\u652f\u6491\u672a\u7a81\u7834 VWAP={vwap:.2f}"


def order_book_quality(symbol, signal, config):
    if not config.get("order_book_filter_enabled", True) or signal is None:
        return 0, "\u76d8\u53e3\u8fc7\u6ee4\u5173\u95ed"
    try:
        mt5.market_book_add(symbol)
        book = mt5.market_book_get(symbol) or []
    except Exception:
        book = []
    if not book:
        return 0, "\u65e0\u76d8\u53e3\u6570\u636e"
    bid_volume = sum(float(item.volume) for item in book if item.type in (mt5.BOOK_TYPE_BUY, mt5.BOOK_TYPE_BUY_MARKET))
    ask_volume = sum(float(item.volume) for item in book if item.type in (mt5.BOOK_TYPE_SELL, mt5.BOOK_TYPE_SELL_MARKET))
    threshold = float(config.get("book_imbalance_threshold", 1.2))
    if ask_volume <= 0 or bid_volume <= 0:
        return 0, "\u76d8\u53e3\u6570\u636e\u4e0d\u5b8c\u6574"
    ratio = bid_volume / ask_volume
    if signal == "buy" and ratio >= threshold:
        return 6, f"\u76d8\u53e3\u4e70\u76d8\u5360\u4f18 {ratio:.2f}"
    if signal == "sell" and ratio <= 1 / threshold:
        return 6, f"\u76d8\u53e3\u5356\u76d8\u5360\u4f18 {ratio:.2f}"
    return -8, f"\u76d8\u53e3\u4e0d\u652f\u6301 {ratio:.2f}"


def score_signal(symbol, config):
    rates = mt5.copy_rates_from_pos(symbol, timeframe_from_config(config), 0, 120)
    if rates is None or len(rates) < 90:
        return {"symbol": symbol, "signal": None, "score": 0, "reason": "\u6570\u636e\u4e0d\u8db3", "market_state": "\u672a\u77e5"}

    closes = [float(rate["close"]) for rate in rates]
    fast = ema_values(closes[-60:], 20)
    slow = ema_values(closes[-100:], 50)
    ema_gap = abs(fast - slow)
    rsi = rsi_value(closes)
    atr = atr_value(rates)
    momentum_3 = closes[-1] - closes[-4]
    momentum_8 = closes[-1] - closes[-9]
    candle_up_count = sum(1 for i in range(len(closes) - 3, len(closes)) if closes[i] > closes[i - 1])
    candle_down_count = sum(1 for i in range(len(closes) - 3, len(closes)) if closes[i] < closes[i - 1])
    min_gap = float(config.get("min_ema_gap", 2.0))
    min_momentum = float(config.get("min_momentum_points", 1.0))
    min_atr = float(config.get("min_atr_price_distance", 1.0))

    market_state = "\u8d8b\u52bf" if ema_gap >= max(min_gap, atr * 0.35) else "\u9707\u8361"
    signal = None
    score = 0
    reasons = [f"\u5e02\u573a={market_state}", f"EMA\u5dee={ema_gap:.2f}", f"RSI={rsi:.1f}", f"ATR={atr:.2f}", f"\u52a8\u91cf={momentum_3:.2f}"]

    buy_min = float(config.get("rsi_buy_min", 52))
    buy_max = float(config.get("rsi_buy_max", 66))
    sell_min = float(config.get("rsi_sell_min", 34))
    sell_max = float(config.get("rsi_sell_max", 48))

    if fast > slow:
        signal = "buy"
        score += 25
        if buy_min <= rsi <= buy_max:
            score += 25
        if momentum_3 >= min_momentum and momentum_8 > 0:
            score += 20
        if candle_up_count >= 2:
            score += 10
    elif fast < slow:
        signal = "sell"
        score += 25
        if sell_min <= rsi <= sell_max:
            score += 25
        if momentum_3 <= -min_momentum and momentum_8 < 0:
            score += 20
        if candle_down_count >= 2:
            score += 10

    if market_state == "\u8d8b\u52bf":
        score += 10
    if atr >= min_atr:
        score += 5
    else:
        reasons.append("\u6ce2\u52a8\u4e0d\u8db3")
    if config.get("volatility_filter_enabled", True):
        max_atr = float(config.get("max_atr_price_distance", 15.0))
        if atr > max_atr:
            score = min(score, 65)
            reasons.append(f"\u6ce2\u52a8\u8fc7\u5927 ATR={atr:.2f}>{max_atr}")

    breakout_ok, breakout_reason = breakout_quality(rates, signal, atr)
    reasons.append(breakout_reason)
    if breakout_ok:
        score += 5
    elif config.get("fake_breakout_filter_enabled", True):
        score = min(score, 60)

    volume_delta, volume_reason = volume_quality(rates, config)
    score += volume_delta
    reasons.append(volume_reason)

    chip_delta, chip_reason = chip_zone_quality(rates, signal, config)
    score += chip_delta
    reasons.append(chip_reason)

    book_delta, book_reason = order_book_quality(symbol, signal, config)
    score += book_delta
    reasons.append(book_reason)

    if config.get("market_state_filter_enabled", True) and market_state == "\u9707\u8361" and not config.get("allow_choppy_market", False):
        score = min(score, 70)
        reasons.append("\u9707\u8361\u5e02\u573a\u5df2\u964d\u5206")

    if config.get("sentiment_filter_enabled", True):
        sentiment_delta, sentiment_reason = sentiment_score(symbol, signal, rsi, momentum_3, momentum_8, candle_up_count, candle_down_count)
        score += sentiment_delta
        reasons.append(sentiment_reason)

    session_delta, session_reason = session_quality(config)
    score += session_delta
    reasons.append(session_reason)

    interest_delta, interest_reason = interest_risk(symbol, config)
    score += interest_delta
    reasons.append(interest_reason)

    rr_ok, rr_ratio = reward_risk_ok(config)
    reasons.append(f"\u76c8\u4e8f\u6bd4={rr_ratio:.2f}")
    if rr_ok:
        score += 6
    else:
        score = min(score, 60)
        reasons.append("\u76c8\u4e8f\u6bd4\u4e0d\u8db3")

    analyst = analyst_filter(symbol, config, rates, signal, rr_ratio, breakout_ok)
    reasons.append(analyst.get("reason", ""))
    if not analyst.get("ok", True):
        score = min(score, 60)

    news_ok, news_window = in_time_windows(config.get("news_interest_windows", []))
    if config.get("news_filter_enabled", True) and news_ok:
        score = min(score, 60)
        reasons.append(f"\u65b0\u95fb/\u5229\u7387\u654f\u611f\u65f6\u7a97 {news_window}")

    if signal is None:
        score = 0
        reasons.append("\u65e0\u660e\u786e\u65b9\u5411")

    return {
        "symbol": symbol,
        "signal": signal,
        "score": max(0, min(100, int(score))),
        "reason": " ".join(reasons),
        "market_state": market_state,
        "ema_gap": round(ema_gap, 2),
        "rsi": round(rsi, 1),
        "atr": round(atr, 2),
        "momentum": round(momentum_3, 2),
        "sentiment": sentiment_reason if config.get("sentiment_filter_enabled", True) else "\u672a\u542f\u7528",
        "session_quality": session_reason,
        "interest_risk": interest_reason,
        "reward_risk_ratio": round(rr_ratio, 2),
        "volume_quality": volume_reason,
        "chip_quality": chip_reason,
        "order_book_quality": book_reason,
        "breakout_ok": breakout_ok,
        "analyst_ok": analyst.get("ok"),
        "analyst_reason": analyst.get("reason"),
        "analyst_market_regime": analyst.get("market_regime_detail"),
        "confluence_count": analyst.get("confluence_count"),
        "confluence_required": analyst.get("confluence_required"),
        "technical_confluence": analyst.get("technical_confluence"),
        "macro_confluence": analyst.get("macro_confluence"),
        "structure_confluence": analyst.get("structure_confluence"),
        "confluence_detail": analyst.get("confluence_detail"),
        "support": analyst.get("support"),
        "resistance": analyst.get("resistance"),
        "entry": analyst.get("entry"),
        "stop_loss": analyst.get("stop_loss"),
        "take_profit_1": analyst.get("take_profit_1"),
        "take_profit_2": analyst.get("take_profit_2"),
        "trade_plan": analyst.get("trade_plan"),
    }


def candidate_symbols(config):
    if not config.get("multi_symbol_enabled", True):
        return [str(config.get("symbol", SYMBOL)).upper()]
    symbols = [str(item).strip().upper() for item in config.get("symbol_candidates", []) if str(item).strip()]
    current = str(config.get("symbol", SYMBOL)).upper()
    return list(dict.fromkeys([current, *symbols]))


def choose_best_symbol(config):
    results = []
    for symbol in candidate_symbols(config):
        if not mt5.symbol_select(symbol, True):
            results.append({"symbol": symbol, "signal": None, "score": 0, "reason": "\u54c1\u79cd\u4e0d\u53ef\u7528", "market_state": "\u672a\u77e5"})
            continue
        info = mt5.symbol_info(symbol)
        tick = mt5.symbol_info_tick(symbol)
        if info is None or tick is None:
            results.append({"symbol": symbol, "signal": None, "score": 0, "reason": "\u65e0\u884c\u60c5", "market_state": "\u672a\u77e5"})
            continue
        try:
            spread_guard(config, info)
            analysis = score_signal(symbol, config)
            analysis["spread_points"] = int(info.spread)
            results.append(analysis)
        except Exception as exc:
            results.append({"symbol": symbol, "signal": None, "score": 0, "reason": str(exc), "market_state": "\u672a\u77e5", "spread_points": int(getattr(info, "spread", 0))})
    if not results:
        fallback = str(config.get("symbol", SYMBOL)).upper()
        return {"symbol": fallback, "signal": None, "score": 0, "reason": "\u6ca1\u6709\u5019\u9009\u54c1\u79cd", "market_state": "\u672a\u77e5"}, []
    if config.get("auto_switch_symbol_enabled", False):
        best = max(results, key=lambda item: (int(item.get("score", 0)), 1 if item.get("signal") else 0))
    else:
        primary = str(config.get("symbol", SYMBOL)).upper()
        best = next((item for item in results if item.get("symbol") == primary), results[0])
    return best, results


def calculate_signal(symbol, config):
    rates = mt5.copy_rates_from_pos(symbol, timeframe_from_config(config), 0, 100)
    if rates is None or len(rates) < 60:
        return None, "\u6570\u636e\u4e0d\u8db3"

    closes = [float(rate["close"]) for rate in rates]

    def ema(values, period):
        alpha = 2 / (period + 1)
        current = values[0]
        for value in values[1:]:
            current = alpha * value + (1 - alpha) * current
        return current

    fast = ema(closes[-50:], 20)
    slow = ema(closes[-90:], 50)
    ema_gap = abs(fast - slow)
    deltas = [closes[i] - closes[i - 1] for i in range(len(closes) - 14, len(closes))]
    gains = [delta for delta in deltas if delta > 0]
    losses = [-delta for delta in deltas if delta < 0]
    avg_gain = sum(gains) / 14 if gains else 0.00001
    avg_loss = sum(losses) / 14 if losses else 0.00001
    rsi = 100 - (100 / (1 + (avg_gain / avg_loss)))

    momentum_3 = closes[-1] - closes[-4]
    candle_up_count = sum(1 for i in range(len(closes) - 3, len(closes)) if closes[i] > closes[i - 1])
    candle_down_count = sum(1 for i in range(len(closes) - 3, len(closes)) if closes[i] < closes[i - 1])
    min_gap = float(config.get("min_ema_gap", 2.0))
    min_momentum = float(config.get("min_momentum_points", 1.0))
    buy_min = float(config.get("rsi_buy_min", 52))
    buy_max = float(config.get("rsi_buy_max", 66))
    sell_min = float(config.get("rsi_sell_min", 34))
    sell_max = float(config.get("rsi_sell_max", 48))

    if config.get("high_confidence_mode", True):
        if ema_gap < min_gap:
            return None, f"\u5747\u7ebf\u8ddd\u79bb\u4e0d\u591f EMA\u5dee={ema_gap:.2f} < {min_gap}"
        if fast > slow and buy_min <= rsi <= buy_max and momentum_3 >= min_momentum and candle_up_count >= 2:
            return "buy", f"\u9ad8\u7f6e\u4fe1BUY EMA\u5dee={ema_gap:.2f} RSI={rsi:.1f} \u52a8\u91cf={momentum_3:.2f}"
        if fast < slow and sell_min <= rsi <= sell_max and momentum_3 <= -min_momentum and candle_down_count >= 2:
            return "sell", f"\u9ad8\u7f6e\u4fe1SELL EMA\u5dee={ema_gap:.2f} RSI={rsi:.1f} \u52a8\u91cf={momentum_3:.2f}"
        return None, f"\u9ad8\u7f6e\u4fe1\u6761\u4ef6\u672a\u6ee1\u8db3 EMA\u5dee={ema_gap:.2f} RSI={rsi:.1f} \u52a8\u91cf={momentum_3:.2f}"

    if fast > slow and 50 <= rsi <= 72:
        return "buy", f"EMA20>EMA50 RSI={rsi:.1f}"
    if fast < slow and 28 <= rsi <= 50:
        return "sell", f"EMA20<EMA50 RSI={rsi:.1f}"
    return None, f"\u65e0\u4fe1\u53f7 EMA20={fast:.2f} EMA50={slow:.2f} RSI={rsi:.1f}"


def build_order(config, symbol_info, tick, signal):
    symbol = config["symbol"]
    volume = normalize_volume(symbol_info, config["volume"])
    if abs(volume - float(config["volume"])) > 1e-9:
        raise RuntimeError(f"\u624b\u6570 {config['volume']} \u4f1a\u88ab\u89c4\u683c\u8c03\u6574\u6210 {volume}\uff0c\u8bf7\u5728\u9762\u677f\u91cc\u6539\u6210\u6709\u6548\u6b65\u8fdb\u3002")

    if signal == "buy":
        price = tick.ask
        order_type = mt5.ORDER_TYPE_BUY
        sl = price - float(config["sl_price_distance"])
        tp = price + float(config["tp_price_distance"])
    else:
        price = tick.bid
        order_type = mt5.ORDER_TYPE_SELL
        sl = price + float(config["sl_price_distance"])
        tp = price - float(config["tp_price_distance"])

    return {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbol,
        "volume": volume,
        "type": order_type,
        "price": price,
        "sl": round(sl, symbol_info.digits),
        "tp": round(tp, symbol_info.digits),
        "deviation": int(config["deviation_points"]),
        "magic": int(config["magic"]),
        "comment": f"MT5_AUTO_{signal.upper()}",
        "type_time": mt5.ORDER_TIME_GTC,
    }


def send_order(config, request_base):
    checks = []
    for filling in (mt5.ORDER_FILLING_FOK, mt5.ORDER_FILLING_IOC):
        request = {**request_base, "type_filling": filling}
        checked = mt5.order_check(request)
        check_dict = as_dict(checked) if checked is not None else {"error": mt5.last_error()}
        checks.append({"type_filling": filling, "result": check_dict})
        if checked is not None and checked.retcode == 0:
            if config["dry_run"]:
                return {"dry_run": True, "request": request, "order_check": check_dict}
            sent = mt5.order_send(request)
            return {
                "dry_run": False,
                "request": request,
                "order_check": check_dict,
                "order_send": as_dict(sent) if sent is not None else {"error": mt5.last_error()},
            }
    raise RuntimeError(f"\u8ba2\u5355\u68c0\u67e5\u5931\u8d25: {checks}")


def modify_position_sl_tp(position, sl, tp, config):
    request = {
        "action": mt5.TRADE_ACTION_SLTP,
        "position": position.ticket,
        "symbol": position.symbol,
        "sl": sl,
        "tp": tp,
        "magic": int(config["magic"]),
        "comment": "MT5_AUTO_PROTECT",
    }
    result = mt5.order_send(request)
    return as_dict(result) if result is not None else {"error": mt5.last_error()}


def close_position_part(position, volume, config):
    tick = mt5.symbol_info_tick(position.symbol)
    if tick is None:
        return {"error": mt5.last_error()}
    is_buy = position.type == mt5.POSITION_TYPE_BUY
    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "position": position.ticket,
        "symbol": position.symbol,
        "volume": volume,
        "type": mt5.ORDER_TYPE_SELL if is_buy else mt5.ORDER_TYPE_BUY,
        "price": tick.bid if is_buy else tick.ask,
        "deviation": int(config["deviation_points"]),
        "magic": int(config["magic"]),
        "comment": "MT5_AUTO_PARTIAL",
        "type_time": mt5.ORDER_TIME_GTC,
    }
    result = mt5.order_send(request)
    return as_dict(result) if result is not None else {"error": mt5.last_error()}


def manage_open_positions(config, account, positions, symbol_info, tick, risk_state):
    total_float = round(sum(float(pos.profit) for pos in positions), 2)
    if positions and total_float <= -abs(float(config.get("max_floating_loss_money", 50.0))):
        key = f"{today_key()}:{account.login}:floating_loss"
        if risk_state.get("last_float_loss_notice") != key:
            send_telegram_message(
                config,
                "MT5 \u6d6e\u4e8f\u4fdd\u62a4\u63d0\u9192\n"
                f"\u8d26\u53f7: {account.login} / {account.server}\n"
                f"\u5f53\u524d\u6d6e\u4e8f: {total_float:.2f}\n"
                "\u5df2\u6682\u505c\u65b0\u5f00\u5355\uff0c\u8bf7\u89c2\u5bdf\u6301\u4ed3\u3002",
            )
            risk_state["last_float_loss_notice"] = key
        risk_state["pause_new_entries_until"] = (datetime.now() + timedelta(hours=24)).isoformat(timespec="seconds")

    for pos in positions:
        is_buy = pos.type == mt5.POSITION_TYPE_BUY
        current_price = tick.bid if is_buy else tick.ask
        distance = (current_price - pos.price_open) if is_buy else (pos.price_open - current_price)
        current_sl = float(pos.sl or 0.0)
        current_tp = float(pos.tp or 0.0)
        desired_sl = None

        if config.get("breakeven_enabled", True) and distance >= float(config.get("breakeven_trigger_price_distance", 3.0)):
            lock = float(config.get("breakeven_lock_price_distance", 0.2))
            be_sl = pos.price_open + lock if is_buy else pos.price_open - lock
            if (is_buy and (current_sl == 0.0 or be_sl > current_sl)) or ((not is_buy) and (current_sl == 0.0 or be_sl < current_sl)):
                desired_sl = be_sl

        if config.get("trailing_stop_enabled", True) and distance >= float(config.get("trailing_start_price_distance", 4.0)):
            trail = float(config.get("trailing_distance", 2.0))
            trail_sl = current_price - trail if is_buy else current_price + trail
            if (is_buy and (current_sl == 0.0 or trail_sl > current_sl)) or ((not is_buy) and (current_sl == 0.0 or trail_sl < current_sl)):
                desired_sl = trail_sl

        if desired_sl is not None:
            rounded_sl = round(desired_sl, symbol_info.digits)
            result = modify_position_sl_tp(pos, rounded_sl, current_tp, config)
            write_log("protective_sl_update", ticket=pos.ticket, sl=rounded_sl, result=result)

        if config.get("partial_take_profit_enabled", False) and distance >= float(config.get("partial_take_profit_price_distance", 4.0)):
            done = set(str(item) for item in risk_state.get("partial_closed_positions", []))
            if str(pos.ticket) not in done:
                close_volume = normalize_volume(symbol_info, max(symbol_info.volume_min, float(pos.volume) * float(config.get("partial_close_ratio", 0.5))))
                if close_volume < float(pos.volume):
                    result = close_position_part(pos, close_volume, config)
                    write_log("partial_take_profit", ticket=pos.ticket, volume=close_volume, result=result)
                    done.add(str(pos.ticket))
                    risk_state["partial_closed_positions"] = sorted(done)


def pause_entries_active(risk_state):
    until = risk_state.get("pause_new_entries_until")
    if not until:
        return False
    try:
        return datetime.fromisoformat(until) > datetime.now()
    except Exception:
        return False


def direction_lock_active(config, risk_state, signal):
    if not config.get("direction_lock_enabled", True) or signal not in ("buy", "sell"):
        return False, "\u65b9\u5411\u9501\u5b9a\u5173\u95ed"
    until = risk_state.get(f"{signal}_locked_until")
    if not until:
        return False, "\u65b9\u5411\u672a\u9501\u5b9a"
    try:
        if datetime.fromisoformat(until) > datetime.now():
            return True, f"{signal.upper()}\u65b9\u5411\u9501\u5b9a\u5230 {until}"
    except Exception:
        pass
    return False, "\u65b9\u5411\u672a\u9501\u5b9a"


def record_direction_failure(config, risk_state, signal, failed):
    if not config.get("direction_lock_enabled", True) or signal not in ("buy", "sell"):
        return
    key = f"{today_key()}:{signal}:fail_count"
    if failed:
        count = int(risk_state.get(key, 0)) + 1
        risk_state[key] = count
        if count >= int(config.get("direction_fail_limit", 3)):
            minutes = float(config.get("direction_lock_minutes", 60))
            risk_state[f"{signal}_locked_until"] = (datetime.now() + timedelta(minutes=minutes)).isoformat(timespec="seconds")
    else:
        risk_state[key] = 0


def tick_age_seconds(tick):
    tick_time = getattr(tick, "time", 0) or 0
    if not tick_time:
        return 999999
    return max(0, int(datetime.now().timestamp() - int(tick_time)))


def connection_guard(config, terminal, tick, risk_state):
    age = tick_age_seconds(tick)
    max_age = int(config.get("max_tick_age_seconds", 120))
    if not terminal.connected or age > max_age:
        minutes = float(config.get("disconnect_pause_minutes", 30))
        risk_state["pause_new_entries_until"] = (datetime.now() + timedelta(minutes=minutes)).isoformat(timespec="seconds")
        reason = "\u7ec8\u7aef\u65ad\u7ebf" if not terminal.connected else f"\u62a5\u4ef7\u8fc7\u671f {age}s"
        return False, reason, age
    return True, "\u8fde\u63a5\u6b63\u5e38", age


def winrate_guard(config, account, symbol, today_stats, week_stats, month_stats, risk_state):
    if not config.get("winrate_guard_enabled", True):
        return {
            "ok": True,
            "reason": "\u80dc\u7387\u5b88\u62a4\u5173\u95ed",
            "target": float(config.get("target_win_rate", 85.0)),
            "effective_min_score": int(config.get("min_strategy_score", 85)),
            "sample_enough": False,
        }

    target = float(config.get("target_win_rate", 85.0))
    minimum_sample = int(config.get("min_winrate_sample", 10))
    effective_min_score = int(config.get("min_strategy_score", 85))
    watched = [("today", "\u4eca\u65e5", today_stats), ("week", "\u672c\u5468", week_stats), ("month", "\u672c\u6708", month_stats)]
    enough = [(key, label, stats) for key, label, stats in watched if int(stats.get("closed_trades", 0)) >= minimum_sample]

    if not enough:
        return {
            "ok": True,
            "reason": f"\u6837\u672c\u4e0d\u8db3\uff0c\u9700\u8981\u81f3\u5c11 {minimum_sample} \u5355\u624d\u5224\u65ad\u80dc\u7387",
            "target": target,
            "effective_min_score": effective_min_score,
            "sample_enough": False,
        }

    weakest = min(enough, key=lambda item: float(item[2].get("win_rate", 0.0)))
    _, label, stats = weakest
    win_rate = float(stats.get("win_rate", 0.0))
    closed = int(stats.get("closed_trades", 0))

    if config.get("auto_raise_score_on_low_winrate", True) and win_rate < target:
        gap = max(0, target - win_rate)
        effective_min_score = min(int(config.get("max_auto_score", 95)), effective_min_score + int(gap // 10) + 2)

    if win_rate >= target:
        return {
            "ok": True,
            "reason": f"{label}\u80dc\u7387 {win_rate:.2f}% \u8fbe\u6807",
            "target": target,
            "effective_min_score": effective_min_score,
            "sample_enough": True,
            "weak_period": label,
            "weak_win_rate": win_rate,
            "weak_sample": closed,
        }

    key = f"{today_key()}:{account.login}:{symbol}:low_winrate:{label}"
    if risk_state.get("last_low_winrate_notice") != key:
        send_telegram_message(
            config,
            "MT5 \u80dc\u7387\u5b88\u62a4\u63d0\u9192\n"
            f"\u8d26\u53f7: {account.login} / {account.server}\n"
            f"\u54c1\u79cd: {symbol}\n"
            f"{label}\u80dc\u7387: {win_rate:.2f}% / \u76ee\u6807 {target:.2f}%\n"
            f"\u6837\u672c: {closed} \u5355\n"
            f"\u5df2\u63d0\u9ad8\u8bc4\u5206\u95e8\u69db\u5230: {effective_min_score}",
        )
        risk_state["last_low_winrate_notice"] = key

    if config.get("pause_on_low_winrate", True):
        hours = float(config.get("low_winrate_pause_hours", 24))
        risk_state["pause_new_entries_until"] = (datetime.now() + timedelta(hours=hours)).isoformat(timespec="seconds")
        ok = False
        reason = f"{label}\u80dc\u7387 {win_rate:.2f}% < \u76ee\u6807 {target:.2f}%\uff0c\u6682\u505c\u65b0\u5f00\u5355"
    else:
        ok = True
        reason = f"{label}\u80dc\u7387 {win_rate:.2f}% < \u76ee\u6807 {target:.2f}%\uff0c\u5df2\u6536\u7d27\u8bc4\u5206"

    return {
        "ok": ok,
        "reason": reason,
        "target": target,
        "effective_min_score": effective_min_score,
        "sample_enough": True,
        "weak_period": label,
        "weak_win_rate": win_rate,
        "weak_sample": closed,
    }


def status_fingerprint(status):
    return (
        status.get("login"),
        status.get("server"),
        status.get("symbol"),
        status.get("bot_positions"),
        status.get("daily_order_count"),
        status.get("signal"),
        status.get("reason"),
        status.get("dry_run"),
    )


def format_status_message(status):
    dry = "\u53ea\u89c2\u5bdf" if status.get("dry_run") else "\u5141\u8bb8\u4e0b\u5355"
    return (
        "MT5 \u5b9e\u65f6\u8ddf\u8e2a\n"
        f"\u8d26\u53f7: {status.get('login')} / {status.get('server')} / {status.get('account_type')}\n"
        f"\u6a21\u5f0f: {status.get('account_mode')} / {dry}\n"
        f"\u54c1\u79cd: {status.get('symbol')} \u624b\u6570: {status.get('volume')}\n"
        f"Bid/Ask: {status.get('bid')} / {status.get('ask')} \u70b9\u5dee: {status.get('spread_points')}\n"
        f"\u4fe1\u53f7: {status.get('signal') or '\u65e0'}\n"
        f"\u8bc4\u5206: {status.get('strategy_score')}/{status.get('effective_min_strategy_score', status.get('min_strategy_score'))} \u5e02\u573a: {status.get('market_state')}\n"
        f"\u60c5\u7eea: {status.get('sentiment')} | \u6ce2\u52a8ATR: {status.get('atr')}\n"
        f"\u65f6\u6bb5: {status.get('session_quality')} | \u5229\u606f: {status.get('interest_risk')}\n"
        f"\u76c8\u4e8f\u6bd4: {status.get('reward_risk_ratio')}\n"
        f"\u5206\u6790\u5e08\u8fc7\u6ee4: {status.get('analyst_reason')} | \u5171\u632f {status.get('confluence_count')}/{status.get('confluence_required')}\n"
        f"\u652f\u6491/\u538b\u529b: {status.get('support')} / {status.get('resistance')}\n"
        f"\u4ea4\u6613\u8ba1\u5212: {status.get('trade_plan')}\n"
        f"{status.get('learning_summary', '')}\n"
        f"\u91cf\u80fd/\u7b79\u7801/\u76d8\u53e3: {status.get('volume_quality')} / {status.get('chip_quality')} / {status.get('order_book_quality')}\n"
        f"\u56db\u5c42\u5468\u671f: {status.get('four_layer_reason')}\n"
        f"\u80dc\u7387\u5b88\u62a4: {status.get('winrate_guard_reason')}\n"
        f"\u6a21\u62df: {status.get('simulation_win_rate')}% / {status.get('simulation_trades')} \u5355 PF={status.get('simulation_profit_factor')} \u671f\u671b={status.get('simulation_expectancy')}\n"
        f"\u4e8f\u635f\u5b88\u62a4: {status.get('daily_loss_guard_reason')}\n"
        f"\u539f\u56e0: {status.get('reason')}\n"
        f"\u8fde\u63a5: {status.get('connection_reason')} \u62a5\u4ef7\u5ef6\u8fdf: {status.get('tick_age_seconds')}s\n"
        f"\u6301\u4ed3: {status.get('bot_positions')} \u4eca\u65e5\u8ba2\u5355: {status.get('daily_order_count')}/{status.get('max_daily_orders')}\n"
        f"\u52a8\u6001\u8303\u56f4: {status.get('min_daily_orders')}-{status.get('max_dynamic_daily_orders')}\n"
        f"\u5f00\u5355\u72b6\u6001: {status.get('can_open_reason')}\n"
        f"\u4e0b\u6b21\u5141\u8bb8: {status.get('next_allowed_order_time')}\n"
        f"\u6301\u4ed3\u8be6\u60c5:\n{status.get('positions_summary')}"
    )


def maybe_send_realtime(config, status, tracker, force=False):
    if not config.get("telegram_realtime_enabled", True):
        return
    now = datetime.now()
    interval = max(10, int(config.get("telegram_realtime_seconds", 60)))
    fingerprint = status_fingerprint(status)
    changed = fingerprint != tracker.get("fingerprint")
    due = now >= tracker.get("next_realtime_at", datetime.min)
    if force or due or (changed and config.get("notify_on_status_change", True)):
        if send_telegram_message(config, format_status_message(status)):
            tracker["next_realtime_at"] = now + timedelta(seconds=interval)
            tracker["fingerprint"] = fingerprint


def reconnect_mt5():
    try:
        mt5.shutdown()
    except Exception:
        pass
    time.sleep(2)
    return mt5.initialize()


def is_mt5_ipc_error(error_text):
    text = str(error_text).lower()
    return "ipc" in text or "-10001" in text or "account/terminal" in text or "\u8d26\u53f7/\u7ec8\u7aef" in text


def maybe_notify_error(config, tracker, error_text):
    now = datetime.now()
    if now < tracker.get("next_error_notify_at", datetime.min):
        return
    if config.get("notify_on_error"):
        send_telegram_message(config, f"MT5 \u8fd0\u884c\u9519\u8bef\n{error_text}\n\u540e\u53f0\u4f1a\u81ea\u52a8\u91cd\u8fde\uff0c\u4e0d\u9700\u8981\u624b\u52a8\u91cd\u542f\u3002")
    tracker["next_error_notify_at"] = now + timedelta(minutes=5)


def get_telegram_updates(config, offset=None):
    token = str(config.get("telegram_bot_token", "")).strip()
    if not config.get("telegram_enabled") or not config.get("telegram_commands_enabled", True) or not token:
        return []
    params = {"timeout": 1, "allowed_updates": json.dumps(["message"])}
    if offset is not None:
        params["offset"] = int(offset)
    url = f"https://api.telegram.org/bot{token}/getUpdates?{urllib.parse.urlencode(params)}"
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))
        return data.get("result", []) if data.get("ok") else []
    except Exception as exc:
        write_log("telegram_command_error", error=str(exc))
        return []


def command_report_text(config, account, symbol, period):
    start, end = period_bounds(period, datetime.now())
    stats = history_profit(symbol, config["magic"], start, end)
    title = {"day": "MT5 \u4eca\u65e5\u76c8\u4e8f\u62a5\u8868", "week": "MT5 \u672c\u5468\u76c8\u4e8f\u62a5\u8868", "month": "MT5 \u672c\u6708\u76c8\u4e8f\u62a5\u8868"}[period]
    return format_report(title, account, symbol, stats, start, end)


def process_telegram_commands(config, account, symbol, status, notify_state, risk_state):
    chat_id = str(config.get("telegram_chat_id", "")).strip()
    if not chat_id:
        return

    offset = risk_state.get("telegram_update_offset")
    updates = get_telegram_updates(config, offset)
    if not updates:
        return

    if offset is None:
        risk_state["telegram_update_offset"] = max(int(item.get("update_id", 0)) for item in updates) + 1
        return

    for item in updates:
        update_id = int(item.get("update_id", 0))
        risk_state["telegram_update_offset"] = max(int(risk_state.get("telegram_update_offset", 0)), update_id + 1)
        message = item.get("message") or {}
        chat = message.get("chat") or {}
        if str(chat.get("id", "")).strip() != chat_id:
            continue
        text = str(message.get("text", "")).strip().lower()
        if not text:
            continue
        command = text.split()[0].split("@", 1)[0]
        if command == "/status":
            send_telegram_message(config, format_status_message(status))
        elif command == "/stop":
            STOP_FILE.write_text("stop requested from telegram\n", encoding="utf-8")
            send_telegram_message(config, "MT5 \u5df2\u6536\u5230\u505c\u6b62\u6307\u4ee4\uff0c\u540e\u53f0\u5c06\u5728\u4e0b\u4e00\u8f6e\u5faa\u73af\u505c\u6b62\u3002")
        elif command == "/report":
            send_telegram_message(
                config,
                command_report_text(config, account, symbol, "day")
                + "\n\n"
                + command_report_text(config, account, symbol, "week")
                + "\n\n"
                + command_report_text(config, account, symbol, "month"),
            )
        elif command == "/risk":
            month_start, month_end = period_bounds("month", datetime.now())
            stats = trade_stats(symbol, config["magic"], month_start, month_end)
            pause_until = risk_state.get("pause_new_entries_until") or "\u65e0"
            send_telegram_message(
                config,
                "MT5 \u98ce\u63a7\u72b6\u6001\n"
                f"\u8d26\u53f7: {account.login} / {account.server} / {account_mode_label(account)}\n"
                f"\u672c\u6708\u80dc\u7387: {stats['win_rate']:.2f}% ({stats['wins']}/{stats['closed_trades']})\n"
                f"\u8fde\u7eed\u4e8f\u635f: {stats['consecutive_losses']} / {config.get('max_consecutive_losses')}\n"
                f"\u6d6e\u4e8f\u4fdd\u62a4: {config.get('max_floating_loss_money')}\n"
                f"\u6682\u505c\u65b0\u5f00\u5355\u5230: {pause_until}\n"
                f"\u4eca\u65e5\u8ba2\u5355: {status.get('daily_order_count')}/{status.get('max_daily_orders')}\n"
                f"\u76ee\u6807\u80dc\u7387: {status.get('target_win_rate')}%\n"
                f"\u4eca\u65e5/\u672c\u5468/\u672c\u6708: {status.get('today_win_rate')}% / {status.get('week_win_rate')}% / {status.get('month_win_rate')}%\n"
                f"\u80dc\u7387\u5b88\u62a4: {status.get('winrate_guard_reason')}\n"
                f"\u6a21\u62df\u56de\u6d4b: {status.get('simulation_reason')}\n"
                f"\u4e8f\u635f\u5b88\u62a4: {status.get('daily_loss_guard_reason')}\n"
                f"\u7b56\u7565\u8bc4\u5206: {status.get('strategy_score')}/{status.get('effective_min_strategy_score', status.get('min_strategy_score'))}\n"
                f"\u5e02\u573a\u72b6\u6001: {status.get('market_state')}\n"
                f"\u60c5\u7eea/\u65f6\u6bb5: {status.get('sentiment')} / {status.get('session_quality')}\n"
                f"\u5229\u606f/\u76c8\u4e8f\u6bd4: {status.get('interest_risk')} / {status.get('reward_risk_ratio')}\n"
                f"\u8fde\u63a5: {status.get('connection_reason')}\n"
                f"\u5f00\u5355\u72b6\u6001: {status.get('can_open_reason')}",
            )
        elif command == "/help":
            send_telegram_message(config, "MT5 \u6307\u4ee4: /status /stop /report /risk")


def main():
    config = load_config()
    if STOP_FILE.exists():
        STOP_FILE.unlink()

    if not mt5.initialize():
        raise RuntimeError(f"MT5 \u521d\u59cb\u5316\u5931\u8d25: {mt5.last_error()}")

    next_allowed_order_time = datetime.min
    tracker = {"next_realtime_at": datetime.min, "fingerprint": None, "next_error_notify_at": datetime.min}
    notify_state = load_notify_state()
    risk_state = load_risk_state()
    trade_knowledge = load_trade_knowledge()
    try:
        if config.get("telegram_enabled"):
            resolve_telegram_chat_id(config)
        write_log("bot_started", config={**config, "telegram_bot_token": "***"})
        if config.get("notify_on_start_stop"):
            send_telegram_message(
                config,
                "MT5 \u81ea\u52a8\u4ea4\u6613\u5df2\u542f\u52a8\n"
                "\u8d26\u6237\u6765\u6e90: \u5f53\u524d\u7535\u8111 MT5 \u767b\u5f55\u8d26\u53f7\n"
                f"\u8d26\u6237\u6a21\u5f0f: {config.get('account_mode')}\n"
                f"\u54c1\u79cd: {config.get('symbol')}\n"
                f"\u53ea\u89c2\u5bdf: {config.get('dry_run')}",
            )
        while True:
            if STOP_FILE.exists():
                write_log("stop_file_seen")
                write_status(running=False, reason="stop_file_seen")
                if config.get("notify_on_start_stop"):
                    send_telegram_message(config, "MT5 \u81ea\u52a8\u4ea4\u6613\u5df2\u505c\u6b62\u3002")
                return

            try:
                config = load_config()
                account, terminal = ensure_account_allowed(config)
                best_analysis, symbol_scores = choose_best_symbol(config)
                symbol = best_analysis["symbol"]
                config["symbol"] = symbol
                if not mt5.symbol_select(symbol, True):
                    raise RuntimeError(f"\u65e0\u6cd5\u9009\u62e9\u54c1\u79cd {symbol}: {mt5.last_error()}")

                symbol_info = mt5.symbol_info(symbol)
                tick = mt5.symbol_info_tick(symbol)
                if symbol_info is None or tick is None:
                    raise RuntimeError(f"\u65e0\u6cd5\u8bfb\u53d6 {symbol} \u884c\u60c5: {mt5.last_error()}")

                spread_points = spread_guard(config, symbol_info)
                orders_today = daily_order_count(symbol, config["magic"])
                positions = get_bot_positions(symbol, config["magic"])
                manage_open_positions(config, account, positions, symbol_info, tick, risk_state)
                connection_ok, connection_reason, tick_age = connection_guard(config, terminal, tick, risk_state)
                signal = best_analysis.get("signal")
                strategy_score = int(best_analysis.get("score", 0))
                reason = best_analysis.get("reason", "")
                daily_limit = dynamic_daily_order_limit(config, spread_points, signal, reason)
                now = datetime.now()
                day_start = datetime(now.year, now.month, now.day)
                week_start = datetime(now.year, now.month, now.day) - timedelta(days=now.weekday())
                month_start = datetime(now.year, now.month, 1)
                today_stats = trade_stats(symbol, config["magic"], day_start, now)
                week_stats = trade_stats(symbol, config["magic"], week_start, now)
                month_stats = trade_stats(symbol, config["magic"], month_start, now)
                winrate = winrate_guard(config, account, symbol, today_stats, week_stats, month_stats, risk_state)
                daily_loss_ok, daily_loss_reason = daily_loss_guard(config, today_stats)
                simulation = simulate_recent_signal(symbol, config, signal)
                blocked_window, blocked_window_reason = in_blocked_trading_window(config, now)
                mtf_ok, mtf_reason = confirm_multi_timeframe(symbol, config, signal)
                four_layer_ok, four_layer_reason = confirm_four_layer_timeframes(symbol, config, signal)
                analyst_ok = bool(best_analysis.get("analyst_ok", True))
                analyst_reason = best_analysis.get("analyst_reason") or ""
                risk_pause = pause_entries_active(risk_state)
                direction_locked, direction_lock_reason = direction_lock_active(config, risk_state, signal)
                consecutive_losses = today_stats["consecutive_losses"]
                effective_min_score = int(winrate.get("effective_min_score", config.get("min_strategy_score", 85)))

                if positions:
                    can_open_reason = "\u5df2\u6709\u6301\u4ed3\uff0c\u7b49\u5f85\u5e73\u4ed3\u6216\u4eba\u5de5\u5904\u7406"
                elif len(positions) >= int(config["max_bot_positions"]):
                    can_open_reason = "\u8fbe\u5230\u6700\u5927\u6301\u4ed3"
                elif now < next_allowed_order_time:
                    can_open_reason = "\u51b7\u5374\u4e2d"
                elif orders_today >= daily_limit:
                    can_open_reason = "\u8fbe\u5230\u6bcf\u65e5\u8ba2\u5355\u4e0a\u9650"
                elif risk_pause:
                    can_open_reason = "\u98ce\u63a7\u6682\u505c\u65b0\u5f00\u5355"
                elif not connection_ok:
                    can_open_reason = connection_reason
                elif not winrate.get("ok", True):
                    can_open_reason = winrate.get("reason")
                elif not daily_loss_ok:
                    can_open_reason = daily_loss_reason
                elif config.get("stop_after_consecutive_losses", True) and consecutive_losses >= int(config.get("max_consecutive_losses", 2)):
                    can_open_reason = "\u8fde\u7eed\u4e8f\u635f\u8fbe\u5230\u4e0a\u9650"
                elif blocked_window:
                    can_open_reason = blocked_window_reason
                elif direction_locked:
                    can_open_reason = direction_lock_reason
                elif not analyst_ok:
                    can_open_reason = analyst_reason
                elif signal is None:
                    can_open_reason = "\u6682\u65e0\u5f00\u5355\u4fe1\u53f7"
                elif strategy_score < effective_min_score:
                    can_open_reason = f"\u7b56\u7565\u8bc4\u5206\u4e0d\u8db3 {strategy_score}/{effective_min_score}"
                elif not simulation.get("ok", True):
                    can_open_reason = simulation.get("reason")
                elif not four_layer_ok:
                    can_open_reason = four_layer_reason
                elif not mtf_ok:
                    can_open_reason = mtf_reason
                else:
                    can_open_reason = "\u5141\u8bb8\u5c1d\u8bd5\u5f00\u5355"

                status = {
                    "running": True,
                    "login": account.login,
                    "server": account.server,
                    "trade_mode": account.trade_mode,
                    "account_type": account_mode_label(account),
                    "account_mode": config.get("account_mode", "current"),
                    "dry_run": bool(config["dry_run"]),
                    "symbol": symbol,
                    "volume": config["volume"],
                    "bot_positions": len(positions),
                    "positions_summary": summarize_positions(positions),
                    "balance": round(float(account.balance), 2),
                    "equity": round(float(account.equity), 2),
                    "margin": round(float(account.margin), 2),
                    "free_margin": round(float(account.margin_free), 2),
                    "floating_profit": round(sum(float(pos.profit) for pos in positions), 2),
                    "daily_order_count": orders_today,
                    "max_daily_orders": daily_limit,
                    "min_daily_orders": int(config.get("min_daily_orders", 1)),
                    "max_dynamic_daily_orders": int(config.get("max_dynamic_daily_orders", config.get("max_daily_orders", 5))),
                    "spread_points": spread_points,
                    "max_spread_points": int(config["max_spread_points"]),
                    "signal": signal,
                    "strategy_score": strategy_score,
                    "min_strategy_score": int(config.get("min_strategy_score", 85)),
                    "effective_min_strategy_score": effective_min_score,
                    "market_state": best_analysis.get("market_state"),
                    "sentiment": best_analysis.get("sentiment"),
                    "session_quality": best_analysis.get("session_quality"),
                    "interest_risk": best_analysis.get("interest_risk"),
                    "reward_risk_ratio": best_analysis.get("reward_risk_ratio"),
                    "atr": best_analysis.get("atr"),
                    "analyst_ok": analyst_ok,
                    "analyst_reason": analyst_reason,
                    "analyst_market_regime": best_analysis.get("analyst_market_regime"),
                    "confluence_count": best_analysis.get("confluence_count"),
                    "confluence_required": best_analysis.get("confluence_required"),
                    "technical_confluence": best_analysis.get("technical_confluence"),
                    "macro_confluence": best_analysis.get("macro_confluence"),
                    "structure_confluence": best_analysis.get("structure_confluence"),
                    "confluence_detail": best_analysis.get("confluence_detail"),
                    "support": best_analysis.get("support"),
                    "resistance": best_analysis.get("resistance"),
                    "entry": best_analysis.get("entry"),
                    "stop_loss": best_analysis.get("stop_loss"),
                    "take_profit_1": best_analysis.get("take_profit_1"),
                    "take_profit_2": best_analysis.get("take_profit_2"),
                    "trade_plan": best_analysis.get("trade_plan"),
                    "volume_quality": best_analysis.get("volume_quality"),
                    "chip_quality": best_analysis.get("chip_quality"),
                    "order_book_quality": best_analysis.get("order_book_quality"),
                    "symbol_scores": symbol_scores,
                    "reason": reason,
                    "bid": tick.bid,
                    "ask": tick.ask,
                    "can_open_reason": can_open_reason,
                    "multi_timeframe_reason": mtf_reason,
                    "four_layer_reason": four_layer_reason,
                    "direction_lock_reason": direction_lock_reason,
                    "today_win_rate": today_stats["win_rate"],
                    "today_closed_trades": today_stats["closed_trades"],
                    "week_win_rate": week_stats["win_rate"],
                    "week_closed_trades": week_stats["closed_trades"],
                    "month_win_rate": month_stats["win_rate"],
                    "month_closed_trades": month_stats["closed_trades"],
                    "winrate_guard_ok": winrate.get("ok"),
                    "winrate_guard_reason": winrate.get("reason"),
                    "target_win_rate": winrate.get("target"),
                    "daily_loss_guard_ok": daily_loss_ok,
                    "daily_loss_guard_reason": daily_loss_reason,
                    "simulation_ok": simulation.get("ok"),
                    "simulation_win_rate": simulation.get("win_rate"),
                    "simulation_trades": simulation.get("trades"),
                    "simulation_profit_factor": simulation.get("profit_factor"),
                    "simulation_expectancy": simulation.get("expectancy"),
                    "simulation_max_consecutive_losses": simulation.get("max_consecutive_losses"),
                    "simulation_recent_win_rate": simulation.get("recent_win_rate"),
                    "simulation_reason": simulation.get("reason"),
                    "consecutive_losses": consecutive_losses,
                    "risk_pause": risk_pause,
                    "connection_ok": connection_ok,
                    "connection_reason": connection_reason,
                    "tick_age_seconds": tick_age,
                    "next_allowed_order_time": next_allowed_order_time.isoformat(timespec="seconds"),
                }
                trade_knowledge = update_trade_knowledge_from_status(status, trade_knowledge)
                save_trade_knowledge(trade_knowledge)
                status["learning_summary"] = trade_knowledge.get("last_summary")
                status["knowledge_rules_count"] = len(trade_knowledge.get("learned_rules", []))
                status["knowledge_cases_count"] = len(trade_knowledge.get("case_notes", []))
                write_status(**status)
                notify_position_events(config, account, symbol, positions, notify_state)
                maybe_send_reports(config, account, symbol, notify_state)
                process_telegram_commands(config, account, symbol, status, notify_state, risk_state)
                save_notify_state(notify_state)
                save_risk_state(risk_state)
                maybe_send_realtime(config, status, tracker)
                if STOP_FILE.exists():
                    write_log("stop_file_seen_after_command")
                    write_status(running=False, reason="stop_file_seen_after_command")
                    return

                if positions:
                    write_log("hold_existing_position", **status)
                elif len(positions) >= int(config["max_bot_positions"]):
                    write_log("position_limit", **status)
                elif datetime.now() < next_allowed_order_time:
                    write_log("cooldown", **status)
                elif orders_today >= daily_limit:
                    write_log("daily_order_limit", **status)
                elif risk_pause:
                    write_log("risk_pause", **status)
                elif not connection_ok:
                    write_log("connection_guard", **status)
                elif not winrate.get("ok", True):
                    write_log("winrate_guard", **status)
                elif not daily_loss_ok:
                    write_log("daily_loss_guard", **status)
                elif config.get("stop_after_consecutive_losses", True) and consecutive_losses >= int(config.get("max_consecutive_losses", 2)):
                    write_log("consecutive_loss_limit", **status)
                elif blocked_window:
                    write_log("blocked_trading_window", **status)
                elif direction_locked:
                    write_log("direction_locked", **status)
                elif not analyst_ok:
                    write_log("analyst_filter", **status)
                elif signal is None:
                    write_log("no_trade", **status)
                elif strategy_score < effective_min_score:
                    write_log("strategy_score_low", **status)
                elif not simulation.get("ok", True):
                    write_log("simulation_gate", **status)
                elif not four_layer_ok:
                    write_log("four_layer_rejected", **status)
                elif not mtf_ok:
                    write_log("multi_timeframe_rejected", **status)
                else:
                    request_base = build_order(config, symbol_info, tick, signal)
                    result = send_order(config, request_base)
                    write_log("order_attempt", signal=signal, reason=reason, result=result)
                    if config.get("notify_on_order"):
                        send_telegram_message(
                            config,
                            "MT5 \u8ba2\u5355\u5c1d\u8bd5\n"
                            f"\u8d26\u53f7: {account.login} / {account.server} / {account_mode_label(account)}\n"
                            f"\u54c1\u79cd: {symbol}\n"
                            f"\u65b9\u5411: {signal}\n"
                            f"\u624b\u6570: {config['volume']}\n"
                            f"\u539f\u56e0: {reason}\n"
                            f"\u7ed3\u679c: {result}",
                        )
                    next_allowed_order_time = datetime.now() + timedelta(minutes=float(config["cooldown_minutes_after_order"]))
                    tracker["next_realtime_at"] = datetime.min
                failed_signal = signal in ("buy", "sell") and can_open_reason not in (
                    "\u5141\u8bb8\u5c1d\u8bd5\u5f00\u5355",
                    "\u5df2\u6709\u6301\u4ed3\uff0c\u7b49\u5f85\u5e73\u4ed3\u6216\u4eba\u5de5\u5904\u7406",
                )
                record_direction_failure(config, risk_state, signal, failed_signal)
                save_risk_state(risk_state)

            except Exception as exc:
                write_log("error", error=str(exc))
                write_status(running=True, error=str(exc))
                if is_mt5_ipc_error(exc):
                    reconnect_mt5()
                maybe_notify_error(config, tracker, str(exc))

            time.sleep(float(config["poll_seconds"]))
    finally:
        mt5.shutdown()
        write_log("bot_stopped")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        write_log("keyboard_interrupt")
        sys.exit(0)
    except Exception as exc:
        write_log("fatal", error=str(exc))
        sys.exit(1)
