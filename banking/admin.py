
from django.contrib import admin
from .models import Account, Transaction


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "account_number",
        "balance",
        "created_at",
    )

    search_fields = (
        "user__username",
        "account_number",
    )

    readonly_fields = (
        "user",
        "account_number",
        "balance",
        "created_at",
    )

    list_select_related = ("user",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "transaction_type",
        "sender",
        "recipient",
        "amount",
        "created_at",
    )

    list_filter = (
        "transaction_type",
        "created_at",
    )

    search_fields = (
        "sender__user__username",
        "recipient__user__username",
        "description",
    )

    readonly_fields = (
        "transaction_type",
        "sender",
        "recipient",
        "amount",
        "description",
        "created_at",
    )

    list_select_related = (
        "sender__user",
        "recipient__user",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
