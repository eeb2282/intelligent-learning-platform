from django import forms
from django.contrib.auth import authenticate

from . import ratelimit

from .models import AVATARS, LearnerProfile


class LearnerForm(forms.ModelForm):
    avatar = forms.ChoiceField(choices=[(a, a) for a in AVATARS], widget=forms.RadioSelect(attrs={"class": "avatar-pick"}))

    class Meta:
        model = LearnerProfile
        fields = ["display_name", "avatar", "age", "school_grade", "math_band", "reading_band", "arabic_level", "goals",
                  "show_harakat", "chess_coach", "board_theme"]
        widgets = {"goals": forms.Textarea(attrs={"rows": 2}),
                   "board_theme": forms.Select(choices=[("classic", "Classic"), ("ocean", "Ocean"), ("petra", "Petra rose"), ("forest", "Forest")])}
        labels = {"math_band": "Maths starting band", "reading_band": "Reading starting band",
                  "arabic_level": "Arabic starting level (1-6, one per school grade)", "show_harakat": "Show Arabic diacritics (harakat)",
                  "chess_coach": "Allow the chess coach in practice games (each game starts with it off; your child can switch it on)"}


class PasswordConfirmForm(forms.Form):
    """Parent re-authentication (unlock, export, delete). Failed attempts are throttled."""
    SCOPE = "reauth"
    password = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}), label="Parent password")

    def __init__(self, user, *args, request=None, **kwargs):
        self.user = user
        self.ip = ratelimit.client_ip(request) if request is not None else "unknown"
        super().__init__(*args, **kwargs)

    def clean_password(self):
        wait = ratelimit.retry_after(self.SCOPE, self.user.get_username(), self.ip)
        if wait:
            raise forms.ValidationError(ratelimit.lock_message(wait))
        pw = self.cleaned_data["password"]
        if not authenticate(username=self.user.get_username(), password=pw):
            ratelimit.record_failure(self.SCOPE, self.user.get_username(), self.ip)
            raise forms.ValidationError("That password is not correct.")
        ratelimit.record_success(self.SCOPE, self.user.get_username(), self.ip)
        return pw
