from django.urls import include, path
from rest_framework.routers import DefaultRouter

from notes.views import MediaAssetViewSet, NoteViewSet

router = DefaultRouter()
router.register(r"media-assets", MediaAssetViewSet, basename="media-asset")
router.register(r"", NoteViewSet, basename="note")

urlpatterns = [
    path("", include(router.urls)),
]

