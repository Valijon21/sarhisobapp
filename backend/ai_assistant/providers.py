import base64
import datetime
import json
import logging
import re
import time

import requests
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger("ai_assistant")


class AIProviderBase:
    def generate(self, prompt, system_instruction=None) -> str:
        raise NotImplementedError


class GeminiProvider(AIProviderBase):
    def __init__(self, api_key, model=None):
        self.api_key = api_key
        model = model or settings.GEMINI_MODEL
        self.url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    def generate(self, prompt, system_instruction=None, audio=None) -> str:
        """`audio` is an optional (bytes, mime_type) pair sent inline next to the prompt."""
        headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}
        parts = [{"text": prompt}]
        if audio:
            parts.append({"inlineData": {"mimeType": audio[1], "data": base64.b64encode(audio[0]).decode()}})
        payload = {"contents": [{"parts": parts}]}
        if system_instruction:
            payload["systemInstruction"] = {"parts": [{"text": system_instruction}]}

        # JSON mode only when JSON was asked for: it turns plain-text answers (insights) into JSON objects.
        if "json" in f"{prompt} {system_instruction or ''}".lower():
            payload["generationConfig"] = {"responseMimeType": "application/json", "temperature": 0.2}

        try:
            res = self._post(headers, payload, timeout=60 if audio else 15)
            res.raise_for_status()
            candidates = res.json().get("candidates") or []
            parts = candidates[0].get("content", {}).get("parts") if candidates else None
            if not parts:
                reason = candidates[0].get("finishReason") if candidates else "no_candidates"
                raise ValueError(f"Gemini returned no text ({reason})")
            return parts[0]["text"]
        except Exception as e:
            logger.error(f"Gemini API request failed: {type(e).__name__}: {e}")
            raise

    def _post(self, headers, payload, timeout):
        # One retry for rate limits and transient server errors.
        res = requests.post(self.url, headers=headers, json=payload, timeout=timeout)
        if res.status_code in (429, 500, 502, 503, 504):
            time.sleep(1.5)
            res = requests.post(self.url, headers=headers, json=payload, timeout=timeout)
        return res


class DeepSeekProvider(AIProviderBase):
    def __init__(self, api_key):
        self.api_key = api_key
        self.url = "https://api.deepseek.com/chat/completions"

    def generate(self, prompt, system_instruction=None) -> str:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": "deepseek-chat",
            "messages": messages,
        }
        
        # Only request JSON format if "json" is mentioned in prompt/system to avoid 400 error
        has_json_instruction = any(
            "json" in m["content"].lower() for m in messages
        )
        if has_json_instruction:
            payload["response_format"] = {"type": "json_object"}

        try:
            res = requests.post(self.url, headers=headers, json=payload, timeout=25)
            res.raise_for_status()
            res_json = res.json()
            return res_json["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"DeepSeek API request failed: {e}")
            raise e


class MockAIProvider(AIProviderBase):
    def generate(self, prompt, system_instruction=None) -> str:
        # Prompt analysis to mock responses for tests and local setups
        # System instruction typically requests JSON format
        normalized = prompt.lower()
        now = timezone.now()

        # Default fallback reply details
        intent = "UNKNOWN"
        entities = {}
        requires_confirmation = False
        reply = "Kechirasiz, buyrug'ingizni tushunolmadim. Iltimos, boshqacharoq yozib ko'ring."

        # Intent 1: DAILY_PLAN
        if any(w in normalized for w in ["rejam", "reja", "plan", "bugun"]):
            intent = "DAILY_PLAN"
            reply = "Bugungi kun uchun vazifalaringiz va odatlaringiz ro'yxatini shakllantiryapman. Barcha vazifalaringiz o'z vaqtida bajarilishini tilayman!"

        # Intent 2: CREATE_REMINDER
        elif any(w in normalized for w in ["eslat", "reminder", "signal", "alarm"]):
            intent = "CREATE_REMINDER"
            requires_confirmation = True

            # Simple Title extraction
            title = "Yangi eslatma"
            title_match = re.search(r"title=([^,\s]+)", prompt)
            if title_match:
                title = title_match.group(1).replace("_", " ")
            elif "dori" in normalized:
                title = "Dori ichish"
            elif "bob" in normalized:
                title = "Bob bilan uchrashuv"

            # Time calculation
            remind_at = (now + datetime.timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0)
            if "ertaga" in normalized:
                remind_at = now + datetime.timedelta(days=1)
            if "bugun" in normalized:
                remind_at = now + datetime.timedelta(hours=2)

            # Check time formatting match in tests
            time_match = re.search(r"remind_at=([^\s,]+)", prompt)
            if time_match:
                try:
                    from django.utils.dateparse import parse_datetime

                    remind_at = parse_datetime(time_match.group(1))
                except Exception:
                    pass

            entities = {"title": title, "remind_at": remind_at.isoformat() if remind_at else now.isoformat()}
            reply = f"Muvaffaqiyatli eslatma qo'shish taklif qilindi: '{title}' ({remind_at.strftime('%Y-%m-%d %H:%M')}). Tasdiqlaysizmi?"

        # Intent 3: CREATE_TASK
        elif any(w in normalized for w in ["vazifa", "task", "ish"]):
            intent = "CREATE_TASK"
            requires_confirmation = True

            title = "Yangi vazifa"
            title_match = re.search(r"title=([^,\s]+)", prompt)
            if title_match:
                title = title_match.group(1).replace("_", " ")
            elif "sut" in normalized:
                title = "Sut sotib olish"
            elif "kitob" in normalized:
                title = "Kitob o'qish"

            entities = {"title": title, "priority": "MEDIUM"}
            reply = f"Siz uchun '{title}' nomli yangi vazifa yaratmoqchiman. Buning uchun tasdiqlaysizmi?"

        # Intent 4: COMPLETE_TASK
        elif any(w in normalized for w in ["bajarildi", "yakunla", "complete"]):
            intent = "COMPLETE_TASK"
            requires_confirmation = True

            task_id = None
            id_match = re.search(r"task_id=([a-f0-9\-]+)", prompt)
            if id_match:
                task_id = id_match.group(1)

            entities = {"task_id": task_id}
            reply = "Ushbu vazifani bajarildi deb belgilashni xohlaysizmi?"

        # Intent 5: RESCHEDULE_TASK
        elif any(w in normalized for w in ["reschedule", "resurs", "vaqtini o'zgartir"]):
            intent = "RESCHEDULE_TASK"
            requires_confirmation = True

            task_id = None
            id_match = re.search(r"task_id=([a-f0-9\-]+)", prompt)
            if id_match:
                task_id = id_match.group(1)

            new_date = (now + datetime.timedelta(days=2)).isoformat()

            entities = {"task_id": task_id, "due_at": new_date}
            reply = "Vazifa vaqtini o'zgartirishni tasdiqlaysizmi?"

        # Intent 6: LIST_TASKS
        elif any(w in normalized for w in ["ko'rsat", "list", "qidir", "find"]):
            intent = "LIST_TASKS"
            search_query = ""
            search_match = re.search(r"search=([^,\s]+)", prompt)
            if search_match:
                search_query = search_match.group(1)
            elif "bob" in normalized:
                search_query = "bob"

            entities = {"search": search_query}
            reply = f"Qidiruv natijalarini filterlayapman: '{search_query}'"

        response_dict = {
            "intent": intent,
            "entities": entities,
            "requires_confirmation": requires_confirmation,
            "reply": reply,
        }
        return json.dumps(response_dict)


def get_ai_provider() -> AIProviderBase:
    choice = getattr(settings, "AI_PROVIDER", "")
    deepseek_key = getattr(settings, "DEEPSEEK_API_KEY", None)
    gemini_key = getattr(settings, "GEMINI_API_KEY", None)

    if choice == "gemini" and gemini_key:
        return GeminiProvider(gemini_key)
    if choice in ("", "deepseek") and deepseek_key:
        return DeepSeekProvider(deepseek_key)
    if choice == "" and gemini_key:
        return GeminiProvider(gemini_key)
    if choice:
        logger.warning("AI_PROVIDER=%s has no usable API key; using the mock provider", choice)
    return MockAIProvider()
