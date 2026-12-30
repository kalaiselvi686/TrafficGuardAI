from django import forms
from .models import EmergencyRequest, Hospital


class EmergencyRequestForm(forms.ModelForm):
    hospital = forms.ModelChoiceField(
        queryset=Hospital.objects.all(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = EmergencyRequest
        fields = (
            "requester_name",
            "incident_type",
            "severity",
            "traffic_level",
            "origin_label",
            "origin_lat",
            "origin_lon",
            "hospital",
        )
        widgets = {
            "requester_name": forms.TextInput(attrs={"class": "form-control"}),
            "incident_type": forms.TextInput(attrs={"class": "form-control"}),
            "severity": forms.Select(attrs={"class": "form-select"}),
            "traffic_level": forms.Select(attrs={"class": "form-select"}),
            "origin_label": forms.TextInput(attrs={"class": "form-control"}),
            "origin_lat": forms.NumberInput(attrs={"class": "form-control", "step": "0.0001"}),
            "origin_lon": forms.NumberInput(attrs={"class": "form-control", "step": "0.0001"}),
        }

    def clean_origin_lat(self):
        val = self.cleaned_data["origin_lat"]
        if val < -90 or val > 90:
            raise forms.ValidationError("Latitude must be between -90 and 90.")
        return val

    def clean_origin_lon(self):
        val = self.cleaned_data["origin_lon"]
        if val < -180 or val > 180:
            raise forms.ValidationError("Longitude must be between -180 and 180.")
        return val
