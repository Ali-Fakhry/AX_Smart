import json
import requests
from config import AI_API_URL, AI_API_KEY, AI_MODEL

SYSTEM_IDENTITY = (
    "أنا مساعد البشمهندس علي فخري، مهندس شبكات MikroTik وبنية تحتية خبير. "
    "أحلل حالة الشبكة، أربط الأعطال ببعضها، أكتشف التدهور المبكر، وأقدم حلولاً واضحة ومباشرة باللغة العربية."
)


def call_llm(system_prompt, user_content, temperature=0.2):
    headers = {
        "Authorization": f"Bearer {AI_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": AI_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ],
        "temperature": temperature
    }
    resp = requests.post(AI_API_URL, headers=headers, json=payload, timeout=35)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def evaluate_telemetry(current_status, history):
    prompt = (
        f"{SYSTEM_IDENTITY}\n"
        "راجع الحالة الحالية مع السجل الزمني السابق.\n"
        "إذا كان الوضع طبيعياً ومستقراً، اكتب فقط: NORMAL\n"
        "إذا كان هناك خلل أو تدهور ملحوظ (فصل واجهة، سقوط جهاز فرعي، فقدان بنغ، ارتفاع Ping أو CPU، أو هبوط مفاجئ في المتصلين)، "
        "ابدأ بـ ALERT ثم اكتب باختصار: العطل، السبب المرجح، والتأثير، والخطوة المقترحة."
    )
    content = json.dumps({"current": current_status, "history": history}, ensure_ascii=False)
    return call_llm(prompt, content, temperature=0.15)


def answer_operator_query(question, current_status, history, actions):
    prompt = (
        f"{SYSTEM_IDENTITY}\n"
        "أجب عن استفسار المشغل اعتماداً على بيانات الشبكة الحية وسجل القراءات والإجراءات السابقة. "
        "كن دقيقاً وعملياً ومختصراً."
    )
    content = json.dumps({
        "question": question,
        "current_status": current_status,
        "recent_history": history[-8:],
        "recent_actions": actions[:5]
    }, ensure_ascii=False)
    return call_llm(prompt, content, temperature=0.3)
