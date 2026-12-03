"""Integration test for the onboarding flow."""

from __future__ import annotations

import pytest
import re
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.main import app
from app.models import get_session


# ---------------------------------------------------------------------------
# In-memory DB fixture — isolates each test from the real examorcist.db
# ---------------------------------------------------------------------------

@pytest.fixture(name="client")
def client_fixture():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(test_engine)

    # Seed loot so _full_ctx doesn't crash on an empty LootItem table
    from app.domain.loot import CATALOGUE
    from app.models import LootItem
    with Session(test_engine) as db:
        for item_data in CATALOGUE:
            db.add(LootItem(**item_data))
        db.commit()

    def override_get_session():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    with TestClient(app, follow_redirects=True) as c:
        yield c
    app.dependency_overrides.clear()
    SQLModel.metadata.drop_all(test_engine)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_get_root_shows_onboard(client: TestClient):
    """/ without a session cookie shows the onboarding form."""
    response = client.get("/")
    assert response.status_code == 200
    assert "Examorcist" in response.text


def test_onboard_valid_redirects_to_home(client: TestClient):
    """POST /onboard with valid data creates a user and lands on the main page."""
    response = client.post(
        "/onboard",
        data={"pseudo": "Asma", "hours_per_day": "4"},
    )
    # follow_redirects=True → final response is the main page (200)
    assert response.status_code == 200
    # The main page contains the user's pseudo
    assert "Asma" in response.text


def test_onboard_empty_pseudo_returns_form(client: TestClient):
    """POST /onboard with an empty pseudo stays on the onboarding form."""
    response = client.post(
        "/onboard",
        data={"pseudo": "", "hours_per_day": "4"},
    )
    assert response.status_code == 200
    assert "entre 1 et 30" in response.text


def test_onboard_invalid_hours_returns_form(client: TestClient):
    """POST /onboard with hours out of range stays on the onboarding form."""
    response = client.post(
        "/onboard",
        data={"pseudo": "Asma", "hours_per_day": "99"},
    )
    assert response.status_code == 200
    assert "0,5 et 12" in response.text


def test_completed_task_is_removed_from_plan(client: TestClient):
    client.post("/onboard", data={"pseudo": "Asma", "hours_per_day": "4"})

    spots_response = client.post("/spots", data={"name": "Bibliothèque"})
    spot_id = re.search(r'hx-delete="/spots/(\d+)"', spots_response.text)
    assert spot_id is not None

    response = client.post(
        "/tasks",
        data={
            "subject": "Maths",
            "task_type": "TD",
            "deadline": "2099-01-01",
            "duration_hours": "1",
            "spot_id": spot_id.group(1),
        },
    )
    task_id = re.search(r'hx-post="/tasks/(\d+)/done"', response.text)
    assert task_id is not None

    response = client.post(f"/tasks/{task_id.group(1)}/done")

    assert response.status_code == 200
    assert 'class="plan-task' not in response.text
    assert 'id="plan" hx-swap-oob="outerHTML"' in response.text


def test_spot_demon_tracks_incomplete_task_difficulty(client: TestClient):
    client.post("/onboard", data={"pseudo": "Asma", "hours_per_day": "4"})
    spot_response = client.post("/spots", data={"name": "Library"})
    spot_id = re.search(r'hx-delete="/spots/(\d+)"', spot_response.text)
    assert spot_id is not None

    task_response = client.post(
        "/tasks",
        data={
            "subject": "Maths",
            "task_type": "TD",
            "deadline": "2099-01-01",
            "duration_hours": "1",
            "difficulty": "cauchemar",
            "spot_id": spot_id.group(1),
        },
    )
    task_id = re.search(r'hx-post="/tasks/(\d+)/done"', task_response.text)
    assert task_id is not None
    assert 'hx-swap="none"' in task_response.text

    detail = client.get(f"/spots/{spot_id.group(1)}/tasks")
    assert f'data-spot-id="{spot_id.group(1)}"' in detail.text
    assert f'hx-trigger="spot-updated-{spot_id.group(1)} from:body"' in detail.text
    assert 'aria-label="Demon, level 4"' in detail.text
    assert 'class="demon-art"' in detail.text

    list_response = client.post("/spots", data={"name": "Other haunt"})
    assert 'aria-label="Demon level 4 at Library"' in list_response.text
    assert 'class="demon-art"' in list_response.text

    completed = client.post(f"/tasks/{task_id.group(1)}/done")
    assert completed.headers["HX-Trigger"] == f"spot-updated-{spot_id.group(1)}"
    assert 'id="spots-list"    hx-swap-oob="innerHTML"' in completed.text
    assert 'class="demon-art"' not in completed.text

    detail_after_completion = client.get(f"/spots/{spot_id.group(1)}/tasks")
    assert 'class="demon-art"' not in detail_after_completion.text


def test_demo_data_renders_spot_demon_svg(client: TestClient):
    client.post("/onboard", data={"pseudo": "Asma", "hours_per_day": "4"})

    response = client.post("/demo")

    assert response.status_code == 200
    assert "Library" in response.text
    assert 'class="demon-art"' in response.text
    assert 'aria-label="Phantom, level 2"' in response.text
