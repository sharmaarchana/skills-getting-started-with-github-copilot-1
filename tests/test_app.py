from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


ACTIVITY_NAME = "Soccer Team"
STUDENT_EMAIL = "test-student@example.edu"


@pytest.fixture
def client() -> Iterator[TestClient]:
    original_participants = {
        name: activity["participants"].copy()
        for name, activity in activities.items()
    }

    with TestClient(app, follow_redirects=False) as test_client:
        yield test_client

    for name, participants in original_participants.items():
        activities[name]["participants"][:] = participants


def test_root_redirects_to_activity_page(client: TestClient) -> None:
    # Arrange

    # Act
    response = client.get("/")

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_activity_details(client: TestClient) -> None:
    # Arrange

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    activity = response.json()[ACTIVITY_NAME]
    assert set(activity) == {
        "description",
        "schedule",
        "max_participants",
        "participants",
    }
    assert activity["participants"] == []


def test_signup_adds_student_to_activity(client: TestClient) -> None:
    # Arrange

    # Act
    response = client.post(
        f"/activities/{ACTIVITY_NAME}/signup",
        params={"email": STUDENT_EMAIL},
    )

    # Assert
    assert response.status_code == 200
    assert response.json()["message"] == f"Signed up {STUDENT_EMAIL} for {ACTIVITY_NAME}"
    assert STUDENT_EMAIL in client.get("/activities").json()[ACTIVITY_NAME]["participants"]


def test_signup_returns_not_found_for_unknown_activity(client: TestClient) -> None:
    # Arrange

    # Act
    response = client.post(
        "/activities/Unknown Activity/signup",
        params={"email": STUDENT_EMAIL},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_rejects_duplicate_registration(client: TestClient) -> None:
    # Arrange
    signup_url = f"/activities/{ACTIVITY_NAME}/signup"
    params = {"email": STUDENT_EMAIL}
    client.post(signup_url, params=params)

    # Act
    response = client.post(signup_url, params=params)

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student is already signed up for this activity"


def test_unregister_removes_student_from_activity(client: TestClient) -> None:
    # Arrange
    signup_url = f"/activities/{ACTIVITY_NAME}/signup"
    client.post(signup_url, params={"email": STUDENT_EMAIL})

    # Act
    response = client.delete(signup_url, params={"email": STUDENT_EMAIL})

    # Assert
    assert response.status_code == 200
    assert response.json()["message"] == f"Unregistered {STUDENT_EMAIL} from {ACTIVITY_NAME}"
    assert STUDENT_EMAIL not in client.get("/activities").json()[ACTIVITY_NAME]["participants"]


def test_unregister_returns_not_found_for_unknown_activity(client: TestClient) -> None:
    # Arrange

    # Act
    response = client.delete(
        "/activities/Unknown Activity/signup",
        params={"email": STUDENT_EMAIL},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_returns_not_found_for_unregistered_student(
    client: TestClient,
) -> None:
    # Arrange

    # Act
    response = client.delete(
        f"/activities/{ACTIVITY_NAME}/signup",
        params={"email": STUDENT_EMAIL},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"
