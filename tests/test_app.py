import copy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture(autouse=True)
def restore_activities_state():
    original_activities = copy.deepcopy(activities)

    yield

    activities.clear()
    activities.update(copy.deepcopy(original_activities))


@pytest.fixture
def client():
    return TestClient(app)


def test_root_redirects_to_static_index(client):
    # Arrange

    # Act
    response = client.get("/", follow_redirects=False)

    # Assert
    assert response.status_code in (302, 307)
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_activity_dictionary(client):
    # Arrange

    # Act
    response = client.get("/activities")
    response_data = response.json()

    # Assert
    assert response.status_code == 200
    assert isinstance(response_data, dict)
    assert "Chess Club" in response_data
    assert "participants" in response_data["Chess Club"]


def test_signup_succeeds_for_new_student_and_persists_in_activity(client):
    # Arrange
    activity_name = "Chess Club"
    new_email = "new.student@mergington.edu"

    # Act
    response = client.post(f"/activities/{activity_name}/signup", params={"email": new_email})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {new_email} for {activity_name}"}
    assert new_email in activities[activity_name]["participants"]


def test_signup_returns_not_found_for_unknown_activity(client):
    # Arrange
    unknown_activity_name = "Unknown Activity"

    # Act
    response = client.post(f"/activities/{unknown_activity_name}/signup", params={"email": "student@mergington.edu"})

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_returns_bad_request_for_duplicate_student(client):
    # Arrange
    activity_name = "Chess Club"
    existing_email = activities[activity_name]["participants"][0]

    # Act
    response = client.post(f"/activities/{activity_name}/signup", params={"email": existing_email})

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"


def test_unregister_succeeds_for_enrolled_student_and_removes_participant(client):
    # Arrange
    activity_name = "Programming Class"
    enrolled_email = activities[activity_name]["participants"][0]

    # Act
    response = client.delete(f"/activities/{activity_name}/participants", params={"email": enrolled_email})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {enrolled_email} from {activity_name}"}
    assert enrolled_email not in activities[activity_name]["participants"]


def test_unregister_returns_not_found_for_unknown_activity(client):
    # Arrange
    unknown_activity_name = "Unknown Activity"

    # Act
    response = client.delete(
        f"/activities/{unknown_activity_name}/participants",
        params={"email": "student@mergington.edu"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_returns_not_found_for_non_enrolled_student(client):
    # Arrange
    activity_name = "Gym Class"
    non_enrolled_email = "not.enrolled@mergington.edu"

    # Act
    response = client.delete(f"/activities/{activity_name}/participants", params={"email": non_enrolled_email})

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"


def test_unregister_removes_all_exact_duplicate_entries(client):
    # Arrange
    activity_name = "Drama Club"
    duplicate_email = "duplicate@mergington.edu"
    activities[activity_name]["participants"].extend([duplicate_email, duplicate_email])

    # Act
    response = client.delete(f"/activities/{activity_name}/participants", params={"email": duplicate_email})

    # Assert
    assert response.status_code == 200
    assert duplicate_email not in activities[activity_name]["participants"]
