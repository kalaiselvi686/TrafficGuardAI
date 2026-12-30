from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import UserProfile

User = get_user_model()


@receiver(post_save, sender=User)
def create_or_ensure_profile(sender, instance, created, **kwargs):
    if created:
        default_role = "admin" if instance.is_superuser else "citizen"
        UserProfile.objects.create(user=instance, role=default_role)
    else:
        UserProfile.objects.get_or_create(user=instance)
