# Patch redis to force RESP2 protocol for Celery connection to older Redis server on Windows
try:
    import redis

    # Generic monkey-patch on redis.Connection
    _orig_init = redis.Connection.__init__
    def _patched_init(self, *args, **kwargs):
        kwargs['protocol'] = 2
        kwargs['maint_notifications_config'] = None
        _orig_init(self, *args, **kwargs)
    redis.Connection.__init__ = _patched_init

    # Also patch SSLConnection if it exists
    if hasattr(redis, 'SSLConnection'):
        _orig_ssl_init = redis.SSLConnection.__init__
        def _patched_ssl_init(self, *args, **kwargs):
            kwargs['protocol'] = 2
            kwargs['maint_notifications_config'] = None
            _orig_ssl_init(self, *args, **kwargs)
        redis.SSLConnection.__init__ = _patched_ssl_init
except ImportError:
    pass

from .celery import app as celery_app

__all__ = ("celery_app",)
