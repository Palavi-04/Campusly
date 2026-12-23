import uuid
from datetime import datetime

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Event(models.Model):
    CATEGORIES = [(c, c) for c in ("Technical", "Cultural", "Sports", "Workshop", "Other")]

    title = models.CharField(max_length=120)
    description = models.TextField()
    venue = models.CharField(max_length=120)
    date = models.DateField()
    time = models.TimeField()
    category = models.CharField(max_length=20, choices=CATEGORIES, default="Other")
    club = models.ForeignKey("clubs.Club", null=True, blank=True, on_delete=models.SET_NULL, related_name="events")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="created_events")
    max_participants = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(1000)])
    registration_deadline = models.DateTimeField()
    image = models.ImageField(upload_to="events/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date", "time"]

    def __str__(self):
        return self.title

    @property
    def starts_at(self):
        return timezone.make_aware(datetime.combine(self.date, self.time))

    @property
    def active_registrations(self):
        return self.registrations.filter(status=Registration.Status.REGISTERED)

    @property
    def seats_left(self):
        return max(self.max_participants - self.active_registrations.count(), 0)

    @property
    def deadline_passed(self):
        return timezone.now() > self.registration_deadline

    @property
    def registration_open(self):
        """BR-4: closed after the deadline or when the participant limit is reached."""
        return not self.deadline_passed and self.seats_left > 0

    @property
    def closed_reason(self):
        if self.deadline_passed:
            return "The registration deadline has passed."
        if self.seats_left <= 0:
            return "All seats are taken."
        return ""

    @property
    def is_past(self):
        return self.date < timezone.localdate()


class Registration(models.Model):
    class Status(models.TextChoices):
        REGISTERED = "REGISTERED", "Registered"
        CANCELLED = "CANCELLED", "Cancelled"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="registrations")
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="registrations")
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)   # content of the QR code (BR-9)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.REGISTERED)
    registered_on = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ("user", "event")        # BR-3: one registration per student per event
        ordering = ["-registered_on"]

    def __str__(self):
        return f"{self.user.name} - {self.event.title}"

    @property
    def attended(self):
        return hasattr(self, "attendance")


class Attendance(models.Model):
    registration = models.OneToOneField(Registration, on_delete=models.CASCADE, related_name="attendance")   # SR-4: no duplicate attendance
    marked_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    marked_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Attendance: {self.registration}"


class Feedback(models.Model):
    attendance = models.OneToOneField(Attendance, on_delete=models.CASCADE, related_name="feedback")        # BR-10, one per event
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comments = models.TextField(blank=True)
    submitted_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.rating}/5 for {self.attendance.registration.event}"
