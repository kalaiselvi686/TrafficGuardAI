import re
from django import forms


class ReserveSlotForm(forms.Form):
    vehicle_number = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g., KA-01-AB-1234"}),
    )
    expected_hours = forms.IntegerField(
        min_value=1,
        max_value=72,
        initial=2,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )

    def clean_vehicle_number(self):
        val = self.cleaned_data["vehicle_number"].strip().upper()
        if not re.match(r"^[A-Z0-9\-\s]{4,20}$", val):
            raise forms.ValidationError("Enter a valid vehicle registration number (letters, digits, hyphens).")
        return val
