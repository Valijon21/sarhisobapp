from rest_framework import serializers

from notes.models import MediaAsset, Note


class MediaAssetSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = MediaAsset
        fields = ("id", "file", "file_url", "file_type", "duration", "created_at")
        read_only_fields = ("id", "file_url", "created_at")

    def get_file_url(self, obj):
        request = self.context.get("request")
        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)
        return obj.file.url if obj.file else None


class NoteSerializer(serializers.ModelSerializer):
    media_assets = MediaAssetSerializer(many=True, read_only=True)

    class Meta:
        model = Note
        fields = ("id", "title", "content", "media_assets", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")
