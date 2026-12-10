from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from notes.models import MediaAsset, Note
from reminders.models import Reminder, ReminderShare

User = get_user_model()


class NotesAPITests(APITestCase):
    def setUp(self):
        # Users
        self.user1 = User.objects.create_user(username="user1", email="user1@example.com", password="password123")  # nosec
        self.user2 = User.objects.create_user(username="user2", email="user2@example.com", password="password123")  # nosec

        # Notes for User 1
        self.note_user1_a = Note.objects.create(
            user=self.user1, title="Meeting with Bob", content="Discussing backend API structures"
        )
        self.note_user1_b = Note.objects.create(user=self.user1, title="Shopping List", content="Apples, bread, milk")

        # Notes for User 2
        self.note_user2 = Note.objects.create(
            user=self.user2, title="User 2 Secret Note", content="Private information"
        )

    def test_notes_list_contains_only_owners_notes(self):
        self.client.force_authenticate(user=self.user1)
        res = self.client.get("/api/v1/notes/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 2)
        # Verify titles
        titles = [n["title"] for n in res.data]
        self.assertIn("Meeting with Bob", titles)
        self.assertIn("Shopping List", titles)
        self.assertNotIn("User 2 Secret Note", titles)

    def test_notes_search_filtering(self):
        self.client.force_authenticate(user=self.user1)
        # Search "bob"
        res = self.client.get("/api/v1/notes/", {"search": "bob"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["title"], "Meeting with Bob")

        # Search "bread"
        res2 = self.client.get("/api/v1/notes/", {"search": "bread"})
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res2.data), 1)
        self.assertEqual(res2.data[0]["title"], "Shopping List")

        # Search non-existing
        res3 = self.client.get("/api/v1/notes/", {"search": "missing"})
        self.assertEqual(res3.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res3.data), 0)

    def test_note_crud(self):
        self.client.force_authenticate(user=self.user1)
        # Create
        res = self.client.post("/api/v1/notes/", {"title": "New Note", "content": "Description info"})
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        note_id = res.data["id"]

        # View details
        res_detail = self.client.get(f"/api/v1/notes/{note_id}/")
        self.assertEqual(res_detail.status_code, status.HTTP_200_OK)
        self.assertEqual(res_detail.data["title"], "New Note")

        # Update
        res_update = self.client.patch(f"/api/v1/notes/{note_id}/", {"content": "Updated content"})
        self.assertEqual(res_update.status_code, status.HTTP_200_OK)
        self.assertEqual(res_update.data["content"], "Updated content")

        # Delete
        res_delete = self.client.delete(f"/api/v1/notes/{note_id}/")
        self.assertEqual(res_delete.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Note.objects.filter(id=note_id).exists())

    def test_upload_audio_attachment(self):
        self.client.force_authenticate(user=self.user1)

        # Mock file binary content
        audio_content = b"\x00\x01\x02\x03\x04"
        uploaded_file = SimpleUploadedFile("voice.wav", audio_content, content_type="audio/wav")

        res = self.client.post(
            f"/api/v1/notes/{self.note_user1_a.id}/upload-audio/",
            {"file": uploaded_file, "duration": "15.5"},
            format="multipart",
        )

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIn("file_url", res.data)
        self.assertEqual(res.data["file_type"], "audio/wav")

        # Verify MediaAsset was created
        media_id = res.data["id"]
        media_asset = MediaAsset.objects.get(id=media_id)
        self.assertEqual(media_asset.user, self.user1)
        self.assertEqual(media_asset.note, self.note_user1_a)
        self.assertEqual(media_asset.duration.total_seconds(), 15.5)

        # Verify it loads with Notes list serialized
        res_notes = self.client.get(f"/api/v1/notes/{self.note_user1_a.id}/")
        self.assertEqual(len(res_notes.data["media_assets"]), 1)
        self.assertEqual(res_notes.data["media_assets"][0]["id"], str(media_id))

    def test_notes_user_isolation(self):
        # Authenticated as User 1
        self.client.force_authenticate(user=self.user1)
        # Try to modify User 2's note
        res = self.client.patch(f"/api/v1/notes/{self.note_user2.id}/", {"title": "Hacked"})
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

        # Try to upload audio to User 2's note
        audio_content = b"\x00\x01\x02"
        uploaded_file = SimpleUploadedFile("hack.wav", audio_content, content_type="audio/wav")
        res_upload = self.client.post(
            f"/api/v1/notes/{self.note_user2.id}/upload-audio/", {"file": uploaded_file}, format="multipart"
        )
        self.assertEqual(res_upload.status_code, status.HTTP_404_NOT_FOUND)

    def test_private_audio_is_available_to_owner_and_shared_reminder_recipient(self):
        with TemporaryDirectory() as media_root, self.settings(MEDIA_ROOT=media_root):
            asset = MediaAsset.objects.create(
                user=self.user1,
                file=SimpleUploadedFile("voice.wav", b"audio", content_type="audio/wav"),
            )
            url = asset.file.url
            self.assertEqual(self.client.get(url).status_code, status.HTTP_401_UNAUTHORIZED)

            self.client.force_authenticate(user=self.user1)
            owner = self.client.get(url, HTTP_ACCEPT="audio/wav")
            self.assertEqual(owner.status_code, status.HTTP_200_OK)
            # Reading the stream closes the response; an extra close() fires request_finished and, on
            # Postgres, closes the test transaction's connection.
            self.assertEqual(b"".join(owner.streaming_content), b"audio")

            self.client.force_authenticate(user=self.user2)
            self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)
            reminder = Reminder.objects.create(user=self.user1, title="Shared", audio_file=asset, remind_at=timezone.now())
            ReminderShare.objects.create(reminder=reminder, shared_by=self.user1, shared_with=self.user2)
            shared = self.client.get(url)
            self.assertEqual(shared.status_code, status.HTTP_200_OK)
            self.assertEqual(b"".join(shared.streaming_content), b"audio")

    def test_media_upload_requires_owned_note(self):
        self.client.force_authenticate(user=self.user1)
        result = self.client.post(
            reverse("media-asset-list"),
            {"note_id": str(self.note_user2.pk), "file": SimpleUploadedFile("voice.wav", b"audio", "audio/wav")},
            format="multipart",
        )
        self.assertEqual(result.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(MediaAsset.objects.exists())
