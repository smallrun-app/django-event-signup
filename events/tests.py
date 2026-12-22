import csv
import io
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.db import connection
from django.test import Client, TestCase, TransactionTestCase
from django.utils import timezone

from .models import Event, Signup


def client_for(user_id, name=None, **kwargs):
    """A browser of a signed-in person, with the headers SmallRun sends."""
    # A test client takes header values as WSGI does: UTF-8 bytes read as Latin-1.
    wsgi_name = (name or user_id.title()).encode().decode("latin-1")
    headers = {"X-SmallRun-User-Id": user_id, "X-SmallRun-User-Name": wsgi_name}
    return Client(headers=headers, **kwargs)


def make_event(**changes):
    values = {
        "owner_id": "olga",
        "title": "Garden day",
        "description": "Bring gloves.",
        "place": "Town park",
        "starts_at": timezone.now() + timedelta(days=7),
        "capacity": 2,
    }
    return Event.objects.create(**(values | changes))


def form_data(**changes):
    starts_at = timezone.now() + timedelta(days=30)
    values = {
        "title": "Book club",
        "description": "We read one chapter.",
        "place": "Library",
        "starts_at": starts_at.strftime("%Y-%m-%dT%H:%M"),
        "capacity": "10",
    }
    return values | changes


class VisitorTests(TestCase):
    def test_healthz(self):
        self.assertEqual(self.client.get("/healthz").status_code, 200)

    def test_home_lists_coming_events_by_date(self):
        make_event(title="Later", starts_at=timezone.now() + timedelta(days=9))
        make_event(title="Sooner", starts_at=timezone.now() + timedelta(days=1))
        make_event(title="Past", starts_at=timezone.now() - timedelta(days=1))
        page = self.client.get("/").content.decode()
        self.assertLess(page.index("Sooner"), page.index("Later"))
        self.assertNotIn("Past", page)
        self.assertIn("2 of 2 places left", page)

    def test_event_page_has_a_sign_in_link_and_no_button(self):
        event = make_event()
        response = self.client.get(f"/events/{event.pk}")
        self.assertContains(response, f"/.smallrun/login?next=%2Fevents%2F{event.pk}")
        self.assertNotContains(response, "<button")

    def test_visitor_cannot_change_anything(self):
        event = make_event()
        for path in ("new", f"{event.pk}/edit", f"{event.pk}/signups.csv"):
            response = self.client.get(f"/events/{path}")
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response["Location"].startswith("/.smallrun/login?next="))
        for path in ("new", f"{event.pk}/edit", f"{event.pk}/cancel",
                     f"{event.pk}/signup", f"{event.pk}/withdraw"):
            response = self.client.post(f"/events/{path}", form_data())
            self.assertEqual(response.status_code, 403)
        self.assertEqual(Event.objects.get().title, "Garden day")
        self.assertEqual(Signup.objects.count(), 0)

    def test_unknown_event(self):
        self.assertEqual(self.client.get("/events/99").status_code, 404)
        self.assertEqual(self.client.get(f"/events/{10**30}").status_code, 404)


class OrganiserTests(TestCase):
    def setUp(self):
        self.olga = client_for("olga")

    def test_create(self):
        response = self.olga.post("/events/new", form_data(starts_at="2030-05-01T18:30"))
        event = Event.objects.get()
        self.assertRedirects(response, f"/events/{event.pk}")
        self.assertEqual(event.owner_id, "olga")
        self.assertEqual(event.starts_at.isoformat(), "2030-05-01T18:30:00+00:00")

    def test_bad_input_is_refused(self):
        bad_values = [
            {"title": " "},
            {"title": "x" * 101},
            {"description": ""},
            {"description": "x" * 2001},
            {"place": ""},
            {"place": "x" * 201},
            {"capacity": "0"},
            {"capacity": "501"},
            {"capacity": "many"},
            {"starts_at": "tomorrow"},
            {"starts_at": "2020-01-01T10:00"},
            {"starts_at": "9999-12-31T23:59-10:00"},
        ]
        for bad in bad_values:
            with self.subTest(bad):
                response = self.olga.post("/events/new", form_data(**bad))
                self.assertEqual(response.status_code, 400)
        self.assertEqual(Event.objects.count(), 0)

    def test_text_is_escaped(self):
        event = make_event(title="<script>x</script>", description="<script>y</script>")
        self.assertNotContains(self.client.get(f"/events/{event.pk}"), "<script>")

    def test_edit(self):
        event = make_event()
        self.assertContains(self.olga.get(f"/events/{event.pk}/edit"), "Garden day")
        self.olga.post(f"/events/{event.pk}/edit", form_data(capacity="5"))
        event = Event.objects.get()
        self.assertEqual((event.title, event.capacity), ("Book club", 5))

    def test_places_cannot_go_below_the_signups(self):
        event = make_event()
        for user in ("ann", "bob"):
            event.signups.create(user_id=user, name=user)
        response = self.olga.post(f"/events/{event.pk}/edit", form_data(capacity="1"))
        self.assertContains(response, "2 people have signed up", status_code=400)
        self.assertEqual(Event.objects.get().capacity, 2)

    def test_cancel(self):
        event = make_event()
        self.olga.post(f"/events/{event.pk}/cancel")
        self.assertTrue(Event.objects.get().cancelled)
        response = self.olga.post(f"/events/{event.pk}/edit", form_data())
        self.assertEqual(response.status_code, 409)

    def test_only_the_owner_manages_an_event(self):
        event = make_event()
        event.signups.create(user_id="bob", name="Bob Brown")
        ann = client_for("ann")
        self.assertNotContains(ann.get(f"/events/{event.pk}"), "Bob Brown")
        self.assertContains(self.olga.get(f"/events/{event.pk}"), "Bob Brown")
        self.assertEqual(ann.get(f"/events/{event.pk}/signups.csv").status_code, 403)
        self.assertEqual(ann.get(f"/events/{event.pk}/edit").status_code, 403)
        for action in ("edit", "cancel"):
            response = ann.post(f"/events/{event.pk}/{action}", form_data())
            self.assertEqual(response.status_code, 403)
        event = Event.objects.get()
        self.assertEqual((event.title, event.cancelled), ("Garden day", False))

    def test_csv_is_safe_for_a_spreadsheet(self):
        event = make_event(capacity=10)
        names = ["Zoë", "=1+1", " @SUM(A1)", "a;=1+1", 'say "hi", all']
        for number, name in enumerate(names):
            event.signups.create(user_id=str(number), name=name)
        response = self.olga.get(f"/events/{event.pk}/signups.csv")
        self.assertIn("attachment", response["Content-Disposition"])
        text = response.content.decode("utf-8-sig")
        self.assertIn('"a;=1+1"', text)
        rows = list(csv.reader(io.StringIO(text)))
        self.assertEqual(
            [row[0] for row in rows],
            ["Name", "Zoë", "'=1+1", "' @SUM(A1)", "a;=1+1", 'say "hi", all'],
        )


class SignupTests(TestCase):
    def test_sign_up_and_take_it_back(self):
        event = make_event()
        zoe = client_for("zoe", "Zoë")
        for _ in range(2):  # a second click changes nothing
            zoe.post(f"/events/{event.pk}/signup")
        self.assertEqual(Signup.objects.get().name, "Zoë")
        page = zoe.get(f"/events/{event.pk}")
        self.assertContains(page, "You are signed up")
        self.assertContains(page, "1 of 2 places left")
        zoe.post(f"/events/{event.pk}/withdraw")
        self.assertEqual(Signup.objects.count(), 0)

    def test_closed_events_take_nobody(self):
        full = make_event(capacity=1)
        full.signups.create(user_id="bob", name="Bob")
        started = make_event(starts_at=timezone.now())
        cancelled = make_event(cancelled=True)
        ann = client_for("ann")
        for event in (full, started, cancelled):
            response = ann.post(f"/events/{event.pk}/signup")
            self.assertEqual(response.status_code, 409)
            self.assertNotContains(ann.get(f"/events/{event.pk}"), "<button")
        self.assertFalse(Signup.objects.filter(user_id="ann").exists())


class CsrfTests(TestCase):
    def test_post_needs_a_token(self):
        ann = client_for("ann", enforce_csrf_checks=True)
        self.assertEqual(ann.post("/events/new", form_data()).status_code, 403)

    def test_form_works_behind_https(self):
        ann = client_for("ann", enforce_csrf_checks=True)
        ann.get("/events/new")
        response = ann.post(
            "/events/new",
            form_data(csrfmiddlewaretoken=ann.cookies["csrftoken"].value),
            headers={
                "Host": "events.example",
                "Origin": "https://events.example",
                "X-Forwarded-Proto": "https",
            },
        )
        self.assertEqual(response.status_code, 302)


class LastPlaceTests(TransactionTestCase):
    def test_people_who_sign_up_at_once_cannot_overfill_an_event(self):
        event = make_event(capacity=3)

        def sign_up(number):
            try:
                client = client_for(f"user-{number}")
                return client.post(f"/events/{event.pk}/signup").status_code
            finally:
                connection.close()

        with ThreadPoolExecutor(10) as pool:
            statuses = list(pool.map(sign_up, range(10)))
        self.assertEqual(sorted(statuses), [302] * 3 + [409] * 7)
        self.assertEqual(event.signups.count(), 3)
