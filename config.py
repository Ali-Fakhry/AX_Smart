from zoneinfo import ZoneInfo

# ================= إعدادات MikroTik =================
MIKROTIK_HOST = "192.168.88.1"
MIKROTIK_API_PORT = 8728
MIKROTIK_SSH_PORT = 22
MIKROTIK_USER = "ai_ops"
MIKROTIK_PASS = "StrongPassword123"

# ================= إعدادات Telegram =================
TELEGRAM_TOKEN = "YOUR_BOT_TOKEN"
ALLOWED_CHAT_IDS = {123456789}  # ضع Chat ID الخاص بك فقط

# ================= إعدادات الذكاء الاصطناعي =================
AI_API_URL = "https://api.groq.com/openai/v1/chat/completions"
AI_API_KEY = "YOUR_GROQ_API_KEY"
AI_MODEL = "llama-3.3-70b-versatile"

# ================= إعدادات التشغيل والتوقيت =================
CAIRO_TZ = ZoneInfo("Africa/Cairo")
DB_PATH = "network_ai.db"
CHECK_INTERVAL = 60
PING_TARGET = "8.8.8.8"

# مراقبة الأجهزة الفرعية عبر Ping (الاسم : عنوان IP)
SUBNET_TARGETS = {
    "Sector-AP-1": "192.168.4.10",
    "WiFi-Node-1": "192.168.3.10",
    "Cam-NVR-1": "192.168.2.10",
}

# موعد التقرير اليومي التلقائي (9:00 صباحاً بتوقيت القاهرة)
DAILY_REPORT_HOUR = 9
DAILY_REPORT_MINUTE = 0

# الواجهات المسموح بإعادة تشغيلها تلقائياً أو بأمر آمن فقط
AUTO_HEAL_INTERFACES = ["ether2-wan-backup"]
ALLOWED_TOGGLE_INTERFACES = ["ether2-wan-backup", "wlan1"]
