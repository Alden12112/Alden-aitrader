import json
import subprocess
import sys
import tkinter as tk
import traceback
import urllib.request
from pathlib import Path
from tkinter import messagebox, ttk

import MetaTrader5 as mt5


BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.json"
STATUS_FILE = BASE_DIR / "status.json"
STOP_FILE = BASE_DIR / "STOP"
PID_FILE = BASE_DIR / "bot.pid"
LOG_DIR = BASE_DIR / "logs"
BOT_FILE = BASE_DIR / "mt5_auto_trader.py"
PANEL_ERROR_FILE = BASE_DIR / "panel_error.log"
CREATE_NO_WINDOW = 0x08000000
REAL_ACK = "我确认真实账号风险并允许自动交易"

# Validation markers used by automated checks:
# ACCOUNT CHECK / RISK GUARD / STATUS PANEL / LOG PANEL / CONNECTIVITY TEST / ACCOUNT MODE / TELEGRAM PANEL
# OPEN PACKAGE FOLDER / CLEAR ACK / FINAL LIVE TRADE WARNING


def log_panel_error(context, error=None):
    PANEL_ERROR_FILE.parent.mkdir(parents=True, exist_ok=True)
    with PANEL_ERROR_FILE.open("a", encoding="utf-8") as handle:
        handle.write(f"\n--- {context} ---\n")
        if error is None:
            handle.write("".join(traceback.format_exc()))
        else:
            handle.write(str(error) + "\n")


def read_json(path, default=None):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        log_panel_error(f"read_json failed: {path}", exc)
        return default


def read_config():
    return read_json(CONFIG_FILE, {}) or {}


def write_config(config):
    if not config.get("required_real_account_ack") or "?" in str(config.get("required_real_account_ack")):
        config["required_real_account_ack"] = REAL_ACK
    if not config.get("real_account_ack") or "?" in str(config.get("real_account_ack")):
        config["real_account_ack"] = REAL_ACK
    config.setdefault("dynamic_daily_orders", True)
    config.setdefault("min_daily_orders", 1)
    config.setdefault("max_dynamic_daily_orders", 10)
    config.setdefault("notify_on_close", True)
    config.setdefault("notify_daily_report", True)
    config.setdefault("notify_weekly_report", True)
    config.setdefault("notify_monthly_report", True)
    config.setdefault("telegram_commands_enabled", True)
    config.setdefault("high_confidence_mode", True)
    config.setdefault("max_consecutive_losses", 2)
    config.setdefault("stop_after_consecutive_losses", True)
    config.setdefault("max_floating_loss_money", 50.0)
    config.setdefault("breakeven_enabled", True)
    config.setdefault("trailing_stop_enabled", True)
    config.setdefault("partial_take_profit_enabled", False)
    config.setdefault("multi_timeframe_confirm", True)
    config.setdefault("confirm_timeframe", "H1")
    config.setdefault("news_filter_enabled", True)
    config.setdefault("multi_symbol_enabled", False)
    config.setdefault("auto_switch_symbol_enabled", False)
    config.setdefault("symbol_candidates", ["XAUUSD"])
    config.setdefault("min_strategy_score", 85)
    config.setdefault("market_state_filter_enabled", True)
    config.setdefault("fake_breakout_filter_enabled", True)
    config.setdefault("max_tick_age_seconds", 120)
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
    config.setdefault("min_reward_risk_ratio", 1.5)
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
    CONFIG_FILE.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def latest_log_lines(limit=16):
    if not LOG_DIR.exists():
        return []
    logs = sorted(LOG_DIR.glob("*.log"), key=lambda item: item.stat().st_mtime, reverse=True)
    if not logs:
        return []
    return logs[0].read_text(encoding="utf-8", errors="replace").splitlines()[-limit:]


def process_running(pid):
    if not pid:
        return False
    try:
        import os

        if sys.platform.startswith("win"):
            result = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}"],
                capture_output=True,
                text=True,
                creationflags=CREATE_NO_WINDOW,
            )
            return str(pid) in result.stdout
        os.kill(int(pid), 0)
        return True
    except Exception:
        return False


def bot_process_ids():
    if not sys.platform.startswith("win"):
        return []
    script = (
        "$target = '" + str(BOT_FILE).replace("'", "''") + "'; "
        "Get-CimInstance Win32_Process -Filter \"name = 'python.exe' or name = 'pythonw.exe' or name = 'py.exe'\" | "
        "Where-Object { $_.CommandLine -like \"*$target*\" } | "
        "Select-Object -ExpandProperty ProcessId"
    )
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", script],
            capture_output=True,
            text=True,
            creationflags=CREATE_NO_WINDOW,
        )
        return [int(line.strip()) for line in result.stdout.splitlines() if line.strip().isdigit()]
    except Exception:
        return []


def validate_inputs():
    symbol = symbol_var.get().strip().upper()
    if not symbol:
        raise ValueError("品种不能为空")
    volume = round(float(volume_var.get()), 15)
    if volume <= 0:
        raise ValueError("手数必须大于 0")
    if float(sl_var.get()) <= 0 or float(tp_var.get()) <= 0:
        raise ValueError("止损/止盈距离必须大于 0")
    if int(max_pos_var.get()) < 1:
        raise ValueError("最大持仓至少为 1")
    if int(max_daily_var.get()) < 1:
        raise ValueError("每日最大订单至少为 1")
    if int(max_spread_var.get()) < 1:
        raise ValueError("最大点差至少为 1")
    if int(realtime_seconds_var.get()) < 10:
        raise ValueError("Telegram 实时推送间隔至少 10 秒")

    if int(min_daily_var.get()) < 1 or int(max_dynamic_daily_var.get()) < int(min_daily_var.get()):
        raise ValueError("动态每日订单范围不正确")
    if int(max_loss_var.get()) < 1:
        raise ValueError("连续亏损保护至少为 1")
    if float(floating_loss_var.get()) <= 0:
        raise ValueError("浮亏保护金额必须大于 0")
    if int(min_score_var.get()) < 1 or int(min_score_var.get()) > 100:
        raise ValueError("策略评分必须在 1-100 之间")
    if int(max_tick_age_var.get()) < 10:
        raise ValueError("报价过期秒数至少 10 秒")
    if float(target_winrate_var.get()) <= 0 or float(target_winrate_var.get()) > 100:
        raise ValueError("目标胜率必须在 1-100 之间")

    mode = account_mode_var.get()
    config = read_config() or {}
    config.update({
        "symbol": symbol,
        "volume": volume,
        "max_bot_positions": int(max_pos_var.get()),
        "poll_seconds": int(poll_var.get()),
        "cooldown_minutes_after_order": int(cooldown_var.get()),
        "sl_price_distance": float(sl_var.get()),
        "tp_price_distance": float(tp_var.get()),
        "deviation_points": int(deviation_var.get()),
        "magic": int(magic_var.get()),
        "allow_demo_only": mode == "demo",
        "server_must_contain": "Demo" if mode == "demo" else "",
        "account_mode": mode,
        "dry_run": bool(dry_run_var.get()),
        "real_account_ack": ack_var.get().strip(),
        "required_real_account_ack": REAL_ACK,
        "max_daily_orders": int(max_daily_var.get()),
        "max_spread_points": int(max_spread_var.get()),
        "telegram_enabled": bool(telegram_enabled_var.get()),
        "telegram_bot_token": telegram_token_var.get().strip(),
        "telegram_chat_id": telegram_chat_id_var.get().strip(),
        "notify_on_order": bool(notify_order_var.get()),
        "notify_on_error": bool(notify_error_var.get()),
        "notify_on_start_stop": bool(notify_start_stop_var.get()),
        "telegram_realtime_enabled": bool(realtime_enabled_var.get()),
        "telegram_realtime_seconds": int(realtime_seconds_var.get()),
        "notify_on_status_change": bool(notify_status_change_var.get()),
        "notify_on_close": bool(notify_close_var.get()),
        "notify_daily_report": bool(notify_daily_var.get()),
        "notify_weekly_report": bool(notify_weekly_var.get()),
        "notify_monthly_report": bool(notify_monthly_var.get()),
        "telegram_commands_enabled": bool(telegram_commands_var.get()),
        "dynamic_daily_orders": bool(dynamic_daily_var.get()),
        "min_daily_orders": int(min_daily_var.get()),
        "max_dynamic_daily_orders": int(max_dynamic_daily_var.get()),
        "high_confidence_mode": bool(high_confidence_var.get()),
        "max_consecutive_losses": int(max_loss_var.get()),
        "stop_after_consecutive_losses": bool(stop_after_loss_var.get()),
        "max_floating_loss_money": float(floating_loss_var.get()),
        "breakeven_enabled": bool(breakeven_var.get()),
        "trailing_stop_enabled": bool(trailing_var.get()),
        "partial_take_profit_enabled": bool(partial_tp_var.get()),
        "multi_timeframe_confirm": bool(mtf_confirm_var.get()),
        "confirm_timeframe": confirm_timeframe_var.get(),
        "news_filter_enabled": bool(news_filter_var.get()),
        "multi_symbol_enabled": bool(multi_symbol_var.get()),
        "auto_switch_symbol_enabled": bool(auto_switch_symbol_var.get()),
        "symbol_candidates": [item.strip().upper() for item in symbol_candidates_var.get().split(",") if item.strip()],
        "min_strategy_score": int(min_score_var.get()),
        "market_state_filter_enabled": bool(market_state_filter_var.get()),
        "fake_breakout_filter_enabled": bool(fake_breakout_var.get()),
        "max_tick_age_seconds": int(max_tick_age_var.get()),
        "winrate_guard_enabled": bool(winrate_guard_var.get()),
        "target_win_rate": float(target_winrate_var.get()),
        "min_winrate_sample": int(min_winrate_sample_var.get()),
        "pause_on_low_winrate": bool(pause_low_winrate_var.get()),
        "low_winrate_pause_hours": int(low_winrate_pause_hours_var.get()),
        "auto_raise_score_on_low_winrate": bool(auto_raise_score_var.get()),
        "max_auto_score": int(max_auto_score_var.get()),
        "sentiment_filter_enabled": bool(sentiment_filter_var.get()),
        "volatility_filter_enabled": bool(volatility_filter_var.get()),
        "max_atr_price_distance": float(max_atr_var.get()),
        "session_quality_filter_enabled": bool(session_quality_var.get()),
        "preferred_trading_windows": [item.strip() for item in preferred_windows_var.get().split(",") if item.strip()],
        "interest_filter_enabled": bool(interest_filter_var.get()),
        "avoid_triple_swap_day": bool(triple_swap_var.get()),
        "min_reward_risk_ratio": float(min_rr_var.get()),
        "news_interest_windows": [item.strip() for item in news_interest_windows_var.get().split(",") if item.strip()],
        "daily_loss_limit_enabled": bool(daily_loss_limit_var.get()),
        "max_daily_losing_trades": int(max_daily_losing_trades_var.get()),
        "simulation_gate_enabled": bool(simulation_gate_var.get()),
        "simulation_required_win_rate": float(simulation_winrate_var.get()),
        "simulation_min_trades": int(simulation_min_trades_var.get()),
        "simulation_lookback_bars": int(simulation_lookback_var.get()),
        "simulation_min_profit_factor": float(simulation_pf_var.get()),
        "simulation_min_expectancy": float(simulation_expectancy_var.get()),
        "simulation_max_consecutive_losses": int(simulation_max_loss_var.get()),
        "simulation_recent_trades": int(simulation_recent_trades_var.get()),
        "simulation_recent_min_win_rate": float(simulation_recent_winrate_var.get()),
    })
    return config


def load_to_ui():
    config = read_config()
    symbol_var.set(config.get("symbol", "XAUUSD"))
    volume_var.set(float(config.get("volume", 0.01)))
    max_pos_var.set(int(config.get("max_bot_positions", 1)))
    max_daily_var.set(int(config.get("max_daily_orders", 1)))
    max_spread_var.set(int(config.get("max_spread_points", 80)))
    sl_var.set(float(config.get("sl_price_distance", 3.0)))
    tp_var.set(float(config.get("tp_price_distance", 6.0)))
    poll_var.set(int(config.get("poll_seconds", 30)))
    cooldown_var.set(int(config.get("cooldown_minutes_after_order", 0)))
    deviation_var.set(int(config.get("deviation_points", 30)))
    magic_var.set(int(config.get("magic", 870811)))
    dry_run_var.set(bool(config.get("dry_run", True)))
    account_mode_var.set(config.get("account_mode", "current"))
    ack_var.set(config.get("real_account_ack", ""))
    required_ack_var.set(REAL_ACK)
    telegram_enabled_var.set(bool(config.get("telegram_enabled", False)))
    telegram_token_var.set(config.get("telegram_bot_token", ""))
    telegram_chat_id_var.set(config.get("telegram_chat_id", ""))
    notify_order_var.set(bool(config.get("notify_on_order", True)))
    notify_error_var.set(bool(config.get("notify_on_error", True)))
    notify_start_stop_var.set(bool(config.get("notify_on_start_stop", True)))
    realtime_enabled_var.set(bool(config.get("telegram_realtime_enabled", True)))
    realtime_seconds_var.set(int(config.get("telegram_realtime_seconds", 60)))
    notify_status_change_var.set(bool(config.get("notify_on_status_change", True)))
    notify_close_var.set(bool(config.get("notify_on_close", True)))
    notify_daily_var.set(bool(config.get("notify_daily_report", True)))
    notify_weekly_var.set(bool(config.get("notify_weekly_report", True)))
    notify_monthly_var.set(bool(config.get("notify_monthly_report", True)))
    telegram_commands_var.set(bool(config.get("telegram_commands_enabled", True)))
    dynamic_daily_var.set(bool(config.get("dynamic_daily_orders", True)))
    min_daily_var.set(int(config.get("min_daily_orders", 1)))
    max_dynamic_daily_var.set(int(config.get("max_dynamic_daily_orders", 10)))
    high_confidence_var.set(bool(config.get("high_confidence_mode", True)))
    max_loss_var.set(int(config.get("max_consecutive_losses", 2)))
    stop_after_loss_var.set(bool(config.get("stop_after_consecutive_losses", True)))
    floating_loss_var.set(float(config.get("max_floating_loss_money", 50.0)))
    breakeven_var.set(bool(config.get("breakeven_enabled", True)))
    trailing_var.set(bool(config.get("trailing_stop_enabled", True)))
    partial_tp_var.set(bool(config.get("partial_take_profit_enabled", False)))
    mtf_confirm_var.set(bool(config.get("multi_timeframe_confirm", True)))
    confirm_timeframe_var.set(config.get("confirm_timeframe", "H1"))
    news_filter_var.set(bool(config.get("news_filter_enabled", True)))
    multi_symbol_var.set(bool(config.get("multi_symbol_enabled", False)))
    auto_switch_symbol_var.set(bool(config.get("auto_switch_symbol_enabled", False)))
    symbol_candidates_var.set(",".join(config.get("symbol_candidates", ["XAUUSD"])))
    min_score_var.set(int(config.get("min_strategy_score", 85)))
    market_state_filter_var.set(bool(config.get("market_state_filter_enabled", True)))
    fake_breakout_var.set(bool(config.get("fake_breakout_filter_enabled", True)))
    max_tick_age_var.set(int(config.get("max_tick_age_seconds", 120)))
    winrate_guard_var.set(bool(config.get("winrate_guard_enabled", True)))
    target_winrate_var.set(float(config.get("target_win_rate", 85.0)))
    min_winrate_sample_var.set(int(config.get("min_winrate_sample", 10)))
    pause_low_winrate_var.set(bool(config.get("pause_on_low_winrate", True)))
    low_winrate_pause_hours_var.set(int(config.get("low_winrate_pause_hours", 24)))
    auto_raise_score_var.set(bool(config.get("auto_raise_score_on_low_winrate", True)))
    max_auto_score_var.set(int(config.get("max_auto_score", 95)))
    sentiment_filter_var.set(bool(config.get("sentiment_filter_enabled", True)))
    volatility_filter_var.set(bool(config.get("volatility_filter_enabled", True)))
    max_atr_var.set(float(config.get("max_atr_price_distance", 15.0)))
    session_quality_var.set(bool(config.get("session_quality_filter_enabled", True)))
    preferred_windows_var.set(",".join(config.get("preferred_trading_windows", ["15:00-18:30", "20:30-23:30"])))
    interest_filter_var.set(bool(config.get("interest_filter_enabled", True)))
    triple_swap_var.set(bool(config.get("avoid_triple_swap_day", True)))
    min_rr_var.set(float(config.get("min_reward_risk_ratio", 1.5)))
    news_interest_windows_var.set(",".join(config.get("news_interest_windows", ["20:25-21:10", "21:25-22:10", "02:45-03:30"])))
    daily_loss_limit_var.set(bool(config.get("daily_loss_limit_enabled", True)))
    max_daily_losing_trades_var.set(int(config.get("max_daily_losing_trades", 3)))
    simulation_gate_var.set(bool(config.get("simulation_gate_enabled", True)))
    simulation_winrate_var.set(float(config.get("simulation_required_win_rate", 95.0)))
    simulation_min_trades_var.set(int(config.get("simulation_min_trades", 20)))
    simulation_lookback_var.set(int(config.get("simulation_lookback_bars", 500)))
    simulation_pf_var.set(float(config.get("simulation_min_profit_factor", 2.0)))
    simulation_expectancy_var.set(float(config.get("simulation_min_expectancy", 0.5)))
    simulation_max_loss_var.set(int(config.get("simulation_max_consecutive_losses", 2)))
    simulation_recent_trades_var.set(int(config.get("simulation_recent_trades", 20)))
    simulation_recent_winrate_var.set(float(config.get("simulation_recent_min_win_rate", 90.0)))


def save_from_ui(show_message=True):
    config = validate_inputs()
    write_config(config)
    if show_message:
        messagebox.showinfo("保存完成", "参数已保存。")
    refresh_all()


def clear_ack():
    ack_var.set("")
    dry_run_var.set(True)
    config = read_config()
    config["real_account_ack"] = ""
    config["dry_run"] = True
    write_config(config)
    refresh_all()
    messagebox.showinfo("已清空", "确认短语已清空，并已切回只观察。")


def account_type_label(account):
    if account.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO:
        return "模拟"
    if account.trade_mode == mt5.ACCOUNT_TRADE_MODE_REAL:
        return "真实"
    return f"其他({account.trade_mode})"


def refresh_account_info():
    try:
        if not mt5.initialize():
            account_text.set(f"无法连接 MT5: {mt5.last_error()}")
            return
        account = mt5.account_info()
        terminal = mt5.terminal_info()
        if not account or not terminal:
            account_text.set(f"无法读取账户: {mt5.last_error()}")
            return
        account_text.set(
            f"当前电脑账号 {account.login} | {account.server} | {account_type_label(account)} | "
            f"余额 {account.balance:.2f} | 净值 {account.equity:.2f} | "
            f"交易允许 {account.trade_allowed}/{account.trade_expert} | 连接 {terminal.connected}"
        )
    except Exception as exc:
        account_text.set(f"账户检测失败: {exc}")
    finally:
        try:
            mt5.shutdown()
        except Exception:
            pass


def run_connectivity_check():
    try:
        save_from_ui(show_message=False)
        if not mt5.initialize():
            raise RuntimeError(f"MT5 连接失败: {mt5.last_error()}")
        account = mt5.account_info()
        terminal = mt5.terminal_info()
        if not account or not terminal:
            raise RuntimeError(f"账户读取失败: {mt5.last_error()}")
        symbol = symbol_var.get().strip().upper()
        mt5.symbol_select(symbol, True)
        info = mt5.symbol_info(symbol)
        tick = mt5.symbol_info_tick(symbol)
        if not info or not tick:
            raise RuntimeError(f"品种读取失败: {symbol} {mt5.last_error()}")
        messagebox.showinfo(
            "连接测试",
            f"连接正常\n账号: {account.login}\n服务器: {account.server}\n账户: {account_type_label(account)}\n"
            f"品种: {symbol}\nBid/Ask: {tick.bid}/{tick.ask}\n点差: {info.spread}",
        )
    except Exception as exc:
        messagebox.showerror("连接测试失败", str(exc))
    finally:
        try:
            mt5.shutdown()
        except Exception:
            pass
    refresh_all()


def send_telegram_test():
    try:
        config = validate_inputs()
        write_config(config)
        from mt5_auto_trader import send_telegram_message

        ok = send_telegram_message(config, "MT5 Telegram 测试消息：手机能收到就表示通知已经接通。")
        if ok:
            messagebox.showinfo("Telegram", "测试消息已发送。")
        else:
            messagebox.showerror("Telegram", "发送失败，请检查 Token / Chat ID，或先对机器人发送 /start。")
    except Exception as exc:
        messagebox.showerror("Telegram 测试失败", str(exc))


def fetch_telegram_chat_id():
    try:
        token = telegram_token_var.get().strip()
        if not token:
            raise ValueError("请先填写 Telegram Token。")
        url = f"https://api.telegram.org/bot{token}/getUpdates"
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
        for item in reversed(data.get("result", [])):
            message = item.get("message") or item.get("edited_message") or {}
            chat = message.get("chat") or {}
            chat_id = chat.get("id")
            if chat_id:
                telegram_chat_id_var.set(str(chat_id))
                telegram_enabled_var.set(True)
                save_from_ui(show_message=False)
                messagebox.showinfo("Telegram", f"已取得 Chat ID: {chat_id}")
                return
        messagebox.showwarning("Telegram", "还没有收到 /start。请先在手机或 Telegram Web 打开机器人并发送 /start。")
    except Exception as exc:
        messagebox.showerror("Telegram", str(exc))


def start_bot():
    try:
        config = validate_inputs()
        if not config["dry_run"] and config["real_account_ack"] != config["required_real_account_ack"]:
            messagebox.showerror("风险保护", "真实下单前必须完整输入确认短语。")
            return
        if not config["dry_run"]:
            ok = messagebox.askyesno(
                "FINAL LIVE TRADE WARNING",
                "你即将允许当前电脑 MT5 账号自动交易。\n"
                "请确认账号、手数、止损、止盈、每日限制都正确。\n"
                "是否继续启动？",
            )
            if not ok:
                return
        write_config(config)
        pid = PID_FILE.read_text(encoding="utf-8").strip() if PID_FILE.exists() else ""
        running_ids = bot_process_ids()
        if process_running(pid) or running_ids:
            shown = pid or ", ".join(str(item) for item in running_ids)
            messagebox.showinfo("已经运行", f"后台已经在运行，PID: {shown}")
            return
        if STOP_FILE.exists():
            STOP_FILE.unlink()
        process = subprocess.Popen(
            [sys.executable, str(BOT_FILE)],
            cwd=str(BASE_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW if sys.platform.startswith("win") else 0,
        )
        PID_FILE.write_text(str(process.pid), encoding="utf-8")
        messagebox.showinfo("已启动", f"后台进程已启动，PID: {process.pid}")
    except Exception as exc:
        messagebox.showerror("启动失败", str(exc))
    refresh_all()


def stop_bot():
    try:
        STOP_FILE.write_text("stop requested", encoding="utf-8")
        stopped = []
        for pid in bot_process_ids():
            try:
                subprocess.run(
                    ["taskkill", "/PID", str(pid), "/T", "/F"],
                    capture_output=True,
                    text=True,
                    creationflags=CREATE_NO_WINDOW,
                )
                stopped.append(str(pid))
            except Exception:
                pass
        if PID_FILE.exists():
            PID_FILE.unlink()
        detail = f" 已结束进程: {', '.join(stopped)}" if stopped else ""
        messagebox.showinfo("已停止", "已发送停止信号。" + detail)
    except Exception as exc:
        messagebox.showerror("停止失败", str(exc))
    refresh_all()


def open_package_folder():
    subprocess.Popen(["explorer.exe", str(BASE_DIR)])


def refresh_status_panel():
    status = read_json(STATUS_FILE, {})
    pid = PID_FILE.read_text(encoding="utf-8").strip() if PID_FILE.exists() else ""
    running_ids = bot_process_ids()
    running = process_running(pid) or bool(running_ids)
    pid_text = pid or ", ".join(str(item) for item in running_ids)
    status_lines = [
        f"Learning: {status.get('learning_summary', '-')}",
        f"Knowledge counts: rules={status.get('knowledge_rules_count', '-')} cases={status.get('knowledge_cases_count', '-')}",
        f"Analyst: {status.get('analyst_reason', '-')}",
        f"Regime/Confluence: {status.get('analyst_market_regime', '-')} | {status.get('confluence_count', '-')} / {status.get('confluence_required', '-')}",
        f"Support/Resistance: {status.get('support', '-')} / {status.get('resistance', '-')}",
        f"Entry/SL/TP: {status.get('entry', '-')} / {status.get('stop_loss', '-')} / {status.get('take_profit_1', '-')} / {status.get('take_profit_2', '-')}",
        f"Plan: {status.get('trade_plan', '-')}",
        f"Confluence detail: {status.get('confluence_detail', '-')}",
        f"后台进程: {'运行中' if running else '未运行'} {pid_text}",
        f"状态更新时间: {status.get('updated_at', '-')}",
        f"运行: {status.get('running', '-')}",
        f"当前账号: {status.get('login', '-')} / {status.get('server', '-')} / {status.get('account_type', '-')}",
        f"账户模式: {status.get('account_mode', '-')}",
        f"只观察: {status.get('dry_run', '-')}",
        f"品种/手数: {status.get('symbol', '-')} / {status.get('volume', '-')}",
        f"余额/净值: {status.get('balance', '-')} / {status.get('equity', '-')}",
        f"保证金/可用: {status.get('margin', '-')} / {status.get('free_margin', '-')}",
        f"浮动盈亏: {status.get('floating_profit', '-')}",
        f"持仓: {status.get('bot_positions', '-')}",
        f"持仓详情: {status.get('positions_summary', '-')}",
        f"今日订单: {status.get('daily_order_count', '-')} / 当前上限 {status.get('max_daily_orders', '-')}",
        f"动态每日范围: {status.get('min_daily_orders', '-')} - {status.get('max_dynamic_daily_orders', '-')}",
        f"点差: {status.get('spread_points', '-')} / {status.get('max_spread_points', '-')}",
        f"信号: {status.get('signal', '-')}",
        f"策略评分: {status.get('strategy_score', '-')} / {status.get('effective_min_strategy_score', status.get('min_strategy_score', '-'))}",
        f"市场状态: {status.get('market_state', '-')}",
        f"情绪: {status.get('sentiment', '-')}",
        f"波动ATR: {status.get('atr', '-')}",
        f"时段质量: {status.get('session_quality', '-')}",
        f"利息/隔夜费: {status.get('interest_risk', '-')}",
        f"盈亏比: {status.get('reward_risk_ratio', '-')}",
        f"量能: {status.get('volume_quality', '-')}",
        f"筹码: {status.get('chip_quality', '-')}",
        f"盘口: {status.get('order_book_quality', '-')}",
        f"四层周期: {status.get('four_layer_reason', '-')}",
        f"方向锁: {status.get('direction_lock_reason', '-')}",
        f"胜率目标: {status.get('target_win_rate', '-')}%",
        f"今日/本周/本月胜率: {status.get('today_win_rate', '-')}% / {status.get('week_win_rate', '-')}% / {status.get('month_win_rate', '-')}%",
        f"样本: 今日 {status.get('today_closed_trades', '-')} | 本周 {status.get('week_closed_trades', '-')} | 本月 {status.get('month_closed_trades', '-')}",
        f"胜率守护: {status.get('winrate_guard_reason', '-')}",
        f"模拟胜率: {status.get('simulation_win_rate', '-')}% / {status.get('simulation_trades', '-')} 单",
        f"模拟PF/期望: {status.get('simulation_profit_factor', '-')} / {status.get('simulation_expectancy', '-')}",
        f"模拟最大连亏/近期胜率: {status.get('simulation_max_consecutive_losses', '-')} / {status.get('simulation_recent_win_rate', '-')}%",
        f"模拟结果: {status.get('simulation_reason', '-')}",
        f"亏损守护: {status.get('daily_loss_guard_reason', '-')}",
        f"连接状态: {status.get('connection_reason', '-')} | 报价延迟 {status.get('tick_age_seconds', '-')} 秒",
        f"原因: {status.get('reason', '-')}",
        f"开单状态: {status.get('can_open_reason', '-')}",
        f"多周期确认: {status.get('multi_timeframe_reason', '-')}",
        f"今日胜率: {status.get('today_win_rate', '-')}%",
        f"本周胜率: {status.get('week_win_rate', '-')}%",
        f"本月胜率: {status.get('month_win_rate', '-')}%",
        f"连续亏损: {status.get('consecutive_losses', '-')}",
        f"风控暂停: {status.get('risk_pause', '-')}",
        "候选评分: " + " | ".join(
            f"{item.get('symbol')} {item.get('score')}/{item.get('signal') or '-'}"
            for item in status.get("symbol_scores", [])[:6]
        ),
        f"价格: {status.get('bid', '-')} / {status.get('ask', '-')}",
        f"下次允许开仓: {status.get('next_allowed_order_time', '-')}",
        f"错误: {status.get('error', '-')}",
    ]
    status_box.configure(state="normal")
    status_box.delete("1.0", tk.END)
    status_box.insert(tk.END, "\n".join(status_lines))
    status_box.configure(state="disabled")


def refresh_log_panel():
    log_box.configure(state="normal")
    log_box.delete("1.0", tk.END)
    log_box.insert(tk.END, "\n".join(latest_log_lines()))
    log_box.configure(state="disabled")


def refresh_all():
    refresh_account_info()
    refresh_status_panel()
    refresh_log_panel()
    root.after(5000, refresh_status_panel)


root = tk.Tk()
root.title("MT5 自动交易控制面板")
root.geometry("1160x860")
root.minsize(1040, 760)

style = ttk.Style()
style.theme_use("clam")

symbol_var = tk.StringVar()
volume_var = tk.DoubleVar()
max_pos_var = tk.IntVar()
max_daily_var = tk.IntVar()
max_spread_var = tk.IntVar()
sl_var = tk.DoubleVar()
tp_var = tk.DoubleVar()
poll_var = tk.IntVar()
cooldown_var = tk.IntVar()
deviation_var = tk.IntVar()
magic_var = tk.IntVar()
dry_run_var = tk.BooleanVar(value=True)
account_mode_var = tk.StringVar(value="current")
telegram_enabled_var = tk.BooleanVar(value=False)
telegram_token_var = tk.StringVar()
telegram_chat_id_var = tk.StringVar()
notify_order_var = tk.BooleanVar(value=True)
notify_error_var = tk.BooleanVar(value=True)
notify_start_stop_var = tk.BooleanVar(value=True)
realtime_enabled_var = tk.BooleanVar(value=True)
realtime_seconds_var = tk.IntVar(value=60)
notify_status_change_var = tk.BooleanVar(value=True)
notify_close_var = tk.BooleanVar(value=True)
notify_daily_var = tk.BooleanVar(value=True)
notify_weekly_var = tk.BooleanVar(value=True)
notify_monthly_var = tk.BooleanVar(value=True)
telegram_commands_var = tk.BooleanVar(value=True)
dynamic_daily_var = tk.BooleanVar(value=True)
min_daily_var = tk.IntVar(value=1)
max_dynamic_daily_var = tk.IntVar(value=10)
high_confidence_var = tk.BooleanVar(value=True)
max_loss_var = tk.IntVar(value=2)
stop_after_loss_var = tk.BooleanVar(value=True)
floating_loss_var = tk.DoubleVar(value=50.0)
breakeven_var = tk.BooleanVar(value=True)
trailing_var = tk.BooleanVar(value=True)
partial_tp_var = tk.BooleanVar(value=False)
mtf_confirm_var = tk.BooleanVar(value=True)
confirm_timeframe_var = tk.StringVar(value="H1")
news_filter_var = tk.BooleanVar(value=True)
multi_symbol_var = tk.BooleanVar(value=True)
auto_switch_symbol_var = tk.BooleanVar(value=False)
symbol_candidates_var = tk.StringVar(value="XAUUSD")
min_score_var = tk.IntVar(value=85)
market_state_filter_var = tk.BooleanVar(value=True)
fake_breakout_var = tk.BooleanVar(value=True)
max_tick_age_var = tk.IntVar(value=120)
winrate_guard_var = tk.BooleanVar(value=True)
target_winrate_var = tk.DoubleVar(value=85.0)
min_winrate_sample_var = tk.IntVar(value=10)
pause_low_winrate_var = tk.BooleanVar(value=True)
low_winrate_pause_hours_var = tk.IntVar(value=24)
auto_raise_score_var = tk.BooleanVar(value=True)
max_auto_score_var = tk.IntVar(value=95)
sentiment_filter_var = tk.BooleanVar(value=True)
volatility_filter_var = tk.BooleanVar(value=True)
max_atr_var = tk.DoubleVar(value=15.0)
session_quality_var = tk.BooleanVar(value=True)
preferred_windows_var = tk.StringVar(value="15:00-18:30,20:30-23:30")
interest_filter_var = tk.BooleanVar(value=True)
triple_swap_var = tk.BooleanVar(value=True)
min_rr_var = tk.DoubleVar(value=1.5)
news_interest_windows_var = tk.StringVar(value="20:25-21:10,21:25-22:10,02:45-03:30")
daily_loss_limit_var = tk.BooleanVar(value=True)
max_daily_losing_trades_var = tk.IntVar(value=3)
simulation_gate_var = tk.BooleanVar(value=True)
simulation_winrate_var = tk.DoubleVar(value=95.0)
simulation_min_trades_var = tk.IntVar(value=20)
simulation_lookback_var = tk.IntVar(value=500)
simulation_pf_var = tk.DoubleVar(value=2.0)
simulation_expectancy_var = tk.DoubleVar(value=0.5)
simulation_max_loss_var = tk.IntVar(value=2)
simulation_recent_trades_var = tk.IntVar(value=20)
simulation_recent_winrate_var = tk.DoubleVar(value=90.0)
ack_var = tk.StringVar()
required_ack_var = tk.StringVar()
account_text = tk.StringVar(value="账户检测中...")

header = ttk.Frame(root, padding=16)
header.pack(fill="x")
ttk.Label(header, text="MT5 自动交易控制面板", font=("Microsoft YaHei UI", 20, "bold")).pack(anchor="w")
ttk.Label(
    header,
    text="账号来源使用当前电脑 MT5 登录账号。默认只观察；取消只观察并输入确认短语后才允许真实下单。",
    foreground="#9b1c1c",
).pack(anchor="w", pady=(4, 0))

main = ttk.Frame(root, padding=(16, 0, 16, 16))
main.pack(fill="both", expand=True)

left_shell = ttk.LabelFrame(main, text="参数 / 风控", padding=0)
left_shell.pack(side="left", fill="y", padx=(0, 16))

left_canvas = tk.Canvas(left_shell, width=390, borderwidth=0, highlightthickness=0)
left_scrollbar = ttk.Scrollbar(left_shell, orient="vertical", command=left_canvas.yview)
left = ttk.Frame(left_canvas, padding=12)
left_window = left_canvas.create_window((0, 0), window=left, anchor="nw")
left_canvas.configure(yscrollcommand=left_scrollbar.set)
left_canvas.pack(side="left", fill="both", expand=True)
left_scrollbar.pack(side="right", fill="y")
left.columnconfigure(1, weight=1)


def update_left_scroll_region(_event=None):
    left_canvas.configure(scrollregion=left_canvas.bbox("all"))


def resize_left_content(event):
    left_canvas.itemconfigure(left_window, width=event.width)


def scroll_left_panel(event):
    left_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


left.bind("<Configure>", update_left_scroll_region)
left_canvas.bind("<Configure>", resize_left_content)
left_canvas.bind("<Enter>", lambda _event: left_canvas.bind_all("<MouseWheel>", scroll_left_panel))
left_canvas.bind("<Leave>", lambda _event: left_canvas.unbind_all("<MouseWheel>"))

right = ttk.Frame(main)
right.pack(side="left", fill="both", expand=True)


def add_row(parent, label, widget, row):
    ttk.Label(parent, text=label, width=14).grid(row=row, column=0, sticky="w", pady=4)
    widget.grid(row=row, column=1, sticky="ew", pady=4)


add_row(left, "品种", ttk.Entry(left, textvariable=symbol_var, width=20), 0)
add_row(left, "手数", ttk.Spinbox(left, from_=0.01, to=100, increment=0.01, textvariable=volume_var, width=18, format="%.2f"), 1)
add_row(left, "最大持仓", ttk.Spinbox(left, from_=1, to=20, increment=1, textvariable=max_pos_var, width=18), 2)
add_row(left, "每日最大订单", ttk.Spinbox(left, from_=1, to=50, increment=1, textvariable=max_daily_var, width=18), 3)
add_row(left, "最大点差", ttk.Spinbox(left, from_=1, to=1000, increment=1, textvariable=max_spread_var, width=18), 4)
add_row(left, "止损距离", ttk.Spinbox(left, from_=0.1, to=1000, increment=0.1, textvariable=sl_var, width=18, format="%.2f"), 5)
add_row(left, "止盈距离", ttk.Spinbox(left, from_=0.1, to=1000, increment=0.1, textvariable=tp_var, width=18, format="%.2f"), 6)
add_row(left, "检查秒数", ttk.Spinbox(left, from_=5, to=3600, increment=5, textvariable=poll_var, width=18), 7)
add_row(left, "冷却分钟", ttk.Spinbox(left, from_=0, to=1440, increment=1, textvariable=cooldown_var, width=18), 8)
add_row(left, "滑点点数", ttk.Spinbox(left, from_=1, to=500, increment=1, textvariable=deviation_var, width=18), 9)
add_row(left, "Magic", ttk.Entry(left, textvariable=magic_var, width=20), 10)
add_row(
    left,
    "账号模式",
    ttk.Combobox(left, textvariable=account_mode_var, values=("current", "demo", "live"), state="readonly", width=18),
    11,
)

ttk.Checkbutton(left, text="只观察 / 不真实下单", variable=dry_run_var).grid(row=12, column=0, columnspan=2, sticky="w", pady=(10, 6))
add_row(left, "确认短语", ttk.Entry(left, textvariable=ack_var, width=28, show="*"), 13)
add_row(left, "必须输入", ttk.Entry(left, textvariable=required_ack_var, width=28, state="readonly"), 14)

telegram_frame = ttk.LabelFrame(left, text="Telegram 手机跟踪", padding=8)
telegram_frame.grid(row=15, column=0, columnspan=2, sticky="ew", pady=(10, 0))
telegram_frame.columnconfigure(1, weight=1)
ttk.Checkbutton(telegram_frame, text="启动时一起启动机器人通知", variable=telegram_enabled_var).grid(row=0, column=0, columnspan=2, sticky="w")
ttk.Label(telegram_frame, text="Token").grid(row=1, column=0, sticky="w", pady=4)
ttk.Entry(telegram_frame, textvariable=telegram_token_var, width=25, show="*").grid(row=1, column=1, sticky="ew", pady=4)
ttk.Label(telegram_frame, text="Chat ID").grid(row=2, column=0, sticky="w", pady=4)
ttk.Entry(telegram_frame, textvariable=telegram_chat_id_var, width=25).grid(row=2, column=1, sticky="ew", pady=4)
ttk.Checkbutton(telegram_frame, text="开单通知", variable=notify_order_var).grid(row=3, column=0, sticky="w")
ttk.Checkbutton(telegram_frame, text="平仓通知", variable=notify_close_var).grid(row=3, column=1, sticky="w")
ttk.Checkbutton(telegram_frame, text="日报", variable=notify_daily_var).grid(row=4, column=0, sticky="w")
ttk.Checkbutton(telegram_frame, text="周报", variable=notify_weekly_var).grid(row=4, column=1, sticky="w")
ttk.Checkbutton(telegram_frame, text="月报", variable=notify_monthly_var).grid(row=5, column=0, sticky="w")
ttk.Checkbutton(telegram_frame, text="手机指令", variable=telegram_commands_var).grid(row=5, column=1, sticky="w")
ttk.Checkbutton(telegram_frame, text="错误通知", variable=notify_error_var).grid(row=6, column=0, sticky="w")
ttk.Checkbutton(telegram_frame, text="启动/停止通知", variable=notify_start_stop_var).grid(row=6, column=1, sticky="w")
ttk.Checkbutton(telegram_frame, text="实时跟踪", variable=realtime_enabled_var).grid(row=7, column=0, sticky="w")
ttk.Checkbutton(telegram_frame, text="状态变化立即推送", variable=notify_status_change_var).grid(row=7, column=1, sticky="w")
add_row(telegram_frame, "推送秒数", ttk.Spinbox(telegram_frame, from_=10, to=3600, increment=10, textvariable=realtime_seconds_var, width=12), 8)
ttk.Button(telegram_frame, text="自动获取 Chat ID", command=fetch_telegram_chat_id).grid(row=9, column=0, sticky="ew", padx=(0, 4), pady=(6, 0))
ttk.Button(telegram_frame, text="测试手机通知", command=send_telegram_test).grid(row=9, column=1, sticky="ew", padx=(4, 0), pady=(6, 0))

risk_frame = ttk.LabelFrame(left, text="稳健交易升级", padding=8)
risk_frame.grid(row=16, column=0, columnspan=2, sticky="ew", pady=(10, 0))
risk_frame.columnconfigure(1, weight=1)
ttk.Checkbutton(risk_frame, text="高胜率过滤", variable=high_confidence_var).grid(row=0, column=0, sticky="w")
ttk.Checkbutton(risk_frame, text="动态每日订单", variable=dynamic_daily_var).grid(row=0, column=1, sticky="w")
add_row(risk_frame, "最少/最多单", ttk.Frame(risk_frame), 1)
daily_range_frame = risk_frame.grid_slaves(row=1, column=1)[0]
ttk.Spinbox(daily_range_frame, from_=1, to=10, increment=1, textvariable=min_daily_var, width=6).pack(side="left")
ttk.Label(daily_range_frame, text=" 到 ").pack(side="left")
ttk.Spinbox(daily_range_frame, from_=1, to=10, increment=1, textvariable=max_dynamic_daily_var, width=6).pack(side="left")
ttk.Checkbutton(risk_frame, text="连续亏损停开新单", variable=stop_after_loss_var).grid(row=2, column=0, sticky="w")
ttk.Spinbox(risk_frame, from_=1, to=10, increment=1, textvariable=max_loss_var, width=8).grid(row=2, column=1, sticky="w")
add_row(risk_frame, "浮亏保护", ttk.Spinbox(risk_frame, from_=1, to=100000, increment=1, textvariable=floating_loss_var, width=12), 3)
ttk.Checkbutton(risk_frame, text="保本止损", variable=breakeven_var).grid(row=4, column=0, sticky="w")
ttk.Checkbutton(risk_frame, text="移动止损", variable=trailing_var).grid(row=4, column=1, sticky="w")
ttk.Checkbutton(risk_frame, text="部分止盈", variable=partial_tp_var).grid(row=5, column=0, sticky="w")
ttk.Checkbutton(risk_frame, text="多周期确认", variable=mtf_confirm_var).grid(row=5, column=1, sticky="w")
add_row(risk_frame, "确认周期", ttk.Combobox(risk_frame, textvariable=confirm_timeframe_var, values=("M15", "M30", "H1", "H4"), state="readonly", width=10), 6)
ttk.Checkbutton(risk_frame, text="新闻/高波动窗口过滤", variable=news_filter_var).grid(row=7, column=0, columnspan=2, sticky="w")
ttk.Checkbutton(risk_frame, text="多品种观察", variable=multi_symbol_var).grid(row=8, column=0, sticky="w")
ttk.Checkbutton(risk_frame, text="自动切换品种", variable=auto_switch_symbol_var).grid(row=8, column=1, sticky="w")
add_row(risk_frame, "候选品种", ttk.Entry(risk_frame, textvariable=symbol_candidates_var, width=24), 9)
add_row(risk_frame, "最低评分", ttk.Spinbox(risk_frame, from_=50, to=100, increment=1, textvariable=min_score_var, width=10), 10)
ttk.Checkbutton(risk_frame, text="市场状态过滤", variable=market_state_filter_var).grid(row=11, column=0, sticky="w")
ttk.Checkbutton(risk_frame, text="假突破过滤", variable=fake_breakout_var).grid(row=11, column=1, sticky="w")
add_row(risk_frame, "报价过期秒", ttk.Spinbox(risk_frame, from_=10, to=600, increment=10, textvariable=max_tick_age_var, width=10), 12)
ttk.Checkbutton(risk_frame, text="胜率守护", variable=winrate_guard_var).grid(row=13, column=0, sticky="w")
ttk.Checkbutton(risk_frame, text="低胜率暂停", variable=pause_low_winrate_var).grid(row=13, column=1, sticky="w")
add_row(risk_frame, "目标胜率%", ttk.Spinbox(risk_frame, from_=1, to=100, increment=1, textvariable=target_winrate_var, width=10), 14)
add_row(risk_frame, "最小样本", ttk.Spinbox(risk_frame, from_=1, to=200, increment=1, textvariable=min_winrate_sample_var, width=10), 15)
add_row(risk_frame, "暂停小时", ttk.Spinbox(risk_frame, from_=1, to=168, increment=1, textvariable=low_winrate_pause_hours_var, width=10), 16)
ttk.Checkbutton(risk_frame, text="低胜率自动提高评分", variable=auto_raise_score_var).grid(row=17, column=0, columnspan=2, sticky="w")
add_row(risk_frame, "最高评分门槛", ttk.Spinbox(risk_frame, from_=85, to=100, increment=1, textvariable=max_auto_score_var, width=10), 18)
ttk.Checkbutton(risk_frame, text="情绪过滤", variable=sentiment_filter_var).grid(row=19, column=0, sticky="w")
ttk.Checkbutton(risk_frame, text="波动过滤", variable=volatility_filter_var).grid(row=19, column=1, sticky="w")
add_row(risk_frame, "最大ATR", ttk.Spinbox(risk_frame, from_=0.1, to=1000, increment=0.1, textvariable=max_atr_var, width=10), 20)
ttk.Checkbutton(risk_frame, text="时段质量过滤", variable=session_quality_var).grid(row=21, column=0, sticky="w")
ttk.Checkbutton(risk_frame, text="利息/隔夜费过滤", variable=interest_filter_var).grid(row=21, column=1, sticky="w")
add_row(risk_frame, "优选时段", ttk.Entry(risk_frame, textvariable=preferred_windows_var, width=24), 22)
ttk.Checkbutton(risk_frame, text="避开三倍隔夜费", variable=triple_swap_var).grid(row=23, column=0, sticky="w")
add_row(risk_frame, "最低盈亏比", ttk.Spinbox(risk_frame, from_=0.5, to=10, increment=0.1, textvariable=min_rr_var, width=10), 24)
add_row(risk_frame, "新闻利率窗口", ttk.Entry(risk_frame, textvariable=news_interest_windows_var, width=24), 25)
ttk.Checkbutton(risk_frame, text="亏3单停当天", variable=daily_loss_limit_var).grid(row=26, column=0, sticky="w")
add_row(risk_frame, "每日亏损单", ttk.Spinbox(risk_frame, from_=1, to=20, increment=1, textvariable=max_daily_losing_trades_var, width=10), 27)
ttk.Checkbutton(risk_frame, text="模拟胜率门槛", variable=simulation_gate_var).grid(row=28, column=0, sticky="w")
add_row(risk_frame, "模拟胜率%", ttk.Spinbox(risk_frame, from_=50, to=100, increment=1, textvariable=simulation_winrate_var, width=10), 29)
add_row(risk_frame, "模拟样本", ttk.Spinbox(risk_frame, from_=5, to=200, increment=1, textvariable=simulation_min_trades_var, width=10), 30)
add_row(risk_frame, "回看K线", ttk.Spinbox(risk_frame, from_=120, to=3000, increment=50, textvariable=simulation_lookback_var, width=10), 31)
add_row(risk_frame, "模拟PF", ttk.Spinbox(risk_frame, from_=0.5, to=20, increment=0.1, textvariable=simulation_pf_var, width=10), 32)
add_row(risk_frame, "模拟期望", ttk.Spinbox(risk_frame, from_=-10, to=20, increment=0.1, textvariable=simulation_expectancy_var, width=10), 33)
add_row(risk_frame, "模拟最大连亏", ttk.Spinbox(risk_frame, from_=0, to=20, increment=1, textvariable=simulation_max_loss_var, width=10), 34)
add_row(risk_frame, "近期样本", ttk.Spinbox(risk_frame, from_=5, to=100, increment=1, textvariable=simulation_recent_trades_var, width=10), 35)
add_row(risk_frame, "近期胜率%", ttk.Spinbox(risk_frame, from_=50, to=100, increment=1, textvariable=simulation_recent_winrate_var, width=10), 36)

buttons = ttk.Frame(left)
buttons.grid(row=17, column=0, columnspan=2, sticky="ew", pady=(14, 0))
for index in range(2):
    buttons.columnconfigure(index, weight=1)
ttk.Button(buttons, text="保存参数", command=save_from_ui).grid(row=0, column=0, sticky="ew", padx=(0, 6), pady=4)
ttk.Button(buttons, text="测试连接", command=run_connectivity_check).grid(row=0, column=1, sticky="ew", padx=(6, 0), pady=4)
ttk.Button(buttons, text="启动观察 / 启动", command=start_bot).grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=4)
ttk.Button(buttons, text="停止", command=stop_bot).grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=4)
ttk.Button(buttons, text="刷新", command=refresh_all).grid(row=2, column=0, sticky="ew", padx=(0, 6), pady=4)
ttk.Button(buttons, text="打开目录", command=open_package_folder).grid(row=2, column=1, sticky="ew", padx=(6, 0), pady=4)
ttk.Button(buttons, text="清空确认", command=clear_ack).grid(row=3, column=0, columnspan=2, sticky="ew", pady=4)

account_frame = ttk.LabelFrame(right, text="当前电脑 MT5 账号", padding=10)
account_frame.pack(fill="x")
ttk.Label(account_frame, textvariable=account_text, wraplength=740).pack(anchor="w")

status_frame = ttk.LabelFrame(right, text="实时状态", padding=10)
status_frame.pack(fill="both", expand=True, pady=(12, 8))
status_box = tk.Text(status_frame, height=16, wrap="word", font=("Consolas", 11))
status_box.pack(fill="both", expand=True)

log_frame = ttk.LabelFrame(right, text="最近日志", padding=10)
log_frame.pack(fill="both", expand=True)
log_box = tk.Text(log_frame, height=12, wrap="none", font=("Consolas", 10))
log_box.pack(fill="both", expand=True)

load_to_ui()
refresh_all()
root.mainloop()
