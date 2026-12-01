
from decimal import Decimal
import secrets

from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


def generate_account_number():
    return str(secrets.randbelow(9000000000) + 1000000000)


class Account(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="account"
    )

    account_number = models.CharField(
        max_length=10,
        unique=True,
        default=generate_account_number
    )

    balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(balance__gte=Decimal("0.00")),
                name="account_balance_nonnegative"
            ),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.account_number}"


class Transaction(models.Model):

    TRANSACTION_TYPES = [
        ("transfer", "Transfer"),
        ("deposit", "Deposit"),
        ("withdrawal", "Withdrawal"),
    ]

    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPES,
        default="transfer"
    )

    sender = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="sent_transactions",
        null=True,
        blank=True
    )

    recipient = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="received_transactions",
        null=True,
        blank=True
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.01"))
        ]
    )

    description = models.CharField(
        max_length=150,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gte=Decimal("0.01")),
                name="transaction_amount_positive"
            ),

            models.CheckConstraint(
                condition=(
                    Q(
                        transaction_type="transfer",
                        sender__isnull=False,
                        recipient__isnull=False
                    )
                    |
                    Q(
                        transaction_type="deposit",
                        sender__isnull=True,
                        recipient__isnull=False
                    )
                    |
                    Q(
                        transaction_type="withdrawal",
                        sender__isnull=False,
                        recipient__isnull=True
                    )
                ),
                name="transaction_valid_parties"
            ),
        ]

    def __str__(self):
        return (
            f"{self.get_transaction_type_display()}: "
            f"{self.amount}"
        )
