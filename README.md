# Network AI Agent (MikroTik + Telegram)

نظام مراقبة وإدارة ذكية لشبكات MikroTik باستخدام Python و RouterOS API و SSH مع بوت Telegram وتحليل AI.

## الملفات
- `config.py`: إعدادات الراوتر، تيليجرام، الـ AI، والأجهزة الفرعية.
- `database.py`: قاعدة بيانات SQLite لحفظ القراءات وسجل الإجراءات.
- `mikrotik_client.py`: جمع حالة الراوتر وفحص الأجهزة الفرعية عبر Ping وتنفيذ أوامر SSH الآمنة.
- `ai_brain.py`: تحليل حالة الشبكة والرد على الاستفسارات الفنية.
- `main.py`: حلقة المراقبة الدورية، التقرير اليومي، وبوت تيليجرام.

## التشغيل السريع
```bash
pip install -r requirements.txt
python main.py
```
