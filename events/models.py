from django.db import models
from django.utils import timezone


class EventManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().annotate(taken=models.Count("signups"))


class Event(models.Model):
    owner_id = models.CharField(max_length=255)
    title = models.CharField(max_length=100)
    description = models.TextField(max_length=2000)
    place = models.CharField(max_length=200)
    starts_at = models.DateTimeField(db_index=True)
    capacity = models.PositiveSmallIntegerField()
    cancelled = models.BooleanField(default=False)

    objects = EventManager()  # adds .taken, the number of people signed up

    @property
    def started(self):
        return self.starts_at <= timezone.now()

    @property
    def is_open(self):
        return not self.cancelled and not self.started

    @property
    def places_left(self):
        return self.capacity - self.taken


class Signup(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="signups")
    user_id = models.CharField(max_length=255)
    name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "user_id"], name="one_signup_per_person"
            )
        ]
