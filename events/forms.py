from datetime import timedelta

from django import forms
from django.utils import timezone

from .models import Event


class EventForm(forms.ModelForm):
    starts_at = forms.DateTimeField(
        label="Date and time (UTC)",
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
        ),
    )
    capacity = forms.IntegerField(label="Number of places", min_value=1, max_value=500)

    class Meta:
        model = Event
        fields = ["title", "description", "place", "starts_at", "capacity"]
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}

    def clean_starts_at(self):
        starts_at = self.cleaned_data["starts_at"]
        now = timezone.now()
        if starts_at <= now:
            raise forms.ValidationError("Choose a time in the future.")
        if starts_at > now + timedelta(days=3650):
            raise forms.ValidationError("Choose a time in the next 10 years.")
        return starts_at

    def clean_capacity(self):
        capacity = self.cleaned_data["capacity"]
        if self.instance.pk and capacity < self.instance.taken:
            raise forms.ValidationError(
                f"{self.instance.taken} people have signed up already."
            )
        return capacity
