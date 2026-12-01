
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import (
    authenticate,
    login,
    logout,
    update_session_auth_hash,
)
from django.contrib.auth.decorators import login_required
from django.db import OperationalError, transaction
from django.db.models import F, Q
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import (
    RegistrationForm,
    LoginForm,
    TransferForm,
    DepositForm,
    WithdrawalForm,
    ProfileUpdateForm,
    SecurePasswordChangeForm,
)
from .models import Account, Transaction


# ------------------------------------------
# DATABASE ERROR HANDLING
# ------------------------------------------

def _is_database_busy(error):
    """
    Detect temporary SQLite database locking errors.
    """
    error_message = str(error).lower()
    return "locked" in error_message or "busy" in error_message


# ------------------------------------------
# PROFILE
# ------------------------------------------

@login_required
def profile_view(request):
    account, created = Account.objects.get_or_create(
        user=request.user
    )

    return render(request, "banking/profile.html", {
        "account": account
    })


@login_required
def edit_profile_view(request):
    if request.method == "POST":
        form = ProfileUpdateForm(
            request.POST,
            instance=request.user
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Your profile has been updated successfully."
            )

            return redirect("profile")

    else:
        form = ProfileUpdateForm(instance=request.user)

    return render(request, "banking/edit_profile.html", {
        "form": form
    })


# ------------------------------------------
# REGISTRATION
# ------------------------------------------

def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegistrationForm(request.POST)

        if form.is_valid():
            try:
                with transaction.atomic():
                    user = form.save()
                    Account.objects.create(user=user)

                login(request, user, backend="django.contrib.auth.backends.ModelBackend")

                messages.success(
                    request,
                    "Registration successful."
                )

                return redirect("dashboard")

            except OperationalError as error:
                if not _is_database_busy(error):
                    raise

                messages.error(
                    request,
                    "The database is temporarily busy. Please try again."
                )

    else:
        form = RegistrationForm()

    return render(request, "banking/register.html", {
        "form": form
    })


# ------------------------------------------
# LOGIN
# ------------------------------------------

def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = LoginForm(request.POST)

        if form.is_valid():
            username = form.cleaned_data["username"]
            password = form.cleaned_data["password"]

            user = authenticate(
                request,
                username=username,
                password=password
            )

            if user is not None:
                try:
                    Account.objects.get_or_create(user=user)

                    login(request, user)

                    messages.success(
                        request,
                        "Login successful. Welcome to SecureBank!"
                    )

                    return redirect("dashboard")

                except OperationalError as error:
                    if not _is_database_busy(error):
                        raise

                    messages.error(
                        request,
                        "The database is temporarily busy. Please try again."
                    )

            else:
                messages.error(
                    request,
                    "Incorrect username or password."
                )

    else:
        form = LoginForm()

    return render(request, "banking/login.html", {
        "form": form
    })


# ------------------------------------------
# DASHBOARD
# ------------------------------------------

@login_required
def dashboard_view(request):
    account, created = Account.objects.get_or_create(
        user=request.user
    )

    transactions = Transaction.objects.filter(
        Q(sender=account) | Q(recipient=account)
    ).select_related(
        "sender__user",
        "recipient__user"
    )[:5]

    return render(request, "banking/dashboard.html", {
        "account": account,
        "transactions": transactions,
    })


# ------------------------------------------
# MONEY TRANSFERS
# ------------------------------------------

@login_required
def transfer_view(request):
    if request.method == "POST":
        form = TransferForm(request.POST)

        if form.is_valid():
            recipient_number = form.cleaned_data[
                "recipient_account"
            ]

            amount = form.cleaned_data["amount"]
            description = form.cleaned_data["description"]

            try:
                if amount <= Decimal("0.00"):
                    raise ValueError("Invalid transfer amount.")

                with transaction.atomic():
                    sender = Account.objects.get(
                        user=request.user
                    )

                    recipient = Account.objects.get(
                        account_number=recipient_number
                    )

                    if sender.pk == recipient.pk:
                        raise ValueError(
                            "You cannot transfer to yourself."
                        )

                    # Atomically subtract money only if sufficient
                    # funds are still available in the database.
                    updated_sender = Account.objects.filter(
                        pk=sender.pk,
                        balance__gte=amount
                    ).update(
                        balance=F("balance") - amount
                    )

                    if updated_sender != 1:
                        raise ValueError("Insufficient funds.")

                    # Add the amount to the recipient using a
                    # database-side expression.
                    updated_recipient = Account.objects.filter(
                        pk=recipient.pk
                    ).update(
                        balance=F("balance") + amount
                    )

                    if updated_recipient != 1:
                        raise Account.DoesNotExist

                    Transaction.objects.create(
                        transaction_type="transfer",
                        sender=sender,
                        recipient=recipient,
                        amount=amount,
                        description=description
                    )

                messages.success(
                    request,
                    "Transfer completed successfully."
                )

                return redirect("transactions")

            except Account.DoesNotExist:
                form.add_error(
                    None,
                    "Recipient or sender account not found."
                )

            except ValueError as error:
                form.add_error(None, str(error))

            except OperationalError as error:
                if not _is_database_busy(error):
                    raise

                form.add_error(
                    None,
                    "The database is temporarily busy. "
                    "Please try submitting the transfer again."
                )

    else:
        form = TransferForm()

    return render(request, "banking/transfer.html", {
        "form": form
    })


# ------------------------------------------
# TRANSACTION HISTORY
# ------------------------------------------

@login_required
def transactions_view(request):
    account, created = Account.objects.get_or_create(
        user=request.user
    )

    transactions = Transaction.objects.filter(
        Q(sender=account) | Q(recipient=account)
    ).select_related(
        "sender__user",
        "recipient__user"
    )

    return render(request, "banking/transactions.html", {
        "transactions": transactions,
        "account": account,
    })


# ------------------------------------------
# SIMULATED DEPOSITS
# ------------------------------------------

@login_required
@require_POST
def deposit_view(request):
    form = DepositForm(request.POST)

    if form.is_valid():
        amount = form.cleaned_data["amount"]
        description = form.cleaned_data["description"]

        try:
            if amount <= Decimal("0.00"):
                raise ValueError("Invalid deposit amount.")

            with transaction.atomic():
                account = Account.objects.get(
                    user=request.user
                )

                updated = Account.objects.filter(
                    pk=account.pk
                ).update(
                    balance=F("balance") + amount
                )

                if updated != 1:
                    raise Account.DoesNotExist

                Transaction.objects.create(
                    transaction_type="deposit",
                    sender=None,
                    recipient=account,
                    amount=amount,
                    description=description or "Simulated deposit"
                )

            messages.success(
                request,
                "Simulated deposit recorded successfully."
            )

        except Account.DoesNotExist:
            messages.error(
                request,
                "Banking account not found."
            )

        except ValueError as error:
            messages.error(request, str(error))

        except OperationalError as error:
            if not _is_database_busy(error):
                raise

            messages.error(
                request,
                "The database is temporarily busy. Please try again."
            )

    else:
        messages.error(
            request,
            "Please enter a valid deposit amount."
        )

    return redirect("dashboard")


# ------------------------------------------
# SIMULATED WITHDRAWALS
# ------------------------------------------

@login_required
@require_POST
def withdrawal_view(request):
    form = WithdrawalForm(request.POST)

    if form.is_valid():
        amount = form.cleaned_data["amount"]
        description = form.cleaned_data["description"]

        try:
            if amount <= Decimal("0.00"):
                raise ValueError("Invalid withdrawal amount.")

            with transaction.atomic():
                account = Account.objects.get(
                    user=request.user
                )

                # The balance check and subtraction happen
                # together in the database.
                updated = Account.objects.filter(
                    pk=account.pk,
                    balance__gte=amount
                ).update(
                    balance=F("balance") - amount
                )

                if updated != 1:
                    raise ValueError("Insufficient funds.")

                Transaction.objects.create(
                    transaction_type="withdrawal",
                    sender=account,
                    recipient=None,
                    amount=amount,
                    description=description or "Simulated withdrawal"
                )

            messages.success(
                request,
                "Simulated withdrawal recorded successfully."
            )

        except Account.DoesNotExist:
            messages.error(
                request,
                "Banking account not found."
            )

        except ValueError as error:
            messages.error(request, str(error))

        except OperationalError as error:
            if not _is_database_busy(error):
                raise

            messages.error(
                request,
                "The database is temporarily busy. Please try again."
            )

    else:
        messages.error(
            request,
            "Please enter a valid withdrawal amount."
        )

    return redirect("dashboard")


# ------------------------------------------
# LOGOUT
# ------------------------------------------

@login_required
@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")


# ------------------------------------------
# CHANGE PASSWORD
# ------------------------------------------

@login_required
def change_password_view(request):
    if request.method == "POST":
        form = SecurePasswordChangeForm(
            user=request.user,
            data=request.POST
        )

        if form.is_valid():
            user = form.save()

            update_session_auth_hash(
                request,
                user
            )

            messages.success(
                request,
                "Your password has been changed successfully."
            )

            return redirect("profile")

    else:
        form = SecurePasswordChangeForm(
            user=request.user
        )

    return render(request, "banking/change_password.html", {
        "form": form
    })
