import time
import requests
import threading
from datetime import datetime
from mikrotik_client import collect_status, restart_interface_safe
from database import init_db, log_telemetry, get_recent_telemetry, log_action, get_recent_actions
from ai_brain import evaluate_telemetry, answer_operator_query
from config import (
    TELEGRAM_TOKEN, ALLOWED_CHAT_IDS, CHECK_INTERVAL,
    AUTO_HEAL_INTERFACES, CAIRO_TZ,
    DAILY_REPORT_HOUR, DAILY_REPORT_MINUTE
)


def send_tg(chat_id, text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    for i in range(0, len(text), 4000):
        requests.post(url, json={"chat_id": chat_id, "text": text[i:i+4000]}, timeout=15)


def broadcast_alert(text):
    for cid in ALLOWED_CHAT_IDS:
        send_tg(cid, text)


def format_status_report(st):
    down_hosts = ", ".join(st.get("down_hosts", [])) or "لا يوجد"
    return (
        f"📊 *تقرير الشبكة ({st['timestamp']})*\n"
        f"• CPU: {st['cpu_load']}% | الرام المتاحة: {st['free_memory_mb']} MB\n"
        f"• Hotspot: {st['hotspot_users']} | PPPoE: {st['pppoe_users']}\n"
        f"• Ping Loss: {st['ping_loss_pct']}% | متوسط RTT: {st['avg_rtt_ms']} ms\n"
        f"• واجهات متوقفة: {', '.join(st['down_interfaces']) or 'لا يوجد'}\n"
        f"• أجهزة فرعية متوقفة: {down_hosts}\n"
        f"• مدة التشغيل: {st['uptime']}"
    )


def format_hosts_report(st):
    hosts = st.get("subnet_hosts", [])
    if not hosts:
        return "لم يتم ضبط عناوين IP فرعية في SUBNET_TARGETS."
    lines = ["📡 *حالة الأجهزة الفرعية (Ping):*"]
    for h in hosts:
        status_icon = "🟢 متصل" if h["up"] else "🔴 غير متاح"
        rtt_txt = f"{h['rtt_ms']} ms" if h["up"] else "Timeout"
        lines.append(f"• {h['label']} ({h['ip']}): {status_icon} | Loss {h['loss_pct']}% | RTT {rtt_txt}")
    return "\n".join(lines)


def format_daily_report(st, history):
    avg_cpu = round(sum(r["cpu"] for r in history) / len(history), 1) if history else st["cpu_load"]
    max_users = max(
        (r["hotspot"] + r["pppoe"] for r in history),
        default=(st["hotspot_users"] + st["pppoe_users"])
    )
    up_count = sum(1 for h in st.get("subnet_hosts", []) if h["up"])
    total_count = len(st.get("subnet_hosts", []))
    return (
        f"☀️ *التقرير اليومي للشبكة ({st['timestamp']})*\n\n"
        f"• الحالة العامة: {'مستقرة' if not st['down_interfaces'] and not st['down_hosts'] else 'توجد ملاحظات'}\n"
        f"• متوسط CPU الأخير: {avg_cpu}% | الرام المتاحة: {st['free_memory_mb']} MB\n"
        f"• المتصلون حالياً: Hotspot {st['hotspot_users']} | PPPoE {st['pppoe_users']} (أقصى قراءة حديثة: {max_users})\n"
        f"• الإنترنت ({st['ping_loss_pct']}% Loss): RTT {st['avg_rtt_ms']} ms\n"
        f"• الأجهزة الفرعية المتصلة: {up_count} من {total_count}\n"
        f"• الواجهات المتوقفة: {', '.join(st['down_interfaces']) or 'لا يوجد'}"
    )


def monitor_loop():
    high_loss_streak = 0
    last_daily_report_date = None

    while True:
        try:
            st = collect_status()
            log_telemetry(st)
            history = get_recent_telemetry(limit=15)

            # 1. الإصلاح التلقائي الآمن عند فقدان البنغ المتكرر
            if st["ping_loss_pct"] >= 75:
                high_loss_streak += 1
            else:
                high_loss_streak = 0

            if high_loss_streak >= 3:
                for iface in AUTO_HEAL_INTERFACES:
                    ok, msg = restart_interface_safe(iface)
                    log_action("auto_heal", f"restart {iface}", msg)
                    broadcast_alert(f"🔧 *إصلاح تلقائي:*\n{msg}")
                high_loss_streak = 0

            # 2. تنبيه فوري عند سقوط أجهزة فرعية
            if st.get("down_hosts"):
                broadcast_alert(
                    f"📡 *تنبيه أجهزة فرعية متوقفة ({st['timestamp']}):*\n"
                    + "\n".join(f"• {item}" for item in st["down_hosts"])
                )

            # 3. تحليل الذكاء الاصطناعي
            verdict = evaluate_telemetry(st, history)
            if verdict.startswith("ALERT"):
                broadcast_alert(f"🚨 *تنبيه ذكي من الشبكة*\n\n{verdict}")

            # 4. التقرير اليومي التلقائي الساعة 9:00 صباحاً بتوقيت القاهرة
            now_cairo = datetime.now(CAIRO_TZ)
            today_str = now_cairo.strftime("%Y-%m-%d")
            if (
                now_cairo.hour == DAILY_REPORT_HOUR
                and now_cairo.minute >= DAILY_REPORT_MINUTE
                and last_daily_report_date != today_str
            ):
                broadcast_alert(format_daily_report(st, history))
                last_daily_report_date = today_str

        except Exception as e:
            broadcast_alert(f"⚠️ خطأ أثناء المراقبة: {e}")

        time.sleep(CHECK_INTERVAL)


def handle_command(chat_id, text):
    cmd = text.strip()

    if cmd in ["/start", "/help"]:
        send_tg(
            chat_id,
            "أنا مساعد البشمهندس علي فخري لإدارة الشبكة.\n\n"
            "الأوامر المتاحة:\n"
            "• `/status` — الحالة اللحظية للشبكة والأجهزة الفرعية\n"
            "• `/hosts` — فحص تفصيلي لعناوين IP الفرعية عبر Ping\n"
            "• `/history` — آخر قراءات الأداء\n"
            "• `/actions` — سجل الإجراءات التلقائية واليدوية\n"
            "• `/restart <iface>` — إعادة تشغيل واجهة مسموح بها\n"
            "• أو اكتب أي سؤال فني عن حالة الشبكة وسيحلله الذكاء الاصطناعي."
        )
        return

    if cmd == "/status":
        st = collect_status()
        send_tg(chat_id, format_status_report(st))
        return

    if cmd == "/hosts":
        st = collect_status()
        send_tg(chat_id, format_hosts_report(st))
        return

    if cmd == "/history":
        rows = get_recent_telemetry(limit=6)
        lines = ["🕒 *آخر 6 قراءات:*"]
        for r in rows:
            lines.append(
                f"• {r['ts']} | CPU {r['cpu']}% | Users {r['hotspot'] + r['pppoe']} | Loss {r['loss_pct']}% | RTT {r['rtt_ms']}ms"
            )
        send_tg(chat_id, "\n".join(lines))
        return

    if cmd == "/actions":
        acts = get_recent_actions(limit=8)
        if not acts:
            send_tg(chat_id, "لا توجد إجراءات مسجلة حتى الآن.")
            return
        lines = ["📝 *سجل الإجراءات:*"]
        for a in acts:
            lines.append(f"• [{a['ts']}] ({a['source']}) {a['action']} -> {a['result']}")
        send_tg(chat_id, "\n".join(lines))
        return

    if cmd.startswith("/restart "):
        iface = cmd.split(" ", 1)[1].strip()
        ok, msg = restart_interface_safe(iface)
        log_action("telegram_cmd", f"restart {iface}", msg)
        send_tg(chat_id, ("✅ " if ok else "⛔ ") + msg)
        return

    # استفسار مفتوح يحلله الـ AI
    st = collect_status()
    history = get_recent_telemetry(limit=15)
    actions = get_recent_actions(limit=10)
    reply = answer_operator_query(cmd, st, history, actions)
    send_tg(chat_id, reply)


def telegram_polling_loop():
    offset = None
    while True:
        try:
            url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/getUpdates"
            params = {"timeout": 25, "offset": offset}
            resp = requests.get(url, params=params, timeout=35).json()
            for upd in resp.get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message") or {}
                chat_id = (msg.get("chat") or {}).get("id")
                text = msg.get("text")
                if not chat_id or not text:
                    continue
                if chat_id not in ALLOWED_CHAT_IDS:
                    send_tg(chat_id, "غير مصرح لك باستخدام هذا البوت.")
                    continue
                handle_command(chat_id, text)
        except Exception as e:
            print("Telegram polling error:", e)
            time.sleep(3)


if __name__ == "__main__":
    init_db()
    threading.Thread(target=monitor_loop, daemon=True).start()
    telegram_polling_loop()
