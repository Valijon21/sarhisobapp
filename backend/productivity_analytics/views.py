import json
from django.core.cache import cache
import structlog
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from productivity_analytics.services import get_productivity_stats
from ai_assistant.providers import get_ai_provider
from common.local_time import user_localdate, user_timezone

logger = structlog.get_logger(__name__)


class ProductivityStatsView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        range_type = request.query_params.get("range", "week").strip().lower()
        if range_type not in ["week", "month"]:
            range_type = "week"

        cache_key = f"user_analytics_{request.user.id}_{range_type}_{user_timezone(request.user)}_{user_localdate(request.user)}"
        cached_stats = cache.get(cache_key)
        if cached_stats is not None:
            return Response(cached_stats)

        try:
            stats = get_productivity_stats(request.user, range_type=range_type)
            cache.set(cache_key, stats, timeout=300)  # Cache for 5 minutes
            return Response(stats)
        except Exception:
            logger.exception("request_failed")
            return Response(
                {"error": "Statistika yuklashda xatolik yuz berdi."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AIProductivityInsightsView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        range_type = request.query_params.get("range", "week").strip().lower()
        if range_type not in ["week", "month"]:
            range_type = "week"

        cache_key = f"user_ai_insights_{request.user.id}_{range_type}_{user_timezone(request.user)}_{user_localdate(request.user)}"
        cached_insights = cache.get(cache_key)
        if cached_insights is not None:
            return Response({"insights": cached_insights})

        try:
            stats = get_productivity_stats(request.user, range_type=range_type)
            
            prompt = (
                f"Tahlil qilinadigan ma'lumotlar:\n"
                f"{json.dumps(stats, indent=2)}\n\n"
                f"Siz Sarhisob shaxsiy yordamchisining aqlli analizatorisiz. "
                f"Ushbu odatlar, eslatmalar va vazifalar bajarilishi statistikasini tahlil qibly, "
                f"foydalanuvchiga unumdorlik bo'yicha diagnostika va tavsiyalar bering. "
                f"Xulosa faqat va faqat o'zbek tilida, markdown formatida, samimiy va dalillarga asoslangan bo'lishi kerak. "
                f"Ushbu bo'limlarni o'z ichiga olsin:\n"
                f"1. 📊 Haftalik/Oylik faollik tahlili (Statistikaga asoslangan qisqa sharh)\n"
                f"2. 🌟 Yutuqlar va muvaffaqiyatlar (Bajarilgan ishlar va streak odatlar e'tirofi)\n"
                f"3. ⚠️ Diqqat talab qiladigan jihatlar (Kechikkan vazifalar va o'tkazib yuborilgan eslatmalar tahlili)\n"
                f"4. 💡 Unumdorlikni oshirish uchun 2-3 ta amaliy tavsiya.\n"
                f"Matn juda cho'zilib ketmasin va gaplar qisqa va amaliy tavsiyalardan iborat bo'lsin."
            )
            
            provider = get_ai_provider()
            sys_instruction = (
                "Siz foydalanuvchilarning unumdorlik diagnostikasini o'zbek tilida yozib beruvchi aqlli yo'l-yo'riq assistentisiz. "
                "Markdown formatda aniq va o'qishli matn tayyorlang."
            )
            raw_insights = provider.generate(prompt, system_instruction=sys_instruction)
            
            # If the response is mock JSON, extract reply key text
            if raw_insights.strip().startswith("{") and "reply" in raw_insights:
                try:
                    parsed_json = json.loads(raw_insights)
                    raw_insights = parsed_json.get("reply", raw_insights)
                except Exception:
                    pass
            
            cache.set(cache_key, raw_insights, timeout=3600)  # Cache for 1 hour
            return Response({"insights": raw_insights})
            
        except Exception:
            logger.exception("request_failed")
            return Response(
                {"error": "AI Diagnostika hisobotini yaratishda xatolik yuz berdi."}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
