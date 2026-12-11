from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import UserProfile

User = get_user_model()


class RegisterForm(UserCreationForm):
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "you@example.com"}),
    )

    class Meta:
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")


class UserProfileForm(forms.ModelForm):
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "you@example.com"}),
    )

    class Meta:
        model = UserProfile
        fields = ("target_wake", "chronotype", "ideal_sleep", "email_alerts")
        widgets = {
            "target_wake": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
            "chronotype": forms.Select(attrs={"class": "form-select"}),
            "ideal_sleep": forms.NumberInput(
                attrs={"step": "0.25", "min": "1", "max": "16", "class": "form-control"}
            ),
            "email_alerts": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user_id:
            self.fields["email"].initial = self.instance.user.email

    def save(self, commit=True):
        profile = super().save(commit=commit)
        if commit and profile.user_id:
            profile.user.email = self.cleaned_data.get("email", "")
            profile.user.save(update_fields=["email"])
        return profile
