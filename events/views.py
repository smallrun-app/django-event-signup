import csv

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .forms import EventForm
from .identity import sign_in_required
from .models import Event


@require_safe
def healthz(request):
    return HttpResponse("ok", content_type="text/plain")


@require_safe
def home(request):
    events = Event.objects.filter(starts_at__gt=timezone.now())
    return render(request, "home.html", {"events": events.order_by("starts_at", "pk")})


@require_safe
def show_event(request, pk):
    return event_page(request, get_object_or_404(Event, pk=pk))


def event_page(request, event, error="", status=200):
    person = request.person
    is_owner = person is not None and person.id == event.owner_id
    context = {
        "event": event,
        "error": error,
        "is_owner": is_owner,
        "signed_up": person is not None
        and event.signups.filter(user_id=person.id).exists(),
        # Only the owner's page gets the names.
        "signups": event.signups.order_by("created_at", "pk") if is_owner else None,
    }
    return render(request, "event.html", context, status=status)


def get_own_event(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if event.owner_id != request.person.id:
        raise PermissionDenied("Only the person who created this event can do that.")
    return event


@require_http_methods(["GET", "POST"])
@sign_in_required
def create_event(request):
    form = EventForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.instance.owner_id = request.person.id
        event = form.save()
        return redirect("event", pk=event.pk)
    return form_page(request, form)


@require_http_methods(["GET", "POST"])
@sign_in_required
@transaction.atomic  # nobody can sign up between the check of the places and the save
def edit_event(request, pk):
    event = get_own_event(request, pk)
    if not event.is_open:
        return event_page(request, event, "This event can no longer be changed.", 409)
    form = EventForm(request.POST or None, instance=event)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("event", pk=pk)
    return form_page(request, form)


def form_page(request, form):
    status = 400 if form.errors else 200
    return render(request, "form.html", {"form": form}, status=status)


@require_POST
@sign_in_required
@transaction.atomic
def cancel_event(request, pk):
    event = get_own_event(request, pk)
    if not event.is_open:
        return event_page(request, event, "This event can no longer be changed.", 409)
    event.cancelled = True
    event.save()
    return redirect("event", pk=pk)


@require_POST
@sign_in_required
@transaction.atomic  # takes the write lock first, so the last place goes to one person
def sign_up(request, pk):
    event = get_object_or_404(Event, pk=pk)
    person = request.person
    if event.signups.filter(user_id=person.id).exists():
        return redirect("event", pk=pk)
    if not event.is_open:
        return event_page(request, event, "This event takes no more sign-ups.", 409)
    if event.places_left <= 0:
        return event_page(request, event, "Sorry, this event is full.", 409)
    event.signups.create(user_id=person.id, name=person.name)
    return redirect("event", pk=pk)


@require_POST
@sign_in_required
def withdraw(request, pk):
    event = get_object_or_404(Event, pk=pk)
    event.signups.filter(user_id=request.person.id).delete()
    return redirect("event", pk=pk)


@require_safe
@sign_in_required
def download_csv(request, pk):
    event = get_own_event(request, pk)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="event-{pk}-signups.csv"'
    response.write("\ufeff")  # tells Excel that the file is UTF-8
    # With every cell in quotes, a name cannot start a new cell.
    writer = csv.writer(response, quoting=csv.QUOTE_ALL)
    writer.writerow(["Name", "Signed up at (UTC)"])
    for signup in event.signups.order_by("created_at", "pk"):
        signed_up_at = signup.created_at.strftime("%Y-%m-%d %H:%M")
        writer.writerow([safe_cell(signup.name), signed_up_at])
    return response


def safe_cell(text):
    """Stop a spreadsheet from running a name such as "=1+1" as a formula."""
    if text.lstrip().startswith(tuple("=+-@＝＋－＠")):
        return "'" + text
    return text
