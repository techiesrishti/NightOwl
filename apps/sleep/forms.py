from django import forms

from .models import SleepLog


class SleepLogForm(forms.ModelForm):
    class Meta:
        model = SleepLog
        fields = ("log_date", "bedtime", "wake_time", "quality", "mood", "notes")
        widgets = {
            "log_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "bedtime": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
            "wake_time": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
            "quality": forms.NumberInput(
                attrs={"min": 1, "max": 5, "class": "form-control"}
            ),
            "mood": forms.NumberInput(
                attrs={"min": 1, "max": 5, "class": "form-control"}
            ),
            "notes": forms.Textarea(
                attrs={"rows": 3, "class": "form-control", "placeholder": "Optional sleep notes..."}
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_log_date(self):
        log_date = self.cleaned_data["log_date"]
        if self.user is not None:
            qs = SleepLog.objects.filter(user=self.user, log_date=log_date)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError("You already have a sleep log for this date.")
        return log_date
