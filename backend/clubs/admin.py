from django.contrib import admin

from .models import Announcement, Club, Membership

admin.site.register(Announcement)


@admin.register(Club)
class ClubAdmin(admin.ModelAdmin):
    list_display = ("name", "leader", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("name",)


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "club", "status", "requested_on")
    list_filter = ("status", "club")
