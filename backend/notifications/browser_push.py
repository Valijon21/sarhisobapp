import json
from urllib.parse import urlsplit

import requests
from django.conf import settings

from common.telegram import TelegramDeliveryError
from notifications.models import BrowserPushSubscription


def browser_push_configured():
    return bool(settings.WEB_PUSH_PUBLIC_KEY and settings.WEB_PUSH_PRIVATE_KEY and settings.WEB_PUSH_SUBJECT)


def valid_push_endpoint(endpoint):
    url = urlsplit(endpoint)
    return url.scheme == "https" and url.netloc in {
        "fcm.googleapis.com", "updates.push.services.mozilla.com", "web.push.apple.com",
    } and bool(url.path.strip("/")) and not url.fragment


class PushHTTPSession(requests.Session):
    def post(self, url, **kwargs):
        return super().post(url, allow_redirects=False, **kwargs)


def send_browser_notification(notification):
    if not browser_push_configured():
        raise TelegramDeliveryError("browser_push_not_configured")
    from pywebpush import WebPushException, webpush

    subscriptions = BrowserPushSubscription.objects.filter(session__user=notification.user, session__is_active=True)
    sent = False
    uncertain = False
    with PushHTTPSession() as transport:
        for subscription in subscriptions:
            if not valid_push_endpoint(subscription.endpoint):
                continue
            try:
                response = webpush(
                    subscription_info={"endpoint": subscription.endpoint, "keys": {
                        "p256dh": subscription.p256dh, "auth": subscription.auth,
                    }},
                    data=json.dumps({"title": notification.title, "message": notification.message[:500]}),
                    vapid_private_key=settings.WEB_PUSH_PRIVATE_KEY,
                    vapid_claims={"sub": settings.WEB_PUSH_SUBJECT},
                    ttl=900, timeout=10, requests_session=transport,
                )
                sent = sent or response.status_code in (200, 201, 202)
            except WebPushException as exc:
                if exc.response is not None and exc.response.status_code in (404, 410):
                    subscription.delete()
                elif exc.response is not None and exc.response.status_code >= 500:
                    uncertain = True
            except requests.RequestException:
                uncertain = True
            except ValueError:
                continue
    if not sent:
        raise TelegramDeliveryError("browser_push_unconfirmed" if uncertain else "browser_push_undelivered", uncertain=uncertain)
