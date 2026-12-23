from django.contrib import admin

from .models import Attendance, Event, Feedback, Registration


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "date", "venue", "category", "club", "max_participants")
    list_filter = ("category", "date")
    search_fields = ("title", "venue")


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ("user", "event", "status", "registered_on")
    list_filter = ("status", "event")


admin.site.register(Attendance)
admin.site.register(Feedback)
