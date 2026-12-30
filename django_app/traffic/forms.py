from pathlib import Path
from django import forms
from django.conf import settings
from .models import TrafficRecord

ALLOWED_VEHICLE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".mp4", ".avi", ".mov", ".mkv", ".webm"}
ALLOWED_IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


class TrafficPredictionForm(forms.Form):
    DAY_CHOICES = [("Weekday", "Weekday"), ("Weekend", "Weekend")]
    WEATHER_CHOICES = [("Clear", "Clear"), ("Rain", "Rain"), ("Fog", "Fog"), ("Storm", "Storm")]
    JUNCTION_CHOICES = [
        ("Highway", "Highway"),
        ("Arterial", "Arterial"),
        ("Downtown", "Downtown"),
        ("Residential", "Residential"),
    ]

    hour = forms.IntegerField(min_value=0, max_value=23, initial=18, widget=forms.NumberInput(attrs={"class": "form-control"}))
    day_type = forms.ChoiceField(choices=DAY_CHOICES, widget=forms.Select(attrs={"class": "form-select"}))
    weather = forms.ChoiceField(choices=WEATHER_CHOICES, widget=forms.Select(attrs={"class": "form-select"}))
    junction_type = forms.ChoiceField(choices=JUNCTION_CHOICES, widget=forms.Select(attrs={"class": "form-select"}))
    vehicle_count = forms.IntegerField(min_value=0, max_value=500, initial=95, widget=forms.NumberInput(attrs={"class": "form-control"}))
    avg_speed_kmh = forms.FloatField(min_value=1, max_value=160, initial=28.0, widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.5"}))
    temperature_c = forms.FloatField(min_value=-20, max_value=60, initial=27.0, widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.5"}))
    visibility_km = forms.FloatField(min_value=0.1, max_value=30, initial=7.5, widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.1"}))
    signal_green_sec = forms.IntegerField(min_value=10, max_value=180, initial=45, widget=forms.NumberInput(attrs={"class": "form-control"}))
    road_incident = forms.BooleanField(required=False, widget=forms.CheckboxInput(attrs={"class": "form-check-input"}))
    public_event = forms.BooleanField(required=False, widget=forms.CheckboxInput(attrs={"class": "form-check-input"}))


class VehicleDetectionForm(forms.Form):
    location_label = forms.CharField(
        max_length=120,
        initial="MG Road Junction Cam-01",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    media_file = forms.FileField(
        widget=forms.ClearableFileInput(attrs={"class": "form-control", "accept": "video/*,image/*"})
    )

    def clean_media_file(self):
        f = self.cleaned_data["media_file"]
        ext = Path(f.name).suffix.lower()
        if ext not in ALLOWED_VEHICLE_EXT:
            raise forms.ValidationError(
                f"Unsupported file format '{ext}'. Upload MP4/AVI/MOV/MKV/WEBM video or JPG/PNG/WEBP image."
            )
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if f.size > max_bytes:
            raise forms.ValidationError(
                f"File size exceeds maximum limit of {settings.MAX_UPLOAD_SIZE_MB} MB."
            )
        return f


class RoadDamageForm(forms.Form):
    location_name = forms.CharField(
        max_length=140,
        initial="Outer Ring Road Sector 4",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    latitude = forms.FloatField(
        min_value=-90, max_value=90, initial=12.9716,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.0001"}),
    )
    longitude = forms.FloatField(
        min_value=-180, max_value=180, initial=77.5946,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.0001"}),
    )
    road_image = forms.ImageField(
        widget=forms.ClearableFileInput(attrs={"class": "form-control", "accept": "image/*"})
    )

    def clean_road_image(self):
        f = self.cleaned_data["road_image"]
        ext = Path(f.name).suffix.lower()
        if ext not in ALLOWED_IMAGE_EXT:
            raise forms.ValidationError(
                f"Unsupported image format '{ext}'. Upload JPG, PNG, WEBP, or BMP."
            )
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if f.size > max_bytes:
            raise forms.ValidationError(
                f"Image exceeds maximum limit of {settings.MAX_UPLOAD_SIZE_MB} MB."
            )
        return f


class SignalRecommendationForm(forms.Form):
    WEATHER_CHOICES = [("Clear", "Clear"), ("Rain", "Rain"), ("Fog", "Fog"), ("Storm", "Storm")]
    TIME_CHOICES = [("Day", "Normal Day"), ("Peak", "Peak Rush Hour"), ("Night", "Night")]
    DIR_CHOICES = [("", "None"), ("North", "North"), ("South", "South"), ("East", "East"), ("West", "West")]

    junction_name = forms.CharField(
        max_length=120, initial="Silk Board Junction",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    north_count = forms.IntegerField(min_value=0, max_value=400, initial=48, widget=forms.NumberInput(attrs={"class": "form-control"}))
    south_count = forms.IntegerField(min_value=0, max_value=400, initial=32, widget=forms.NumberInput(attrs={"class": "form-control"}))
    east_count = forms.IntegerField(min_value=0, max_value=400, initial=62, widget=forms.NumberInput(attrs={"class": "form-control"}))
    west_count = forms.IntegerField(min_value=0, max_value=400, initial=18, widget=forms.NumberInput(attrs={"class": "form-control"}))
    weather = forms.ChoiceField(choices=WEATHER_CHOICES, widget=forms.Select(attrs={"class": "form-select"}))
    time_of_day = forms.ChoiceField(choices=TIME_CHOICES, widget=forms.Select(attrs={"class": "form-select"}))
    emergency_active = forms.BooleanField(required=False, widget=forms.CheckboxInput(attrs={"class": "form-check-input"}))
    emergency_direction = forms.ChoiceField(required=False, choices=DIR_CHOICES, widget=forms.Select(attrs={"class": "form-select"}))

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("emergency_active") and not cleaned.get("emergency_direction"):
            self.add_error("emergency_direction", "Select the direction of the approaching emergency vehicle.")
        return cleaned


class TrafficRecordForm(forms.ModelForm):
    class Meta:
        model = TrafficRecord
        fields = (
            "location_name", "junction_type", "latitude", "longitude",
            "vehicle_count", "avg_speed_kmh", "congestion_level", "weather", "notes",
        )
        widgets = {
            "location_name": forms.TextInput(attrs={"class": "form-control"}),
            "junction_type": forms.Select(attrs={"class": "form-select"}),
            "latitude": forms.NumberInput(attrs={"class": "form-control", "step": "0.0001"}),
            "longitude": forms.NumberInput(attrs={"class": "form-control", "step": "0.0001"}),
            "vehicle_count": forms.NumberInput(attrs={"class": "form-control"}),
            "avg_speed_kmh": forms.NumberInput(attrs={"class": "form-control", "step": "0.5"}),
            "congestion_level": forms.Select(attrs={"class": "form-select"}),
            "weather": forms.TextInput(attrs={"class": "form-control"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }
