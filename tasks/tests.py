from django.test import TestCase
from django.urls import reverse
from .models import Task


class TaskCreationTests(TestCase):
    def test_post_creates_task_and_redirects(self):
        response = self.client.post(
            reverse("task_list"),
            {"title": "Buy groceries", "description": "Milk and bread"},
        )

        self.assertRedirects(response, reverse("task_list"))
        self.assertTrue(
            Task.objects.filter(
                title="Buy groceries",
                description="Milk and bread",
            ).exists()
        )

    def test_task_list_shows_empty_message(self):
        response = self.client.get(reverse("task_list"))

        self.assertContains(response, "Your task list")
        self.assertContains(response, "Your list is clear")

    def test_post_updates_task(self):
        task = Task.objects.create(title="Old title", description="Old details")

        response = self.client.post(
            reverse("task_update", args=[task.pk]),
            {"title": "New title", "description": "New details"},
        )

        task.refresh_from_db()
        self.assertRedirects(response, reverse("task_list"))
        self.assertEqual(task.title, "New title")
        self.assertEqual(task.description, "New details")

    def test_post_toggles_task_completion(self):
        task = Task.objects.create(title="Finish report")

        response = self.client.post(reverse("task_toggle", args=[task.pk]))

        task.refresh_from_db()
        self.assertRedirects(response, reverse("task_list"))
        self.assertTrue(task.completed)

    def test_post_deletes_task(self):
        task = Task.objects.create(title="Temporary task")

        response = self.client.post(reverse("task_delete", args=[task.pk]))

        self.assertRedirects(response, reverse("task_list"))
        self.assertFalse(Task.objects.filter(pk=task.pk).exists())
