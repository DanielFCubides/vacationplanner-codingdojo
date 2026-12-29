"""
UI flow tests: replay each fe-client screen's calls against the real API stack
(routes -> use cases -> Trip aggregate -> mappers) with an in-memory repository.

See conftest.py for the request bodies, which mirror what the UI sends.
"""
import pytest

from main import app
from src.shared.infrastructure.auth.dependencies import get_current_user
from src.trips.domain.entities.traveler import Traveler
from src.trips.infrastructure.persistence.in_memory_trip_repository import InMemoryTripRepository
from src.trips.presentation.api.dependencies import get_trip_repository
from src.trips.presentation.api.routes import router

from .conftest import (
    accommodation_form_body,
    flight_form_body,
    wizard_accommodation,
    wizard_activity,
    wizard_flight,
    wizard_traveler,
    wizard_trip_body,
)

TRIPS = "/api/trips"


def create_trip(ui, **overrides) -> dict:
    response = ui.post(TRIPS, json=wizard_trip_body(**overrides))
    assert response.status_code == 201, response.text
    return response.json()


def add_flight(ui, trip_id: str, **overrides) -> dict:
    response = ui.post(f"{TRIPS}/{trip_id}/flights", json=flight_form_body(**overrides))
    assert response.status_code == 201, response.text
    return response.json()["flights"][-1]


def add_accommodation(ui, trip_id: str, **overrides) -> dict:
    response = ui.post(
        f"{TRIPS}/{trip_id}/accommodations", json=accommodation_form_body(**overrides)
    )
    assert response.status_code == 201, response.text
    return response.json()["accommodations"][-1]


def set_status(ui, trip_id: str, child: str, child_id: str, status: str):
    return ui.patch(f"{TRIPS}/{trip_id}/{child}/{child_id}/status", json={"status": status})


def spent(ui, trip_id: str) -> float:
    return ui.get(f"{TRIPS}/{trip_id}").json()["budget"]["spent"]


class TestNewTripWizard:

    def test_full_wizard_creates_trip_with_every_child_pending(self, ui, repo):
        body = wizard_trip_body(
            travelers=[wizard_traveler()],
            flights=[wizard_flight()],
            accommodations=[wizard_accommodation()],
            activities=[wizard_activity()],
        )

        response = ui.post(TRIPS, json=body)

        assert response.status_code == 201
        trip = response.json()
        assert trip["id"]
        assert trip["status"] == "planning"
        assert trip["budget"] == {"total": 5000, "spent": 0, "categories": []}
        children = trip["travelers"] + trip["flights"] + trip["accommodations"] + trip["activities"]
        assert len(children) == 4
        # Server assigns its own ids instead of the wizard's temporary ones
        assert all(not c["id"].startswith(("flight_", "accommodation_", "activity_", "traveler_"))
                   for c in children)
        assert all(c["status"] == "pending"
                   for c in trip["flights"] + trip["accommodations"] + trip["activities"])

    def test_owner_comes_from_token_not_body(self, ui, repo):
        trip = create_trip(ui)

        assert repo._storage[int(trip["id"])].owner_id == "user-1"

    def test_overview_only_trip_is_created(self, ui):
        trip = create_trip(ui, budget={"total": 0, "spent": 0, "categories": []})

        assert trip["flights"] == trip["accommodations"] == trip["activities"] == []

    def test_end_date_before_start_date_is_rejected(self, ui):
        response = ui.post(TRIPS, json=wizard_trip_body(startDate="2026-09-27", endDate="2026-09-19"))

        assert response.status_code == 422

    def test_flight_with_placeholder_price_is_accepted(self, ui):
        trip = create_trip(ui, flights=[wizard_flight(price=0)])

        assert trip["flights"][0]["price"] == 0

    def test_stay_without_price_is_rejected_today(self, ui):
        # Known gap: the wizard sends pricePerNight/totalPrice 0 when the user
        # skips the price, but the API requires both > 0, so the whole trip
        # creation fails with 422.
        body = wizard_trip_body(
            accommodations=[wizard_accommodation(pricePerNight=0, totalPrice=0)]
        )

        response = ui.post(TRIPS, json=body)

        assert response.status_code == 422


class TestWizardTravelers:

    def test_details_are_trimmed_and_initials_come_from_the_name(self, ui):
        traveler = wizard_traveler(
            name="  maria del Carmen  ", email=" maria@example.com ", avatar="ZZ"
        )

        trip = create_trip(ui, travelers=[traveler])

        saved = ui.get(f"{TRIPS}/{trip['id']}").json()["travelers"][0]
        assert saved["name"] == "maria del Carmen"
        assert saved["email"] == "maria@example.com"
        assert saved["avatar"] == "MC"

    def test_two_travelers_cannot_share_an_email_in_any_capitalization(self, ui):
        travelers = [
            wizard_traveler(email="ana@example.com"),
            wizard_traveler(name="Ana Two", email=" ANA@Example.com "),
        ]

        response = ui.post(TRIPS, json=wizard_trip_body(travelers=travelers))

        assert response.status_code == 422
        assert "already" in response.json()["detail"]
        assert ui.get(TRIPS).json()["total"] == 0

    def test_trip_owners_email_cannot_be_a_traveler(self, ui):
        travelers = [wizard_traveler(email=" User-1@Example.com ")]

        response = ui.post(TRIPS, json=wizard_trip_body(travelers=travelers))

        assert response.status_code == 422
        assert "Trip owner" in response.json()["detail"]

    def test_owner_cannot_be_chosen_as_a_role(self, ui):
        travelers = [wizard_traveler(role="owner")]

        response = ui.post(TRIPS, json=wizard_trip_body(travelers=travelers))

        assert response.status_code == 422


def team_form_body(**overrides) -> dict:
    """TravelerInput as TripTravelerForm submits it (add and edit)."""
    body = {"name": "Sam Lee", "email": "sam@example.com", "role": "viewer"}
    body.update(overrides)
    return body


def travelers_of(ui, trip_id: str) -> list:
    return ui.get(f"{TRIPS}/{trip_id}").json()["travelers"]


def add_traveler(ui, trip_id: str, **overrides) -> dict:
    response = ui.post(f"{TRIPS}/{trip_id}/travelers", json=team_form_body(**overrides))
    assert response.status_code == 201, response.text
    return response.json()["travelers"][-1]


class TestTeamTab:

    def test_added_traveler_is_saved_on_the_trip(self, ui):
        trip = create_trip(ui)

        response = ui.post(
            f"{TRIPS}/{trip['id']}/travelers",
            json={"name": " Sam Lee ", "email": "sam@example.com"},
        )

        assert response.status_code == 201, response.text
        [saved] = travelers_of(ui, trip["id"])
        assert saved["id"]
        assert saved == {
            "id": saved["id"], "name": "Sam Lee", "email": "sam@example.com",
            "role": "viewer", "avatar": "SL",
        }

    @pytest.mark.parametrize("email, reason", [
        (" SAM@Example.com ", "already added"),
        ("User-1@example.com", "Trip owner"),
    ])
    def test_adding_a_taken_email_is_rejected(self, ui, email, reason):
        trip = create_trip(ui)
        add_traveler(ui, trip["id"])

        response = ui.post(
            f"{TRIPS}/{trip['id']}/travelers",
            json=team_form_body(name="Other", email=email),
        )

        assert response.status_code == 422
        assert reason in response.json()["detail"]
        assert [t["name"] for t in travelers_of(ui, trip["id"])] == ["Sam Lee"]

    @pytest.mark.parametrize("overrides", [
        {"name": "   "}, {"email": "not-an-email"}, {"role": "owner"},
    ])
    def test_adding_invalid_details_is_rejected(self, ui, overrides):
        trip = create_trip(ui)

        response = ui.post(
            f"{TRIPS}/{trip['id']}/travelers", json=team_form_body(**overrides)
        )

        assert response.status_code == 422
        assert travelers_of(ui, trip["id"]) == []

    @pytest.mark.parametrize("email", ["a@b. ", " @x.com", "a b@x.com", "a@x .com"])
    def test_emails_that_are_malformed_once_trimmed_are_rejected(self, ui, email):
        trip = create_trip(ui)

        response = ui.post(
            f"{TRIPS}/{trip['id']}/travelers", json=team_form_body(email=email)
        )

        assert response.status_code == 422
        assert travelers_of(ui, trip["id"]) == []

    def test_token_without_an_email_skips_the_owner_check(self, ui):
        trip = create_trip(ui)
        app.dependency_overrides[get_current_user] = lambda: {"sub": "user-1"}

        add_traveler(ui, trip["id"], email="user-1@example.com")

    def test_the_same_person_can_join_several_trips(self, ui):
        first, second = create_trip(ui), create_trip(ui)

        add_traveler(ui, first["id"])
        add_traveler(ui, second["id"])

    def test_edited_traveler_keeps_its_id_and_gets_new_initials(self, ui):
        trip = create_trip(ui)
        sam = add_traveler(ui, trip["id"])
        ana = add_traveler(ui, trip["id"], name="Ana Gomez", email="ana@example.com")

        response = ui.put(
            f"{TRIPS}/{trip['id']}/travelers/{sam['id']}",
            json=team_form_body(name="Maria Cruz", email="maria@example.com", role="editor"),
        )

        assert response.status_code == 200, response.text
        saved = {t["id"]: t for t in travelers_of(ui, trip["id"])}
        assert saved[sam["id"]] == {
            "id": sam["id"], "name": "Maria Cruz", "email": "maria@example.com",
            "role": "editor", "avatar": "MC",
        }
        assert saved[ana["id"]] == ana

    def edit(self, ui, trip_id, traveler_id, **overrides):
        return ui.put(
            f"{TRIPS}/{trip_id}/travelers/{traveler_id}",
            json=team_form_body(**overrides),
        )

    def test_only_the_capitalization_of_an_email_can_be_changed(self, ui):
        trip = create_trip(ui)
        sam = add_traveler(ui, trip["id"])

        response = self.edit(ui, trip["id"], sam["id"], email="Sam@Example.com")

        assert response.status_code == 200, response.text
        assert travelers_of(ui, trip["id"])[0]["email"] == "Sam@Example.com"

    @pytest.mark.parametrize("overrides", [
        {"email": " ANA@example.com "},
        {"email": "User-1@example.com"},
        {"name": "   "},
        {"email": "not-an-email"},
        {"role": "owner"},
    ])
    def test_rejected_edit_leaves_the_traveler_unchanged(self, ui, overrides):
        trip = create_trip(ui)
        sam = add_traveler(ui, trip["id"])
        add_traveler(ui, trip["id"], name="Ana Gomez", email="ana@example.com")

        response = self.edit(ui, trip["id"], sam["id"], **overrides)

        assert response.status_code == 422
        assert travelers_of(ui, trip["id"])[0] == sam

    def test_travelers_already_sharing_an_email_can_still_be_edited(self, ui, repo):
        trip = create_trip(ui)
        repo._storage[int(trip["id"])].travelers = [
            Traveler(id="old-1", name="Sam", email="sam@example.com"),
            Traveler(id="old-2", name="Sam Again", email="SAM@example.com"),
        ]

        response = self.edit(ui, trip["id"], "old-2", name="Samantha Lee")

        assert response.status_code == 200, response.text
        assert travelers_of(ui, trip["id"])[1]["name"] == "Samantha Lee"

    def test_old_owner_label_is_shown_until_the_traveler_is_edited(self, ui, repo):
        trip = create_trip(ui)
        repo._storage[int(trip["id"])].travelers = [
            Traveler(id="old-1", name="Sam Lee", email="sam@example.com", role="owner")
        ]
        assert travelers_of(ui, trip["id"])[0]["role"] == "owner"

        response = self.edit(ui, trip["id"], "old-1", role="editor")

        assert response.status_code == 200, response.text
        assert travelers_of(ui, trip["id"])[0]["role"] == "editor"

    def test_editing_a_missing_traveler_returns_404(self, ui):
        trip = create_trip(ui)

        response = self.edit(ui, trip["id"], "nope")

        assert response.status_code == 404
        assert travelers_of(ui, trip["id"]) == []

    def test_removed_traveler_is_gone_and_removing_again_returns_404(self, ui):
        trip = create_trip(ui)
        sam = add_traveler(ui, trip["id"])
        ana = add_traveler(ui, trip["id"], name="Ana Gomez", email="ana@example.com")
        url = f"{TRIPS}/{trip['id']}/travelers/{sam['id']}"

        response = ui.delete(url)

        assert response.status_code == 200, response.text
        assert response.json()["travelers"] == [ana]
        assert travelers_of(ui, trip["id"]) == [ana]
        assert ui.delete(url).status_code == 404

    def test_old_owner_labelled_traveler_can_be_removed(self, ui, repo):
        trip = create_trip(ui)
        repo._storage[int(trip["id"])].travelers = [
            Traveler(id="old-1", name="Sam Lee", email="sam@example.com", role="owner")
        ]

        response = ui.delete(f"{TRIPS}/{trip['id']}/travelers/old-1")

        assert response.status_code == 200, response.text
        assert travelers_of(ui, trip["id"]) == []

    @pytest.mark.parametrize("trip_owner, trip_id", [("user-2", None), ("user-1", "999")])
    def test_another_users_trip_and_a_missing_trip_look_the_same(
        self, ui, trip_owner, trip_id
    ):
        ui.as_user(trip_owner)
        trip = create_trip(ui)
        sam = add_traveler(ui, trip["id"])
        ui.as_user("user-1")
        base = f"{TRIPS}/{trip_id or trip['id']}/travelers"

        responses = [
            ui.post(base, json=team_form_body(email="new@example.com")),
            ui.put(f"{base}/{sam['id']}", json=team_form_body(name="Hijacked")),
            ui.delete(f"{base}/{sam['id']}"),
        ]

        assert [r.status_code for r in responses] == [404, 404, 404]
        ui.as_user(trip_owner)
        assert travelers_of(ui, trip["id"]) == [sam]

    def test_team_changes_leave_bookings_and_budget_untouched(self, ui):
        trip = create_trip(
            ui, accommodations=[wizard_accommodation()], activities=[wizard_activity()]
        )
        flight = add_flight(ui, trip["id"])
        assert set_status(ui, trip["id"], "flights", flight["id"], "confirmed").status_code == 200
        before = ui.get(f"{TRIPS}/{trip['id']}").json()

        sam = add_traveler(ui, trip["id"])
        url = f"{TRIPS}/{trip['id']}/travelers/{sam['id']}"
        assert ui.put(url, json=team_form_body(name="Sam B")).status_code == 200
        assert ui.delete(url).status_code == 200

        after = ui.get(f"{TRIPS}/{trip['id']}").json()
        for key in ("flights", "accommodations", "activities", "budget"):
            assert after[key] == before[key]
        assert after["budget"]["spent"] == 850.5


class TestWholeTripUpdate:

    @pytest.mark.parametrize("travelers", [
        [], [{"name": "Intruder", "email": "intruder@example.com", "role": "editor"}],
    ])
    def test_cannot_change_travelers(self, ui, travelers):
        trip = create_trip(ui, travelers=[wizard_traveler()])
        before = ui.get(f"{TRIPS}/{trip['id']}").json()

        response = ui.put(
            f"{TRIPS}/{trip['id']}", json={"name": "Renamed", "travelers": travelers}
        )

        assert response.status_code == 422
        assert "Traveler routes" in response.text
        assert ui.get(f"{TRIPS}/{trip['id']}").json() == before

    def test_still_updates_the_trip_and_keeps_its_travelers(self, ui):
        trip = create_trip(ui, travelers=[wizard_traveler()])

        response = ui.put(f"{TRIPS}/{trip['id']}", json={"name": "Renamed"})

        assert response.status_code == 200, response.text
        saved = ui.get(f"{TRIPS}/{trip['id']}").json()
        assert saved["name"] == "Renamed"
        assert saved["travelers"] == trip["travelers"]


# user-1 owns the Trip; these logins are on its Team (or not).
EDITOR, VIEWER, STRANGER = "user-2", "user-3", "user-4"


def log_in_with(ui, **claims):
    """Fake the token's claims for whichever user is active; None drops a claim."""
    def token() -> dict:
        base = {"sub": ui.user, "email": f"{ui.user}@example.com"}
        return {k: v for k, v in (base | claims).items() if v is not None}

    app.dependency_overrides[get_current_user] = token


@pytest.fixture
def verified(ui):
    """Every login has a name and an email the token marks as verified."""
    def token() -> dict:
        return {
            "sub": ui.user, "name": f"Name of {ui.user}",
            "email": f"{ui.user}@example.com", "email_verified": True,
        }

    app.dependency_overrides[get_current_user] = token


def team_trip(ui) -> dict:
    """A Trip with one of each Trip child, shared with an Editor and a Viewer."""
    return create_trip(ui, flights=[wizard_flight()], accommodations=[wizard_accommodation()],
                       activities=[wizard_activity()], travelers=[
        wizard_traveler(name="Eddie", email=f"{EDITOR}@example.com", role="editor"),
        wizard_traveler(name="Vera", email=f"{VIEWER}@example.com", role="viewer"),
        wizard_traveler(name="Target", email="target@example.com"),
    ])


def remove_target(ui, trip: dict):
    target = trip["travelers"][-1]["id"]
    return ui.delete(f"{TRIPS}/{trip['id']}/travelers/{target}")


class TestRemovingATravelerByRole:

    @pytest.mark.parametrize("login, expected", [
        ("user-1", 200), (EDITOR, 403), (VIEWER, 403), (STRANGER, 404),
    ])
    def test_only_the_trip_owner_may(self, ui, verified, login, expected):
        trip = team_trip(ui)
        ui.as_user(login)

        response = remove_target(ui, trip)

        assert response.status_code == expected, response.text
        ui.as_user("user-1")
        assert len(travelers_of(ui, trip["id"])) == (2 if expected == 200 else 3)

    def test_refusal_explains_itself_without_user_ids(self, ui, verified):
        trip = team_trip(ui)
        ui.as_user(EDITOR)

        response = remove_target(ui, trip)

        assert response.json() == {"message": "Only the Trip owner can do this"}


def add_someone(ui, trip: dict):
    return ui.post(
        f"{TRIPS}/{trip['id']}/travelers",
        json=team_form_body(name="New", email="new@example.com"),
    )


def promote_the_viewer(ui, trip: dict):
    vera = trip["travelers"][1]["id"]
    return ui.put(
        f"{TRIPS}/{trip['id']}/travelers/{vera}",
        json=team_form_body(name="Vera", email=f"{VIEWER}@example.com", role="editor"),
    )


class TestAddingAndEditingTravelersByRole:

    @pytest.mark.parametrize("action, success", [
        (add_someone, 201), (promote_the_viewer, 200),
    ])
    def test_the_trip_owner_may(self, ui, verified, action, success):
        trip = team_trip(ui)

        response = action(ui, trip)

        assert response.status_code == success, response.text
        assert travelers_of(ui, trip["id"]) != trip["travelers"]

    @pytest.mark.parametrize("action", [add_someone, promote_the_viewer])
    @pytest.mark.parametrize("login, expected", [
        (EDITOR, 403), (VIEWER, 403), (STRANGER, 404),
    ])
    def test_nobody_else_may_and_the_team_is_unchanged(
        self, ui, verified, action, login, expected
    ):
        trip = team_trip(ui)
        ui.as_user(login)

        response = action(ui, trip)

        assert response.status_code == expected, response.text
        ui.as_user("user-1")
        assert travelers_of(ui, trip["id"]) == trip["travelers"]


class TestDeletingATripByRole:

    def test_the_trip_owner_may(self, ui, verified):
        trip = team_trip(ui)

        response = ui.delete(f"{TRIPS}/{trip['id']}")

        assert response.status_code == 200, response.text
        assert ui.get(f"{TRIPS}/{trip['id']}").status_code == 404

    @pytest.mark.parametrize("login, expected", [
        (EDITOR, 403), (VIEWER, 403), (STRANGER, 404),
    ])
    def test_nobody_else_may_and_the_trip_survives(self, ui, verified, login, expected):
        trip = team_trip(ui)
        ui.as_user(login)

        response = ui.delete(f"{TRIPS}/{trip['id']}")

        assert response.status_code == expected, response.text
        ui.as_user("user-1")
        assert ui.get(f"{TRIPS}/{trip['id']}").json() == trip


def add_a_flight(ui, trip: dict):
    return ui.post(f"{TRIPS}/{trip['id']}/flights", json=flight_form_body())


def add_a_stay(ui, trip: dict):
    return ui.post(f"{TRIPS}/{trip['id']}/accommodations", json=accommodation_form_body())


def add_an_activity(ui, trip: dict):
    body = {"name": "Seine cruise", "date": "2026-09-22", "cost": 20,
            "category": "Sightseeing", "description": ""}
    return ui.post(f"{TRIPS}/{trip['id']}/activities", json=body)


def confirm_a_flight(ui, trip: dict):
    return set_status(ui, trip["id"], "flights", trip["flights"][0]["id"], "confirmed")


def confirm_a_stay(ui, trip: dict):
    stay = trip["accommodations"][0]["id"]
    return set_status(ui, trip["id"], "accommodations", stay, "confirmed")


def book_an_activity(ui, trip: dict):
    activity = trip["activities"][0]["id"]
    return set_status(ui, trip["id"], "activities", activity, "booked")


def edit_the_budget(ui, trip: dict):
    return put_budget(ui, trip["id"])


def edit_a_flight(ui, trip: dict):
    flight = trip["flights"][0]["id"]
    return ui.put(
        f"{TRIPS}/{trip['id']}/flights/{flight}", json=flight_form_body(airline="KLM")
    )


def rename_the_trip(ui, trip: dict):
    return ui.put(f"{TRIPS}/{trip['id']}", json={"name": "Renamed"})


def confirm_the_trip(ui, trip: dict):
    return ui.patch(f"{TRIPS}/{trip['id']}/status", json={"status": "confirmed"})


# Every action an Editor may take, with the status it succeeds with.
EDIT_ACTIONS = [(add_a_flight, 201), (add_a_stay, 201), (add_an_activity, 201), (confirm_a_flight, 200), (confirm_a_stay, 200),
                (book_an_activity, 200), (edit_the_budget, 200),
                (edit_a_flight, 200), (rename_the_trip, 200), (confirm_the_trip, 200)]


def trip_view(ui, trip_id: str) -> dict:
    """The Trip as its owner sees it."""
    ui.as_user("user-1")
    return ui.get(f"{TRIPS}/{trip_id}").json()


class TestChangingThePlanByRole:

    @pytest.mark.parametrize("action, success", EDIT_ACTIONS)
    @pytest.mark.parametrize("login", ["user-1", EDITOR])
    def test_the_owner_and_editors_may(self, ui, verified, action, success, login):
        trip = team_trip(ui)
        ui.as_user(login)

        response = action(ui, trip)

        assert response.status_code == success, response.text
        assert trip_view(ui, trip["id"]) != trip

    @pytest.mark.parametrize("action, success", EDIT_ACTIONS)
    @pytest.mark.parametrize("login, expected", [(VIEWER, 403), (STRANGER, 404)])
    def test_others_may_not_and_nothing_changes(
        self, ui, verified, action, success, login, expected
    ):
        trip = team_trip(ui)
        ui.as_user(login)

        response = action(ui, trip)

        assert response.status_code == expected, response.text
        if expected == 403:
            assert response.json() == {"message": "You can only view this Trip"}
        assert trip_view(ui, trip["id"]) == trip


class TestWhoCountsAsAnEditor:

    def shared_with(self, ui, repo, *records) -> dict:
        """A Trip whose saved Travelers are (email, role), as old data may be."""
        trip = create_trip(ui)
        repo._storage[int(trip["id"])].travelers = [
            Traveler(id=f"old-{n}", name="Sam", email=email, role=role)
            for n, (email, role) in enumerate(records)
        ]
        ui.as_user(EDITOR)
        return trip

    @pytest.mark.parametrize("records, expected", [
        ([(" User-2@Example.COM ", "editor")], 201),
        ([("user-2@example.com", "editor"), ("USER-2@example.com", "editor")], 201),
        ([("user-2@example.com", "editor"), ("USER-2@example.com", "viewer")], 403),
        ([("user-2@example.com", "owner")], 403),
        ([("user-2@example.org", "editor")], 404),
    ])
    def test_role_comes_from_the_matching_travelers(
        self, ui, verified, repo, records, expected
    ):
        trip = self.shared_with(ui, repo, *records)

        assert add_a_flight(ui, trip).status_code == expected

    def test_a_lookalike_address_is_a_different_address(self, ui, verified, repo):
        # U+212A (Kelvin sign) lowercases to a plain "k".
        trip = self.shared_with(ui, repo, ("kate@example.com", "editor"))
        log_in_with(ui, email="\u212Aate@example.com", email_verified=True)

        assert add_a_flight(ui, trip).status_code == 404
        assert listed(ui) == []

    def test_non_ascii_addresses_still_ignore_case(self, ui, verified, repo):
        trip = self.shared_with(ui, repo, ("jos\u00e9@example.com", "editor"))
        log_in_with(ui, email="JOS\u00c9@example.com", email_verified=True)

        assert add_a_flight(ui, trip).status_code == 201

    def test_an_unverified_email_grants_nothing(self, ui, repo):
        trip = self.shared_with(ui, repo, ("user-2@example.com", "editor"))
        log_in_with(ui, email_verified=False)

        assert add_a_flight(ui, trip).status_code == 404

    @pytest.mark.parametrize("change, expected", [
        ({"role": "viewer"}, 403),
        ({"email": "someone.else@example.com"}, 404),
        (None, 404),  # removed
    ])
    def test_a_team_change_applies_to_the_next_request(
        self, ui, verified, change, expected
    ):
        trip = team_trip(ui)
        eddie = trip["travelers"][0]
        url = f"{TRIPS}/{trip['id']}/travelers/{eddie['id']}"
        ui.as_user(EDITOR)
        assert add_a_flight(ui, trip).status_code == 201

        ui.as_user("user-1")
        body = {"name": "Eddie", "email": eddie["email"], "role": "editor"}
        response = ui.delete(url) if change is None else ui.put(url, json=body | change)
        assert response.status_code == 200, response.text

        ui.as_user(EDITOR)
        assert add_a_flight(ui, trip).status_code == expected


class TestOpeningATripByRole:

    @pytest.mark.parametrize("login, expected", [
        ("user-1", 200), (EDITOR, 200), (VIEWER, 200), (STRANGER, 404),
    ])
    def test_everyone_on_the_team_sees_the_whole_trip(self, ui, verified, login, expected):
        trip = team_trip(ui)
        ui.as_user(login)

        response = ui.get(f"{TRIPS}/{trip['id']}")

        assert response.status_code == expected, response.text
        if expected == 200:
            # The same Trip for everyone; only what they may do with it differs.
            assert response.json() | {"access": "owner"} == trip


def open_the_trip(ui, trip: dict):
    return ui.get(f"{TRIPS}/{trip['id']}")


def delete_the_trip(ui, trip: dict):
    return ui.delete(f"{TRIPS}/{trip['id']}")


ALL_TRIP_ACTIONS = [action for action, _ in EDIT_ACTIONS] + [
    open_the_trip, delete_the_trip, add_someone, promote_the_viewer, remove_target,
]


@pytest.mark.parametrize("action", ALL_TRIP_ACTIONS)
@pytest.mark.parametrize("login", [EDITOR, VIEWER])
def test_an_unverified_email_opens_no_route(ui, action, login):
    trip = team_trip(ui)
    ui.as_user(login)
    log_in_with(ui, email_verified=False)

    assert action(ui, trip).status_code == 404


@pytest.mark.parametrize("flag", [None, False, "true", "false", 1])
def test_only_a_true_verified_flag_shares_a_trip(ui, flag):
    """A missing or oddly typed flag must not count as verified."""
    trip = team_trip(ui)
    ui.as_user(VIEWER)
    log_in_with(ui, email_verified=flag)

    assert open_the_trip(ui, trip).status_code == 404
    assert listed(ui) == []


def test_a_verified_flag_without_an_email_shares_nothing(ui):
    trip = team_trip(ui)
    ui.as_user(VIEWER)
    log_in_with(ui, email=None, email_verified=True)

    assert open_the_trip(ui, trip).status_code == 404
    assert listed(ui) == []


class LockRecordingRepository(InMemoryTripRepository):
    """Records whether each load asked to lock the Trip until the request ends."""

    def __init__(self):
        super().__init__()
        self.locked_loads = []

    async def find_by_id(self, trip_id, for_update=False):
        self.locked_loads.append(for_update)
        return await super().find_by_id(trip_id)


# save() rewrites the whole Trip, so a change must hold the lock from its first
# load; otherwise it can undo what another request saved in between, including
# a Traveler's removal. (In-memory storage can't show the race itself.)
@pytest.mark.parametrize("action", ALL_TRIP_ACTIONS)
def test_every_change_locks_the_trip_before_reading_it(ui, verified, action):
    repo = LockRecordingRepository()
    app.dependency_overrides[get_trip_repository] = lambda: repo
    trip = team_trip(ui)
    repo.locked_loads.clear()

    assert action(ui, trip).status_code < 300

    changes = action is not open_the_trip
    assert repo.locked_loads and set(repo.locked_loads) == {changes}


def test_every_route_on_a_trip_has_role_tests(ui, verified):
    """A new route under a Trip fails here until it joins ALL_TRIP_ACTIONS."""
    exercised = set()
    for action in ALL_TRIP_ACTIONS:
        request = action(ui, team_trip(ui)).request
        exercised |= {
            (request.method, route.path) for route in router.routes
            if request.method in route.methods and route.path_regex.match(request.url.path)
        }

    assert exercised == {
        (method, route.path) for route in router.routes
        for method in route.methods if "{trip_id}" in route.path
    }


OWNER_DETAILS = {"name": "Name of user-1", "email": "user-1@example.com"}


def forget_owner_details(repo, trip: dict):
    """Make the Trip look like one saved before owner details were stored."""
    saved = repo._storage[int(trip["id"])]
    saved.owner_name = saved.owner_email = None


class TestWhoseTripItIs:

    @pytest.mark.parametrize("login, access", [
        ("user-1", "owner"), (EDITOR, "editor"), (VIEWER, "viewer"),
    ])
    def test_a_response_says_who_owns_it_and_what_you_may_do(
        self, ui, verified, login, access
    ):
        trip = team_trip(ui)
        ui.as_user(login)

        seen = ui.get(f"{TRIPS}/{trip['id']}").json()

        assert (seen["access"], seen["owner"]) == (access, OWNER_DETAILS)

    def test_a_new_trip_already_names_its_owner(self, ui, verified):
        trip = team_trip(ui)

        assert (trip["access"], trip["owner"]) == ("owner", OWNER_DETAILS)

    def test_an_editors_change_keeps_the_owner_details(self, ui, verified):
        trip = team_trip(ui)
        ui.as_user(EDITOR)

        response = rename_the_trip(ui, trip)

        assert response.json()["owner"] == OWNER_DETAILS
        assert response.json()["access"] == "editor"
        ui.as_user(VIEWER)
        assert ui.get(f"{TRIPS}/{trip['id']}").json()["owner"] == OWNER_DETAILS

    def test_an_older_trip_has_no_owner_details_for_travelers(self, ui, verified, repo):
        trip = team_trip(ui)
        forget_owner_details(repo, trip)
        ui.as_user(VIEWER)

        seen = ui.get(f"{TRIPS}/{trip['id']}").json()

        assert seen["owner"] == {"name": None, "email": None}


def listed(ui) -> list:
    """(name, access) of every Trip in the caller's list."""
    body = ui.get(TRIPS).json()
    assert body["total"] == len(body["trips"])
    return sorted((trip["name"], trip["access"]) for trip in body["trips"])


class TooBroadRepository(InMemoryTripRepository):
    """A list query with a bug: it returns every Trip there is."""

    async def find_all_accessible(self, user_id, verified_email):
        return list(self._storage.values())


class TestSharedTripsInTheList:

    @pytest.mark.parametrize("login, access", [(EDITOR, "editor"), (VIEWER, "viewer")])
    def test_a_traveler_sees_shared_trips_beside_their_own(
        self, ui, verified, login, access
    ):
        team_trip(ui)
        ui.as_user(login)
        create_trip(ui, name="My own")

        assert listed(ui) == [("Eurotrip", access), ("My own", "owner")]

    def test_the_email_matches_ignoring_case_and_spaces(self, ui, verified, repo):
        trip = create_trip(ui)
        repo._storage[int(trip["id"])].travelers = [
            Traveler(id="t1", name="Sam", email=" User-2@Example.COM ", role="viewer")
        ]
        ui.as_user(EDITOR)

        assert listed(ui) == [("Eurotrip", "viewer")]

    def test_a_stranger_sees_nothing(self, ui, verified):
        team_trip(ui)

        assert listed(ui.as_user(STRANGER)) == []

    def test_an_unverified_email_lists_only_your_own_trips(self, ui):
        team_trip(ui)

        assert listed(ui.as_user(EDITOR)) == []

    def test_a_query_that_returns_too_much_still_exposes_nothing(self, ui, verified):
        leaky = TooBroadRepository()
        app.dependency_overrides[get_trip_repository] = lambda: leaky
        team_trip(ui)

        assert listed(ui.as_user(STRANGER)) == []
        assert listed(ui.as_user(VIEWER)) == [("Eurotrip", "viewer")]


class TestOwnerDetailsOnOlderTrips:

    def shared_owner(self, ui, trip: dict) -> dict:
        ui.as_user(VIEWER)
        return ui.get(f"{TRIPS}/{trip['id']}").json()["owner"]

    def test_they_appear_once_the_owner_lists_their_trips(self, ui, verified, repo):
        trip = team_trip(ui)
        forget_owner_details(repo, trip)
        assert self.shared_owner(ui, trip) == {"name": None, "email": None}

        ui.as_user("user-1").get(TRIPS)

        assert self.shared_owner(ui, trip) == OWNER_DETAILS

    def test_a_travelers_listing_does_not_claim_the_trip(self, ui, verified, repo):
        trip = team_trip(ui)
        forget_owner_details(repo, trip)

        ui.as_user(EDITOR).get(TRIPS)

        assert self.shared_owner(ui, trip) == {"name": None, "email": None}

    def test_a_login_without_a_name_keeps_the_known_one(self, ui, verified):
        trip = team_trip(ui)
        log_in_with(ui, email="new@example.com")

        ui.get(TRIPS)

        log_in_with(ui, email_verified=True)
        assert self.shared_owner(ui, trip) == {
            "name": "Name of user-1", "email": "new@example.com",
        }


class TestWholeTripUpdateValidation:
    """An invalid Trip saved here couldn't be loaded again, by anyone on the Team."""

    @pytest.mark.parametrize("changes", [
        {"endDate": "2000-01-01"},
        {"destination": ""},
        {"destination": "   "},
        {"name": "   "},
        {"name": "Renamed", "startDate": "2027-01-01"},
        {"flights": [flight_form_body(
            arrival={"airport": "CDG", "city": "Paris", "time": "2026-09-19T10:00:00.000Z"}
        )]},
    ])
    def test_invalid_changes_are_rejected_and_nothing_changes(self, ui, verified, changes):
        trip = team_trip(ui)
        ui.as_user(EDITOR)

        response = ui.put(f"{TRIPS}/{trip['id']}", json=changes)

        assert response.status_code == 422, response.text
        assert trip_view(ui, trip["id"]) == trip

    def test_dates_can_move_together(self, ui, verified):
        trip = team_trip(ui)
        ui.as_user(EDITOR)

        response = ui.put(
            f"{TRIPS}/{trip['id']}",
            json={"startDate": "2027-03-01", "endDate": "2027-03-05"},
        )

        assert response.status_code == 200, response.text
        assert trip_view(ui, trip["id"])["endDate"] == "2027-03-05"


class TestTripPlansList:

    def test_lists_only_the_callers_trips(self, ui):
        create_trip(ui, name="Mine")
        ui.as_user("user-2")
        create_trip(ui, name="Theirs")
        ui.as_user("user-1")

        response = ui.get(TRIPS)

        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 1
        assert [t["name"] for t in body["trips"]] == ["Mine"]

    def test_user_without_trips_sees_empty_list(self, ui):
        create_trip(ui)

        response = ui.as_user("user-2").get(TRIPS)

        assert response.json() == {"trips": [], "total": 0}


class TestTripDetails:

    def test_returns_full_trip_shape_the_ui_reads(self, ui):
        created = create_trip(ui, accommodations=[wizard_accommodation()])

        response = ui.get(f"{TRIPS}/{created['id']}")

        assert response.status_code == 200
        trip = response.json()
        assert trip["startDate"] == "2026-09-19"
        assert trip["endDate"] == "2026-09-27"
        accommodation = trip["accommodations"][0]
        assert {"checkIn", "checkOut", "pricePerNight", "totalPrice", "rating", "amenities"} <= accommodation.keys()

    def test_missing_trip_returns_404(self, ui):
        assert ui.get(f"{TRIPS}/999").status_code == 404

    def test_someone_elses_trip_returns_404(self, ui):
        trip = create_trip(ui)

        assert ui.as_user("user-2").get(f"{TRIPS}/{trip['id']}").status_code == 404


class TestTripStatus:

    def test_changes_status(self, ui):
        trip = create_trip(ui)

        response = ui.patch(f"{TRIPS}/{trip['id']}/status", json={"status": "confirmed"})

        assert response.status_code == 200
        assert response.json()["status"] == "confirmed"
        assert ui.get(f"{TRIPS}/{trip['id']}").json()["status"] == "confirmed"

    def test_unknown_status_returns_422(self, ui):
        trip = create_trip(ui)

        response = ui.patch(f"{TRIPS}/{trip['id']}/status", json={"status": "booked"})

        assert response.status_code == 422

    def test_someone_elses_trip_returns_404(self, ui):
        trip = create_trip(ui)

        response = ui.as_user("user-2").patch(
            f"{TRIPS}/{trip['id']}/status", json={"status": "confirmed"}
        )

        assert response.status_code == 404


class TestFlightsTab:

    def test_add_edit_confirm_cancel_journey_tracks_spent(self, ui):
        trip_id = create_trip(ui)["id"]

        flight = add_flight(ui, trip_id)
        assert flight["status"] == "pending"
        assert spent(ui, trip_id) == 0

        edited = ui.put(
            f"{TRIPS}/{trip_id}/flights/{flight['id']}", json=flight_form_body(price=900)
        )
        assert edited.status_code == 200
        [edited_flight] = edited.json()["flights"]
        assert edited_flight["id"] == flight["id"]
        assert edited_flight["price"] == 900

        confirmed = set_status(ui, trip_id, "flights", flight["id"], "confirmed")
        assert confirmed.status_code == 200
        assert confirmed.json()["budget"]["spent"] == 900

        cancelled = set_status(ui, trip_id, "flights", flight["id"], "cancelled")
        assert cancelled.status_code == 200
        assert cancelled.json()["budget"]["spent"] == 0

    def test_adding_a_flight_keeps_other_children(self, ui):
        trip_id = create_trip(ui, accommodations=[wizard_accommodation()])["id"]

        add_flight(ui, trip_id)

        trip = ui.get(f"{TRIPS}/{trip_id}").json()
        assert len(trip["flights"]) == 1
        assert len(trip["accommodations"]) == 1

    def test_illegal_transition_returns_422(self, ui):
        trip_id = create_trip(ui)["id"]
        flight = add_flight(ui, trip_id)
        set_status(ui, trip_id, "flights", flight["id"], "confirmed")

        response = set_status(ui, trip_id, "flights", flight["id"], "pending")

        assert response.status_code == 422

    def test_edit_with_arrival_before_departure_returns_422(self, ui):
        trip_id = create_trip(ui)["id"]
        flight = add_flight(ui, trip_id)

        response = ui.put(
            f"{TRIPS}/{trip_id}/flights/{flight['id']}",
            json=flight_form_body(
                arrival={"airport": "CDG", "city": "Paris", "time": "2026-09-19T10:00:00.000Z"}
            ),
        )

        assert response.status_code == 422

    def test_unknown_flight_returns_404(self, ui):
        trip_id = create_trip(ui)["id"]

        assert set_status(ui, trip_id, "flights", "nope", "confirmed").status_code == 404
        assert ui.put(f"{TRIPS}/{trip_id}/flights/nope", json=flight_form_body()).status_code == 404


class TestStaysTab:

    def test_add_confirm_cancel_journey_tracks_accommodation_total(self, ui):
        trip_id = create_trip(ui)["id"]

        accommodation = add_accommodation(ui, trip_id, totalPrice=650.5)
        assert accommodation["status"] == "pending"
        assert accommodation["rating"] is None
        assert spent(ui, trip_id) == 0

        confirmed = set_status(ui, trip_id, "accommodations", accommodation["id"], "confirmed")
        assert confirmed.status_code == 200
        # Accommodation total, not nights x nightly rate (3 x 200 = 600)
        assert confirmed.json()["budget"]["spent"] == 650.5

        cancelled = set_status(ui, trip_id, "accommodations", accommodation["id"], "cancelled")
        assert cancelled.json()["budget"]["spent"] == 0

    @pytest.mark.parametrize("accommodation_type", ["hotel", "airbnb", "hostel", "resort"])
    def test_every_accommodation_type_can_be_added(self, ui, accommodation_type):
        trip_id = create_trip(ui)["id"]

        accommodation = add_accommodation(ui, trip_id, type=accommodation_type)

        assert accommodation["type"] == accommodation_type

    def test_added_accommodation_is_listed_on_trip_details(self, ui):
        trip_id = create_trip(ui)["id"]
        accommodation = add_accommodation(ui, trip_id, amenities=["WiFi", "Pool"], rating=4.5)

        [listed] = ui.get(f"{TRIPS}/{trip_id}").json()["accommodations"]

        assert listed["id"] == accommodation["id"]
        assert listed["amenities"] == ["WiFi", "Pool"]
        assert listed["rating"] == 4.5

    def test_illegal_transition_returns_422(self, ui):
        trip_id = create_trip(ui)["id"]
        accommodation = add_accommodation(ui, trip_id)
        set_status(ui, trip_id, "accommodations", accommodation["id"], "confirmed")

        response = set_status(ui, trip_id, "accommodations", accommodation["id"], "pending")

        assert response.status_code == 422

    def test_unknown_accommodation_returns_404(self, ui):
        trip_id = create_trip(ui)["id"]

        assert set_status(ui, trip_id, "accommodations", "nope", "confirmed").status_code == 404


class TestActivitiesTab:

    def test_booking_adds_cost_and_cancelling_removes_it(self, ui):
        trip = create_trip(ui, activities=[wizard_activity(cost=45)])
        activity_id = trip["activities"][0]["id"]

        booked = set_status(ui, trip["id"], "activities", activity_id, "booked")
        assert booked.status_code == 200
        assert booked.json()["budget"]["spent"] == 45

        cancelled = set_status(ui, trip["id"], "activities", activity_id, "cancelled")
        assert cancelled.json()["budget"]["spent"] == 0

    def test_confirmed_is_not_an_activity_status(self, ui):
        trip = create_trip(ui, activities=[wizard_activity()])
        activity_id = trip["activities"][0]["id"]

        response = set_status(ui, trip["id"], "activities", activity_id, "confirmed")

        assert response.status_code == 422


def budget_form_body(**overrides) -> dict:
    """Budget as the Budget tab edit form submits it."""
    body = {
        "total": 3000,
        "categories": [
            {"category": "Food", "planned": 600, "spent": 120},
            {"category": "Transport", "planned": 400, "spent": 0},
        ],
    }
    body.update(overrides)
    return body


def put_budget(ui, trip_id: str, **overrides):
    return ui.put(f"{TRIPS}/{trip_id}/budget", json=budget_form_body(**overrides))


class TestBudgetTab:

    def test_edit_total_and_categories_keeps_spent_derived(self, ui):
        trip_id = create_trip(ui)["id"]
        flight = add_flight(ui, trip_id, price=900)
        set_status(ui, trip_id, "flights", flight["id"], "confirmed")

        response = put_budget(ui, trip_id)

        assert response.status_code == 200
        assert response.json()["budget"] == {
            "total": 3000,
            "spent": 900,
            "categories": [
                {"category": "Food", "planned": 600, "spent": 120},
                {"category": "Transport", "planned": 400, "spent": 0},
            ],
        }
        assert ui.get(f"{TRIPS}/{trip_id}").json()["budget"]["total"] == 3000

    def test_spent_sent_by_the_client_is_ignored(self, ui):
        trip_id = create_trip(ui)["id"]

        response = ui.put(
            f"{TRIPS}/{trip_id}/budget", json={**budget_form_body(), "spent": 999}
        )

        assert response.json()["budget"]["spent"] == 0

    def test_removing_every_category_and_zero_total_is_allowed(self, ui):
        trip_id = create_trip(ui)["id"]
        put_budget(ui, trip_id)

        response = put_budget(ui, trip_id, total=0, categories=[])

        assert response.status_code == 200
        assert response.json()["budget"] == {"total": 0, "spent": 0, "categories": []}

    def test_total_below_spent_is_allowed(self, ui):
        trip_id = create_trip(ui)["id"]
        flight = add_flight(ui, trip_id, price=900)
        set_status(ui, trip_id, "flights", flight["id"], "confirmed")

        response = put_budget(ui, trip_id, total=500)

        assert response.status_code == 200
        assert response.json()["budget"]["spent"] == 900

    def test_duplicate_category_names_return_422(self, ui):
        trip_id = create_trip(ui)["id"]

        response = put_budget(ui, trip_id, categories=[
            {"category": "Food", "planned": 100, "spent": 0},
            {"category": " food ", "planned": 50, "spent": 0},
        ])

        assert response.status_code == 422
        assert ui.get(f"{TRIPS}/{trip_id}").json()["budget"]["total"] == 5000

    @pytest.mark.parametrize("body", [
        {"total": -1},
        {"categories": [{"category": "Food", "planned": -1, "spent": 0}]},
        {"categories": [{"category": "Food", "planned": 10, "spent": -1}]},
        {"categories": [{"category": "", "planned": 10, "spent": 0}]},
        {"categories": [{"category": "   ", "planned": 10, "spent": 0}]},
    ])
    def test_invalid_budget_returns_422(self, ui, body):
        trip_id = create_trip(ui)["id"]

        assert put_budget(ui, trip_id, **body).status_code == 422

    def test_missing_trip_returns_404(self, ui):
        assert put_budget(ui, "999").status_code == 404

    def test_trip_update_cannot_overwrite_spent(self, ui):
        trip_id = create_trip(ui)["id"]

        response = ui.put(
            f"{TRIPS}/{trip_id}",
            json={"budget": {"total": 100, "spent": 999, "categories": []}},
        )

        assert response.status_code == 200
        assert response.json()["budget"]["spent"] == 0

    def test_trip_creation_cannot_set_spent(self, ui):
        trip = create_trip(ui, budget={"total": 100, "spent": 999, "categories": []})

        assert trip["budget"]["spent"] == 0


class TestOwnership:

    @pytest.fixture
    def foreign_trip(self, ui):
        trip = create_trip(
            ui, accommodations=[wizard_accommodation()], activities=[wizard_activity()]
        )
        flight = add_flight(ui, trip["id"])
        ui.as_user("user-2")
        return trip, flight

    def test_cannot_add_children_to_someone_elses_trip(self, ui, foreign_trip):
        trip, _ = foreign_trip

        assert ui.post(f"{TRIPS}/{trip['id']}/flights", json=flight_form_body()).status_code == 404
        assert ui.post(
            f"{TRIPS}/{trip['id']}/accommodations", json=accommodation_form_body()
        ).status_code == 404
        assert put_budget(ui, trip["id"]).status_code == 404

    def test_cannot_change_children_of_someone_elses_trip(self, ui, foreign_trip):
        trip, flight = foreign_trip
        trip_id = trip["id"]

        assert ui.put(
            f"{TRIPS}/{trip_id}/flights/{flight['id']}", json=flight_form_body()
        ).status_code == 404
        assert set_status(ui, trip_id, "flights", flight["id"], "confirmed").status_code == 404
        assert set_status(
            ui, trip_id, "accommodations", trip["accommodations"][0]["id"], "confirmed"
        ).status_code == 404
        assert set_status(
            ui, trip_id, "activities", trip["activities"][0]["id"], "booked"
        ).status_code == 404

    def test_owner_trip_is_left_untouched(self, ui, foreign_trip):
        trip, _ = foreign_trip
        ui.post(f"{TRIPS}/{trip['id']}/flights", json=flight_form_body())

        owner_view = ui.as_user("user-1").get(f"{TRIPS}/{trip['id']}").json()

        assert len(owner_view["flights"]) == 1
