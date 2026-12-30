from django.contrib import admin
from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "city", "phone", "badge_id", "updated_at")
    list_filter = ("role", "city")
    search_fields = ("user__username", "user__email", "phone", "badge_id")
