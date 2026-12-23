import datetime

from django import forms
from django.utils import timezone

from accounts.forms import StyledFormMixin
from clubs.models import Club

from .models import Event


class EventForm(StyledFormMixin, forms.ModelForm):
    registration_deadline = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        input_formats=["%Y-%m-%dT%H:%M"])

    class Meta:
        model = Event
        fields = ["title", "description", "venue", "date", "time", "category", "club",
                  "max_participants", "registration_deadline", "image"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "time": forms.TimeInput(attrs={"type": "time"}),
            "description": forms.Textarea(attrs={"rows": 4}),
        }
        labels = {"max_participants": "Participant limit", "club": "Organising club (optional)"}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        clubs = Club.objects.filter(status=Club.Status.APPROVED)
        if user is not None and user.is_leader:
            clubs = clubs.filter(leader=user)
        self.fields["club"].queryset = clubs
        self.fields["club"].required = False
        self._style()

    def clean(self):
        data = super().clean()
        date, time, deadline = data.get("date"), data.get("time"), data.get("registration_deadline")
        if date and not self.instance.pk and date < timezone.localdate():
            self.add_error("date", "The event date cannot be in the past.")
        if date and time and deadline:
            start = timezone.make_aware(datetime.datetime.combine(date, time))
            if deadline > start:
                self.add_error("registration_deadline", "The deadline must be before the event starts.")
        return data


class FeedbackForm(StyledFormMixin, forms.Form):
    rating = forms.TypedChoiceField(choices=[(i, f"{i}") for i in range(1, 6)], coerce=int, widget=forms.RadioSelect)
    comments = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 4}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()
