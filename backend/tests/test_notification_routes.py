
from uuid import uuid4

from sqlalchemy import select

from app.models.notification import Notification
from app.models.user import User


PASSWORD = "Aether-Notification-Tests-2026!"


def get_authenticated_user(db_session) -> User:
    return db_session.scalar(
        select(User).where(
            User.email == "workspace.test@example.com"
        )
    )


def create_notification(
    db_session,
    *,
    recipient_user_id: int,
    title: str = "Test notification",
    notification_type: str = "experiment.completed",
    read: bool = False,
) -> Notification:
    notification = Notification(
        recipient_user_id=recipient_user_id,
        notification_type=notification_type,
        title=title,
        message=f"Message for {title}",
        resource_type="Experiment",
        resource_id=1,
        notification_metadata={"source": "test"},
    )

    if read:
        from datetime import datetime, timezone

        notification.read_at = datetime.now(timezone.utc)

    db_session.add(notification)
    db_session.flush()

    return notification


def register_second_user(client, db_session) -> User:
    email = f"notification.outsider.{uuid4().hex[:8]}@example.com"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Notification Outsider",
            "email": email,
            "password": PASSWORD,
        },
    )

    assert registration.status_code == 201

    user = db_session.scalar(
        select(User).where(User.email == email)
    )

    assert user is not None

    login = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": PASSWORD,
        },
    )

    assert login.status_code == 200

    return user


def test_notifications_require_authentication(client):
    response = client.get("/api/notifications")

    assert response.status_code == 401


def test_notifications_return_only_authenticated_users_records(
    authenticated_client,
    db_session,
):
    user = get_authenticated_user(db_session)

    own_notification = create_notification(
        db_session,
        recipient_user_id=user.id,
        title="My notification",
    )

    outsider = register_second_user(
        authenticated_client,
        db_session,
    )

    create_notification(
        db_session,
        recipient_user_id=outsider.id,
        title="Private outsider notification",
    )

    authenticated_client.cookies.clear()

    login = authenticated_client.post(
        "/api/auth/login",
        json={
            "email": "workspace.test@example.com",
            "password": "Aether-Workspace-Test-2026!",
        },
    )

    assert login.status_code == 200

    response = authenticated_client.get("/api/notifications")

    assert response.status_code == 200

    data = response.json()

    notification_ids = [
        item["id"] for item in data["items"]
    ]

    assert own_notification.id in notification_ids
    assert len(notification_ids) == 1
    assert data["items"][0]["title"] == "My notification"


def test_notifications_return_unread_count_and_metadata(
    authenticated_client,
    db_session,
):
    user = get_authenticated_user(db_session)

    create_notification(
        db_session,
        recipient_user_id=user.id,
        title="Unread notification",
    )

    create_notification(
        db_session,
        recipient_user_id=user.id,
        title="Read notification",
        read=True,
    )

    response = authenticated_client.get("/api/notifications")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert data["unread_count"] == 1
    assert data["limit"] == 20
    assert data["offset"] == 0

    matching = next(
        item
        for item in data["items"]
        if item["title"] == "Unread notification"
    )

    assert matching["read_at"] is None
    assert matching["metadata"] == {"source": "test"}
    assert matching["notification_type"] == "experiment.completed"


def test_notifications_support_unread_filter(
    authenticated_client,
    db_session,
):
    user = get_authenticated_user(db_session)

    create_notification(
        db_session,
        recipient_user_id=user.id,
        title="Unread record",
    )

    create_notification(
        db_session,
        recipient_user_id=user.id,
        title="Already read record",
        read=True,
    )

    response = authenticated_client.get(
        "/api/notifications",
        params={"unread_only": True},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["unread_count"] == 1
    assert all(
        item["read_at"] is None
        for item in data["items"]
    )


def test_notifications_support_pagination(
    authenticated_client,
    db_session,
):
    user = get_authenticated_user(db_session)

    for number in range(3):
        create_notification(
            db_session,
            recipient_user_id=user.id,
            title=f"Pagination {number}",
        )

    response = authenticated_client.get(
        "/api/notifications",
        params={
            "offset": 1,
            "limit": 1,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 1
    assert data["total"] == 3
    assert data["limit"] == 1
    assert data["offset"] == 1


def test_notifications_reject_invalid_pagination(
    authenticated_client,
):
    invalid_offset = authenticated_client.get(
        "/api/notifications",
        params={"offset": -1},
    )

    invalid_limit = authenticated_client.get(
        "/api/notifications",
        params={"limit": 101},
    )

    assert invalid_offset.status_code == 422
    assert invalid_limit.status_code == 422


def test_notification_can_be_marked_as_read(
    authenticated_client,
    db_session,
):
    user = get_authenticated_user(db_session)

    notification = create_notification(
        db_session,
        recipient_user_id=user.id,
    )

    response = authenticated_client.patch(
        f"/api/notifications/{notification.id}/read"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == notification.id
    assert data["read_at"] is not None


def test_marking_notification_read_is_idempotent(
    authenticated_client,
    db_session,
):
    user = get_authenticated_user(db_session)

    notification = create_notification(
        db_session,
        recipient_user_id=user.id,
    )

    first_response = authenticated_client.patch(
        f"/api/notifications/{notification.id}/read"
    )

    assert first_response.status_code == 200

    first_read_at = first_response.json()["read_at"]

    second_response = authenticated_client.patch(
        f"/api/notifications/{notification.id}/read"
    )

    assert second_response.status_code == 200
    assert second_response.json()["read_at"] == first_read_at


def test_notification_read_hides_another_users_notification(
    authenticated_client,
    db_session,
):
    user = get_authenticated_user(db_session)

    notification = create_notification(
        db_session,
        recipient_user_id=user.id,
    )

    register_second_user(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.patch(
        f"/api/notifications/{notification.id}/read"
    )

    assert response.status_code == 404


def test_notification_read_returns_404_for_missing_record(
    authenticated_client,
):
    response = authenticated_client.patch(
        "/api/notifications/999999/read"
    )

    assert response.status_code == 404


def test_read_all_updates_only_authenticated_users_notifications(
    authenticated_client,
    db_session,
):
    user = get_authenticated_user(db_session)

    own_unread = create_notification(
        db_session,
        recipient_user_id=user.id,
        title="Own unread notification",
    )

    create_notification(
        db_session,
        recipient_user_id=user.id,
        title="Own already read notification",
        read=True,
    )

    outsider = register_second_user(
        authenticated_client,
        db_session,
    )

    outsider_notification = create_notification(
        db_session,
        recipient_user_id=outsider.id,
        title="Outsider unread notification",
    )

    authenticated_client.cookies.clear()

    login = authenticated_client.post(
        "/api/auth/login",
        json={
            "email": "workspace.test@example.com",
            "password": "Aether-Workspace-Test-2026!",
        },
    )

    assert login.status_code == 200

    response = authenticated_client.post(
        "/api/notifications/read-all"
    )

    assert response.status_code == 200
    assert response.json()["updated_count"] == 1

    db_session.refresh(own_unread)
    db_session.refresh(outsider_notification)

    assert own_unread.read_at is not None
    assert outsider_notification.read_at is None


def test_read_all_returns_zero_when_no_unread_notifications(
    authenticated_client,
):
    response = authenticated_client.post(
        "/api/notifications/read-all"
    )

    assert response.status_code == 200
    assert response.json()["updated_count"] == 0
