import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from tasks.models import Task, TaskPriority, TaskStatus

User = get_user_model()


class TaskModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="taskuser@example.com",
            password="testpassword123",  # nosec
            email="taskuser@example.com",
        )

    def test_create_minimal_task(self):
        task = Task.objects.create(user=self.user, title="Test Task")
        self.assertIsNotNone(task.id)
        self.assertIsInstance(task.id, uuid.UUID)
        self.assertEqual(task.title, "Test Task")
        self.assertEqual(task.priority, TaskPriority.MEDIUM)
        self.assertEqual(task.status, TaskStatus.PENDING)
        self.assertIsNone(task.description)
        self.assertIsNone(task.due_at)
        self.assertIsNone(task.estimated_duration)
        self.assertIsNone(task.category)
        self.assertIsNone(task.parent)

    def test_create_task_with_details(self):
        due_at = timezone.now() + timedelta(days=1)
        duration = timedelta(hours=2)
        task = Task.objects.create(
            user=self.user,
            title="Detailed Task",
            description="This is a detailed description.",
            priority=TaskPriority.HIGH,
            status=TaskStatus.IN_PROGRESS,
            category="Work",
            due_at=due_at,
            estimated_duration=duration,
        )
        self.assertEqual(task.priority, TaskPriority.HIGH)
        self.assertEqual(task.status, TaskStatus.IN_PROGRESS)
        self.assertEqual(task.description, "This is a detailed description.")
        self.assertEqual(task.category, "Work")
        self.assertEqual(task.due_at, due_at)
        self.assertEqual(task.estimated_duration, duration)

    def test_create_subtask_hierarchy(self):
        parent_task = Task.objects.create(user=self.user, title="Parent Task")
        child_task = Task.objects.create(user=self.user, title="Child Task", parent=parent_task)
        self.assertEqual(child_task.parent, parent_task)
        self.assertEqual(parent_task.subtasks.count(), 1)
        self.assertEqual(parent_task.subtasks.first(), child_task)


class TaskAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="taskuser@example.com",
            password="testpassword123",  # nosec
            email="taskuser@example.com",
        )
        self.other_user = User.objects.create_user(
            username="otheruser@example.com",
            password="testpassword123",  # nosec
            email="otheruser@example.com",
        )
        self.create_url = reverse("task_list_create")

    def test_create_task_success(self):
        self.client.force_authenticate(user=self.user)
        payload = {
            "title": "API Test Task",
            "description": "API Task description.",
            "priority": "high",
            "category": "Personal",
        }
        response = self.client.post(self.create_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["title"], "API Test Task")
        self.assertEqual(response.data["priority"], "high")
        self.assertEqual(response.data["category"], "Personal")

        # Verify db persistence
        self.assertTrue(Task.objects.filter(title="API Test Task", user=self.user).exists())

    def test_create_task_unauthenticated_fails(self):
        payload = {"title": "No Auth Task"}
        response = self.client.post(self.create_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(Task.objects.filter(title="No Auth Task").exists())

    def test_create_task_invalid_parent_fails(self):
        # Create a task owned by other_user
        other_task = Task.objects.create(user=self.other_user, title="Other User Task")

        self.client.force_authenticate(user=self.user)
        payload = {"title": "Subtask Injection", "parent": str(other_task.id)}
        response = self.client.post(self.create_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent", response.data)
        self.assertFalse(Task.objects.filter(title="Subtask Injection").exists())

    def test_update_task_success(self):
        self.client.force_authenticate(user=self.user)
        task = Task.objects.create(user=self.user, title="Initial Title", priority="medium")
        url = reverse("task_update", kwargs={"pk": task.id})
        payload = {"title": "Updated Title", "priority": "urgent", "description": "Updated desc"}
        response = self.client.patch(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Updated Title")
        self.assertEqual(response.data["priority"], "urgent")
        self.assertEqual(response.data["description"], "Updated desc")

        task.refresh_from_db()
        self.assertEqual(task.title, "Updated Title")
        self.assertEqual(task.priority, "urgent")

    def test_update_task_unauthorized_fails(self):
        task = Task.objects.create(user=self.other_user, title="Other User Title")
        self.client.force_authenticate(user=self.user)
        url = reverse("task_update", kwargs={"pk": task.id})
        payload = {"title": "Attempt Hack"}
        response = self.client.patch(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_task_circular_loop_fails(self):
        self.client.force_authenticate(user=self.user)
        task_a = Task.objects.create(user=self.user, title="Task A")
        task_b = Task.objects.create(user=self.user, title="Task B", parent=task_a)

        url = reverse("task_update", kwargs={"pk": task_a.id})
        payload = {"parent": str(task_b.id)}
        response = self.client.patch(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent", response.data)

    def test_update_task_status_cascades(self):
        self.client.force_authenticate(user=self.user)
        parent = Task.objects.create(user=self.user, title="Parent Task", status="pending")
        sub1 = Task.objects.create(user=self.user, title="Subtask 1", parent=parent, status="pending")
        sub2 = Task.objects.create(user=self.user, title="Subtask 2", parent=sub1, status="in_progress")

        url = reverse("task_update", kwargs={"pk": parent.id})
        payload = {"status": "completed"}
        response = self.client.patch(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        parent.refresh_from_db()
        sub1.refresh_from_db()
        sub2.refresh_from_db()

        self.assertEqual(parent.status, "completed")
        self.assertEqual(sub1.status, "completed")
        self.assertEqual(sub2.status, "completed")

    def test_delete_task_success(self):
        self.client.force_authenticate(user=self.user)
        task = Task.objects.create(user=self.user, title="To Be Deleted")
        url = reverse("task_delete", kwargs={"pk": task.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Task.objects.filter(id=task.id).exists())

    def test_delete_task_unauthorized_fails(self):
        task = Task.objects.create(user=self.other_user, title="Other User Title")
        self.client.force_authenticate(user=self.user)
        url = reverse("task_delete", kwargs={"pk": task.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Task.objects.filter(id=task.id).exists())

    def test_delete_task_cascades_subtasks(self):
        self.client.force_authenticate(user=self.user)
        parent = Task.objects.create(user=self.user, title="Parent Task")
        sub1 = Task.objects.create(user=self.user, title="Subtask 1", parent=parent)
        sub2 = Task.objects.create(user=self.user, title="Subtask 2", parent=sub1)

        url = reverse("task_delete", kwargs={"pk": parent.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(Task.objects.filter(id=parent.id).exists())
        self.assertFalse(Task.objects.filter(id=sub1.id).exists())
        self.assertFalse(Task.objects.filter(id=sub2.id).exists())

    def test_complete_task_success(self):
        self.client.force_authenticate(user=self.user)
        task = Task.objects.create(user=self.user, title="Active Task", status="pending")
        url = reverse("task_complete", kwargs={"pk": task.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "completed")

        task.refresh_from_db()
        self.assertEqual(task.status, "completed")

    def test_complete_task_unauthorized_fails(self):
        task = Task.objects.create(user=self.other_user, title="Other User Title", status="pending")
        self.client.force_authenticate(user=self.user)
        url = reverse("task_complete", kwargs={"pk": task.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        task.refresh_from_db()
        self.assertEqual(task.status, "pending")

    def test_complete_task_cascades_subtasks(self):
        self.client.force_authenticate(user=self.user)
        parent = Task.objects.create(user=self.user, title="Parent Task", status="pending")
        sub1 = Task.objects.create(user=self.user, title="Subtask 1", parent=parent, status="pending")
        sub2 = Task.objects.create(user=self.user, title="Subtask 2", parent=sub1, status="in_progress")

        url = reverse("task_complete", kwargs={"pk": parent.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        parent.refresh_from_db()
        sub1.refresh_from_db()
        sub2.refresh_from_db()

        self.assertEqual(parent.status, "completed")
        self.assertEqual(sub1.status, "completed")
        self.assertEqual(sub2.status, "completed")

    def test_list_tasks_success(self):
        self.client.force_authenticate(user=self.user)
        Task.objects.create(user=self.user, title="Task 1")
        Task.objects.create(user=self.user, title="Task 2")

        response = self.client.get(reverse("task_list_create"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    def test_list_tasks_filter_by_priority(self):
        self.client.force_authenticate(user=self.user)
        Task.objects.create(user=self.user, title="High Priority", priority="high")
        Task.objects.create(user=self.user, title="Low Priority", priority="low")

        url = reverse("task_list_create") + "?priority=high"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "High Priority")

    def test_list_tasks_ordering_priority_asc(self):
        self.client.force_authenticate(user=self.user)
        Task.objects.create(user=self.user, title="Medium Task", priority="medium")
        Task.objects.create(user=self.user, title="Low Task", priority="low")
        Task.objects.create(user=self.user, title="Urgent Task", priority="urgent")
        Task.objects.create(user=self.user, title="High Task", priority="high")

        url = reverse("task_list_create") + "?ordering=priority"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [task["title"] for task in response.data]
        self.assertEqual(titles, ["Low Task", "Medium Task", "High Task", "Urgent Task"])

    def test_list_tasks_ordering_priority_desc(self):
        self.client.force_authenticate(user=self.user)
        Task.objects.create(user=self.user, title="Medium Task", priority="medium")
        Task.objects.create(user=self.user, title="Low Task", priority="low")
        Task.objects.create(user=self.user, title="Urgent Task", priority="urgent")
        Task.objects.create(user=self.user, title="High Task", priority="high")

        url = reverse("task_list_create") + "?ordering=-priority"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [task["title"] for task in response.data]
        self.assertEqual(titles, ["Urgent Task", "High Task", "Medium Task", "Low Task"])

    def test_list_tasks_filter_by_category(self):
        self.client.force_authenticate(user=self.user)
        Task.objects.create(user=self.user, title="Work Task", category="Work")
        Task.objects.create(user=self.user, title="Home Task", category="Home")

        # Test case-insensitive
        url = reverse("task_list_create") + "?category=work"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Work Task")

    def test_list_tasks_ordering_category_asc(self):
        self.client.force_authenticate(user=self.user)
        Task.objects.create(user=self.user, title="B Task", category="Beta")
        Task.objects.create(user=self.user, title="A Task", category="Alpha")
        Task.objects.create(user=self.user, title="C Task", category="Gamma")

        url = reverse("task_list_create") + "?ordering=category"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [task["title"] for task in response.data]
        self.assertEqual(titles, ["A Task", "B Task", "C Task"])

    def test_list_tasks_ordering_category_desc(self):
        self.client.force_authenticate(user=self.user)
        Task.objects.create(user=self.user, title="B Task", category="Beta")
        Task.objects.create(user=self.user, title="A Task", category="Alpha")
        Task.objects.create(user=self.user, title="C Task", category="Gamma")

        url = reverse("task_list_create") + "?ordering=-category"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [task["title"] for task in response.data]
        self.assertEqual(titles, ["C Task", "B Task", "A Task"])

    def test_list_tasks_filter_by_status(self):
        self.client.force_authenticate(user=self.user)
        Task.objects.create(user=self.user, title="Pending Task", status="pending")
        Task.objects.create(user=self.user, title="In Progress Task", status="in_progress")

        url = reverse("task_list_create") + "?status=in_progress"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "In Progress Task")

    def test_list_tasks_ordering_status_asc(self):
        self.client.force_authenticate(user=self.user)
        Task.objects.create(user=self.user, title="Completed Task", status="completed")
        Task.objects.create(user=self.user, title="Pending Task", status="pending")
        Task.objects.create(user=self.user, title="In Progress Task", status="in_progress")

        url = reverse("task_list_create") + "?ordering=status"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [task["title"] for task in response.data]
        self.assertEqual(titles, ["Pending Task", "In Progress Task", "Completed Task"])

    def test_list_tasks_ordering_status_desc(self):
        self.client.force_authenticate(user=self.user)
        Task.objects.create(user=self.user, title="Completed Task", status="completed")
        Task.objects.create(user=self.user, title="Pending Task", status="pending")
        Task.objects.create(user=self.user, title="In Progress Task", status="in_progress")

        url = reverse("task_list_create") + "?ordering=-status"
        response = self.client.get(url)
        titles = [task["title"] for task in response.data]
        self.assertEqual(titles, ["Completed Task", "In Progress Task", "Pending Task"])

    def test_create_task_description_too_long_fails(self):
        self.client.force_authenticate(user=self.user)
        long_desc = "d" * 5001
        data = {"title": "Long Description Task", "description": long_desc}
        url = reverse("task_list_create")
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("description", response.data)

    def test_list_tasks_search(self):
        self.client.force_authenticate(user=self.user)
        Task.objects.create(user=self.user, title="Searchable Title", description="Normal text")
        Task.objects.create(user=self.user, title="Other", description="Searchable description here")
        Task.objects.create(user=self.user, title="Mismatched Title", description="Mismatched desc")

        url = reverse("task_list_create") + "?search=searchable"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        titles = {task["title"] for task in response.data}
        self.assertTrue("Searchable Title" in titles)
        self.assertTrue("Other" in titles)

    def test_list_tasks_filter_by_parent(self):
        self.client.force_authenticate(user=self.user)
        parent = Task.objects.create(user=self.user, title="Parent Task")
        sub1 = Task.objects.create(user=self.user, title="Subtask 1", parent=parent)
        sub2 = Task.objects.create(user=self.user, title="Subtask 2", parent=parent)
        Task.objects.create(user=self.user, title="Independent Task")

        url = reverse("task_list_create") + f"?parent={parent.id}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        titles = {task["title"] for task in response.data}
        self.assertEqual(titles, {"Subtask 1", "Subtask 2"})

    def test_list_tasks_filter_parent_null(self):
        self.client.force_authenticate(user=self.user)
        parent = Task.objects.create(user=self.user, title="Parent Task")
        Task.objects.create(user=self.user, title="Subtask 1", parent=parent)
        Task.objects.create(user=self.user, title="Independent Task")

        url = reverse("task_list_create") + "?parent=null"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        titles = {task["title"] for task in response.data}
        self.assertEqual(titles, {"Parent Task", "Independent Task"})

    def test_task_serializer_subtask_metrics(self):
        self.client.force_authenticate(user=self.user)
        parent = Task.objects.create(user=self.user, title="Parent Task")

        url = reverse("task_list_create") + "?parent=null"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        parent_data = [t for t in response.data if t["id"] == str(parent.id)][0]
        self.assertEqual(parent_data["subtasks_count"], 0)
        self.assertEqual(parent_data["completed_subtasks_count"], 0)

        Task.objects.create(user=self.user, title="Sub1", parent=parent, status="pending")
        Task.objects.create(user=self.user, title="Sub2", parent=parent, status="completed")

        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        parent_data = [t for t in response.data if t["id"] == str(parent.id)][0]
        self.assertEqual(parent_data["subtasks_count"], 2)
        self.assertEqual(parent_data["completed_subtasks_count"], 1)

    def test_upload_attachment_success(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.client.force_authenticate(user=self.user)
        task = Task.objects.create(user=self.user, title="Attachment Task")

        file_content = b"hello world"
        uploaded_file = SimpleUploadedFile("test.txt", file_content, content_type="text/plain")

        url = reverse("task_attachment_upload", kwargs={"task_id": task.id})
        response = self.client.post(url, {"file": uploaded_file}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("file", response.data)
        self.assertEqual(response.data["filename"], "test.txt")
        self.assertEqual(response.data["file_size"], len(file_content))

        url_task = reverse("task_list_create") + "?parent=null"
        response_task = self.client.get(url_task)
        task_data = [t for t in response_task.data if t["id"] == str(task.id)][0]
        self.assertEqual(len(task_data["attachments"]), 1)
        self.assertEqual(task_data["attachments"][0]["filename"], "test.txt")

    def test_upload_attachment_too_large_fails(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.client.force_authenticate(user=self.user)
        task = Task.objects.create(user=self.user, title="Large File Task")

        file_content = b"x" * (11 * 1024 * 1024)
        uploaded_file = SimpleUploadedFile("large.txt", file_content, content_type="text/plain")

        url = reverse("task_attachment_upload", kwargs={"task_id": task.id})
        response = self.client.post(url, {"file": uploaded_file}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("file", response.data)

    def test_upload_attachment_unauthorized_fails(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.client.force_authenticate(user=self.user)
        task = Task.objects.create(user=self.other_user, title="Other's Task")

        uploaded_file = SimpleUploadedFile("secret.txt", b"secret", content_type="text/plain")
        url = reverse("task_attachment_upload", kwargs={"task_id": task.id})
        response = self.client.post(url, {"file": uploaded_file}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_attachment_success(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from tasks.models import TaskAttachment

        self.client.force_authenticate(user=self.user)
        task = Task.objects.create(user=self.user, title="Attachment Task")

        uploaded_file = SimpleUploadedFile("test.txt", b"to delete", content_type="text/plain")
        attachment = TaskAttachment.objects.create(
            task=task, file=uploaded_file, filename=uploaded_file.name, file_size=uploaded_file.size
        )

        file_path = attachment.file.path
        import os

        self.assertTrue(os.path.exists(file_path))

        url = reverse("task_attachment_delete", kwargs={"pk": attachment.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(TaskAttachment.objects.filter(id=attachment.id).exists())
        self.assertFalse(os.path.exists(file_path))


class TaskAttachmentFileCleanupTests(TestCase):
    def test_deleting_task_removes_attachment_files(self):
        import os
        import tempfile

        from django.core.files.base import ContentFile
        from django.test import override_settings

        from tasks.models import TaskAttachment

        with tempfile.TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            user = User.objects.create_user(username="files", email="files@example.com", password="pw12345678")  # nosec
            task = Task.objects.create(user=user, title="With file")
            attachment = TaskAttachment(task=task, filename="a.txt", file_size=3)
            attachment.file.save("a.txt", ContentFile(b"abc"))
            path = attachment.file.path
            self.assertTrue(os.path.exists(path))

            task.delete()  # cascade: TaskAttachment.delete() is not called here

            self.assertFalse(os.path.exists(path))
