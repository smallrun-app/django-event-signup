# Event sign-up

[![Deploy to SmallRun](https://www.smallrun.app/deploy-button.svg)](https://console.smallrun.app/deploy?repo=https://github.com/smallrun-app/django-event-signup)

A small Django app where people create events and sign up for them. The home
page lists the coming events with the places left. The person who created an
event can edit or cancel it, see who signed up, and download the names as CSV.
An event that has started or is cancelled can no longer be changed.

The app has no login of its own: [SmallRun](https://www.smallrun.app) signs
people in and sends who they are in the `X-SmallRun-User-*` headers. The SQLite
database and the app's secret key are in `data/`, made on the first start.

## Deploy your own copy

Click the button at the top, or tell your agent:

> Clone https://github.com/smallrun-app/django-event-signup and deploy it to SmallRun. Follow https://www.smallrun.app/AGENTS.md.

- The copy runs in your own SmallRun account and uses your free trial or one of your app slots.
- A new app is public: anyone can open it. To let in only the people you invite, make it private in the console or with `smallrun visibility private`.
- An agent wrote this app from one prompt: see [PROMPT.md](PROMPT.md).

## Run it

You need Python 3.12.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
gunicorn config.wsgi --bind 127.0.0.1:8000
```

Open http://127.0.0.1:8000. You are a visitor there: the sign-in link works
only on SmallRun.

## Run the tests

```sh
python manage.py test
```

## Try it as a signed-in person

Send the headers that SmallRun sends. The first request gets the CSRF token
that Django needs for each form.

```sh
URL=http://127.0.0.1:8000
curl -s -o /dev/null -c cookies.txt -H "X-SmallRun-User-Id: ann" $URL/events/new
TOKEN=$(awk '$6 == "csrftoken" {print $7}' cookies.txt)

as_ann() {
  curl -s -b cookies.txt -H "X-CSRFToken: $TOKEN" \
    -H "X-SmallRun-User-Id: ann" -H "X-SmallRun-User-Name: Ann" "$@"
}

# Create an event. The Location header has its address.
as_ann -i $URL/events/new -d title="Garden day" -d description="Bring gloves." \
  -d place="Town park" -d starts_at=2030-05-01T10:00 -d capacity=20

# Sign up for event 1, get the names, and take the sign-up back.
as_ann -X POST $URL/events/1/signup
as_ann $URL/events/1/signups.csv
as_ann -X POST $URL/events/1/withdraw

rm cookies.txt
```

Use another id and name to be another person.
