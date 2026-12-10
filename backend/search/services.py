from django.db.models import Q

from notes.models import MediaAsset, Note
from reminders.models import Reminder
from tasks.models import Task


def calculate_relevance_score(title, text_content, query):
    if not query:
        return 0
    t_lower = title.lower() if title else ""
    c_lower = text_content.lower() if text_content else ""
    q_lower = query.lower()

    score = 0
    if q_lower == t_lower:
        score += 10
    elif q_lower in t_lower:
        score += 5

    if q_lower in c_lower:
        score += 2

    return score


def global_search(user, query, item_type="all", filters=None):
    if not filters:
        filters = {}

    results = []
    q_str = query.strip()
    if not q_str:
        # 1. Recent Tasks
        if item_type in ["all", "tasks"]:
            tasks_qs = Task.objects.filter(user=user).order_by("-updated_at")[:5]
            for task in tasks_qs:
                results.append(
                    {
                        "id": str(task.id),
                        "type": "task",
                        "title": task.title,
                        "description": task.description or "",
                        "score": 0,
                        "meta": {
                            "status": task.status,
                            "priority": task.priority,
                            "due_at": task.due_at.isoformat() if task.due_at else None,
                            "updated_at": task.updated_at.isoformat(),
                        },
                    }
                )

        # 2. Recent Reminders
        if item_type in ["all", "reminders"]:
            reminders_qs = Reminder.objects.filter(user=user).order_by("-updated_at")[:5]
            for rem in reminders_qs:
                results.append(
                    {
                        "id": str(rem.id),
                        "type": "reminder",
                        "title": rem.title,
                        "description": rem.description or "",
                        "score": 0,
                        "meta": {
                            "remind_at": rem.remind_at.isoformat() if rem.remind_at else None,
                            "status": rem.status,
                            "updated_at": rem.updated_at.isoformat(),
                        },
                    }
                )

        # 3. Recent Notes
        if item_type in ["all", "notes"]:
            notes_qs = Note.objects.filter(user=user).order_by("-updated_at")[:5]
            for note in notes_qs:
                results.append(
                    {
                        "id": str(note.id),
                        "type": "note",
                        "title": note.title,
                        "description": note.content or "",
                        "score": 0,
                        "meta": {"updated_at": note.updated_at.isoformat()},
                    }
                )

        # 4. Recent MediaAssets / Voice metadata
        if item_type in ["all", "voice"]:
            assets_qs = MediaAsset.objects.filter(user=user).order_by("-updated_at")[:5]
            for asset in assets_qs:
                filename = asset.file.name.split("/")[-1]
                results.append(
                    {
                        "id": str(asset.id),
                        "type": "voice",
                        "title": filename,
                        "description": f"Duration: {asset.duration} seconds",
                        "score": 0,
                        "meta": {
                            "file_url": asset.file.url,
                            "created_at": asset.created_at.isoformat(),
                            "updated_at": asset.updated_at.isoformat(),
                        },
                    }
                )

        # Sort recent items by updated_at (newest first)
        results.sort(key=lambda x: (x["meta"].get("updated_at", ""), x["id"]), reverse=True)
        return results

    # 1. Search Tasks
    if item_type in ["all", "tasks"]:
        tasks_qs = Task.objects.filter(user=user)
        # Apply query match
        tasks_qs = tasks_qs.filter(Q(title__icontains=q_str) | Q(description__icontains=q_str))

        # Apply advanced filters
        status_val = filters.get("status")
        if status_val:
            tasks_qs = tasks_qs.filter(status=status_val.lower())

        priority_val = filters.get("priority")
        if priority_val:
            tasks_qs = tasks_qs.filter(priority=priority_val.lower())

        start_date = filters.get("start_date")
        end_date = filters.get("end_date")
        if start_date and end_date:
            tasks_qs = tasks_qs.filter(due_at__range=(start_date, end_date))

        for task in tasks_qs:
            score = calculate_relevance_score(task.title, task.description, q_str)
            results.append(
                {
                    "id": str(task.id),
                    "type": "task",
                    "title": task.title,
                    "description": task.description or "",
                    "score": score,
                    "meta": {
                        "status": task.status,
                        "priority": task.priority,
                        "due_at": task.due_at.isoformat() if task.due_at else None,
                    },
                }
            )

    # 2. Search Reminders
    if item_type in ["all", "reminders"]:
        reminders_qs = Reminder.objects.filter(user=user)
        reminders_qs = reminders_qs.filter(Q(title__icontains=q_str) | Q(description__icontains=q_str))

        start_date = filters.get("start_date")
        end_date = filters.get("end_date")
        if start_date and end_date:
            reminders_qs = reminders_qs.filter(remind_at__range=(start_date, end_date))

        for rem in reminders_qs:
            score = calculate_relevance_score(rem.title, rem.description, q_str)
            results.append(
                {
                    "id": str(rem.id),
                    "type": "reminder",
                    "title": rem.title,
                    "description": rem.description or "",
                    "score": score,
                    "meta": {"remind_at": rem.remind_at.isoformat() if rem.remind_at else None, "status": rem.status},
                }
            )

    # 3. Search Notes
    if item_type in ["all", "notes"]:
        notes_qs = Note.objects.filter(user=user)
        notes_qs = notes_qs.filter(Q(title__icontains=q_str) | Q(content__icontains=q_str))

        for note in notes_qs:
            score = calculate_relevance_score(note.title, note.content, q_str)
            results.append(
                {
                    "id": str(note.id),
                    "type": "note",
                    "title": note.title,
                    "description": note.content or "",
                    "score": score,
                    "meta": {"updated_at": note.updated_at.isoformat()},
                }
            )

    # 4. Search MediaAssets / Voice metadata
    if item_type in ["all", "voice"]:
        assets_qs = MediaAsset.objects.filter(user=user)
        # Search matching file names
        assets_qs = assets_qs.filter(file__icontains=q_str)

        for asset in assets_qs:
            # File name is typically full path, extract basename
            filename = asset.file.name.split("/")[-1]
            score = calculate_relevance_score(filename, "", q_str)
            results.append(
                {
                    "id": str(asset.id),
                    "type": "voice",
                    "title": filename,
                    "description": f"Duration: {asset.duration} seconds",
                    "score": score,
                    "meta": {"file_url": asset.file.url, "created_at": asset.created_at.isoformat()},
                }
            )

    # Sort descending by relevance score, then alphabetically by title
    results.sort(key=lambda x: (-x["score"], x["title"].lower(), x["id"]))
    return results
