
from decimal import Decimal

from django import forms
from django.contrib.auth.forms import (
    UserCreationForm,
    PasswordChangeForm,
)
from django.contrib.auth.models import User
from django.core.validators import RegexValidator


# ------------------------------------------
# SHARED FORM SETTINGS
# ------------------------------------------

FORM_CONTROL_CLASS = "form-control"

ACCOUNT_NUMBER_VALIDATOR = RegexValidator(
    regex=r"\A[0-9]{10}\Z",
    message="Account number must contain exactly 10 digits."
)

MIN_TRANSACTION_AMOUNT = Decimal("0.01")
MAX_TRANSACTION_AMOUNT = Decimal("100000.00")


def form_control(widget):
    """
    Apply the project's standard CSS class to a widget.
    """
    widget.attrs.update({
        "class": FORM_CONTROL_CLASS
    })
    return widget


def validate_unique_email(email, exclude_user=None):
    """
    Prevent duplicate email addresses, ignoring letter case.
    """
    email = email.strip()

    if not email:
        return email

    existing_users = User.objects.filter(
        email__iexact=email
    )

    if exclude_user is not None:
        existing_users = existing_users.exclude(
            pk=exclude_user.pk
        )

    if existing_users.exists():
        raise forms.ValidationError(
            "An account with this email address already exists."
        )

    return email


# ------------------------------------------
# REGISTRATION
# ------------------------------------------

class RegistrationForm(UserCreationForm):

    email = forms.EmailField(
        required=True,
        label="Email Address",
        widget=form_control(forms.EmailInput(attrs={
            "placeholder": "Email address",
            "autocomplete": "email"
        }))
    )

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "password1",
            "password2"
        ]

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        return validate_unique_email(email)


# ------------------------------------------
# LOGIN
# ------------------------------------------

class LoginForm(forms.Form):

    username = forms.CharField(
        max_length=150,
        label="Username",
        widget=form_control(forms.TextInput(attrs={
            "autocomplete": "username"
        }))
    )

    password = forms.CharField(
        label="Password",
        strip=False,
        widget=form_control(forms.PasswordInput(attrs={
            "autocomplete": "current-password"
        }))
    )


# ------------------------------------------
# TRANSFER
# ------------------------------------------

class TransferForm(forms.Form):

    recipient_account = forms.CharField(
        max_length=10,
        min_length=10,
        label="Recipient Account Number",
        validators=[ACCOUNT_NUMBER_VALIDATOR],
        widget=form_control(forms.TextInput(attrs={
            "placeholder": "10-digit account number",
            "inputmode": "numeric",
            "autocomplete": "off"
        }))
    )

    amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=MIN_TRANSACTION_AMOUNT,
        max_value=MAX_TRANSACTION_AMOUNT,
        label="Transfer Amount",
        widget=form_control(forms.NumberInput(attrs={
            "placeholder": "0.00",
            "step": "0.01",
            "min": "0.01",
            "max": "100000.00"
        }))
    )

    description = forms.CharField(
        max_length=150,
        required=False,
        label="Description",
        widget=form_control(forms.TextInput(attrs={
            "placeholder": "Optional transfer description"
        }))
    )

    def clean_description(self):
        return self.cleaned_data["description"].strip()


# ------------------------------------------
# SIMULATED DEPOSITS
# ------------------------------------------

class DepositForm(forms.Form):

    amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=MIN_TRANSACTION_AMOUNT,
        max_value=MAX_TRANSACTION_AMOUNT,
        label="Simulated Deposit Amount",
        widget=form_control(forms.NumberInput(attrs={
            "placeholder": "0.00",
            "step": "0.01",
            "min": "0.01",
            "max": "100000.00"
        }))
    )

    description = forms.CharField(
        max_length=150,
        required=False,
        label="Description",
        widget=form_control(forms.TextInput(attrs={
            "placeholder": "Optional deposit description"
        }))
    )

    def clean_description(self):
        return self.cleaned_data["description"].strip()


# ------------------------------------------
# SIMULATED WITHDRAWALS
# ------------------------------------------

class WithdrawalForm(forms.Form):

    amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=MIN_TRANSACTION_AMOUNT,
        max_value=MAX_TRANSACTION_AMOUNT,
        label="Simulated Withdrawal Amount",
        widget=form_control(forms.NumberInput(attrs={
            "placeholder": "0.00",
            "step": "0.01",
            "min": "0.01",
            "max": "100000.00"
        }))
    )

    description = forms.CharField(
        max_length=150,
        required=False,
        label="Description",
        widget=form_control(forms.TextInput(attrs={
            "placeholder": "Optional withdrawal description"
        }))
    )

    def clean_description(self):
        return self.cleaned_data["description"].strip()


# ------------------------------------------
# PROFILE UPDATE
# ------------------------------------------

class ProfileUpdateForm(forms.ModelForm):

    class Meta:
        model = User

        fields = [
            "first_name",
            "last_name",
            "email"
        ]

        widgets = {
            "first_name": forms.TextInput(attrs={
                "class": FORM_CONTROL_CLASS,
                "placeholder": "First name",
                "autocomplete": "given-name"
            }),

            "last_name": forms.TextInput(attrs={
                "class": FORM_CONTROL_CLASS,
                "placeholder": "Last name",
                "autocomplete": "family-name"
            }),

            "email": forms.EmailInput(attrs={
                "class": FORM_CONTROL_CLASS,
                "placeholder": "Email address",
                "autocomplete": "email"
            }),
        }

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip()

        return validate_unique_email(
            email,
            exclude_user=self.instance
        )


# ------------------------------------------
# PASSWORD CHANGE
# ------------------------------------------

class SecurePasswordChangeForm(PasswordChangeForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["old_password"].label = "Current Password"
        self.fields["new_password1"].label = "New Password"
        self.fields["new_password2"].label = "Confirm New Password"

        self.fields["old_password"].widget.attrs.update({
            "class": FORM_CONTROL_CLASS,
            "autocomplete": "current-password"
        })

        self.fields["new_password1"].widget.attrs.update({
            "class": FORM_CONTROL_CLASS,
            "autocomplete": "new-password"
        })

        self.fields["new_password2"].widget.attrs.update({
            "class": FORM_CONTROL_CLASS,
            "autocomplete": "new-password"
        })
