from django import forms
from django.contrib.auth import authenticate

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
                  "chess_coach": "Chess coach on during practice games"}


class PasswordConfirmForm(forms.Form):
    password = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}), label="Parent password")

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_password(self):
        pw = self.cleaned_data["password"]
        if not authenticate(username=self.user.get_username(), password=pw):
            raise forms.ValidationError("That password is not correct.")
        return pw
