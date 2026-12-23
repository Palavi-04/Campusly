from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import User


class StyledFormMixin:
    """Adds Bootstrap classes to every widget."""

    def _style(self):
        for field in self.fields.values():
            widget = field.widget
            css = "form-select" if isinstance(widget, forms.Select) else "form-control"
            if isinstance(widget, (forms.RadioSelect, forms.CheckboxInput)):
                css = "form-check-input"
            widget.attrs["class"] = (widget.attrs.get("class", "") + " " + css).strip()


class LoginForm(StyledFormMixin, AuthenticationForm):
    username = forms.EmailField(label="Email address", widget=forms.EmailInput(attrs={"autofocus": True, "placeholder": "you@somaiya.edu"}))
    error_messages = {
        "invalid_login": "Invalid email or password. Please try again.",
        "inactive": "This account is inactive.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()


class RegisterForm(StyledFormMixin, forms.ModelForm):
    ROLE_CHOICES = [(User.Role.STUDENT, "Student"), (User.Role.LEADER, "Club Leader")]
    role = forms.ChoiceField(choices=ROLE_CHOICES)
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput, help_text="8 to 20 characters.")
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ["name", "email", "phone", "roll_no", "department", "role"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email

    def clean_password1(self):
        pw = self.cleaned_data["password1"]
        if not 8 <= len(pw) <= 20:
            raise forms.ValidationError("Password must be between 8 and 20 characters.")
        return pw

    def clean(self):
        data = super().clean()
        if data.get("password1") and data.get("password2") and data["password1"] != data["password2"]:
            self.add_error("password2", "The two passwords do not match.")
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class ProfileForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ["name", "phone", "roll_no", "department"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()
