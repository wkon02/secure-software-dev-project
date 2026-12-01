
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Account, Transaction


class SecureBankSecurityTests(TestCase):

    def setUp(self):
        # Create two separate customers.
        self.user1 = User.objects.create_user(
            username="customer1",
            email="customer1@example.com",
            password="SecureTestPassword123!"
        )

        self.user2 = User.objects.create_user(
            username="customer2",
            email="customer2@example.com",
            password="SecureTestPassword123!"
        )

        # Create their accounts.
        self.account1 = Account.objects.create(
            user=self.user1,
            account_number="1111111111",
            balance=Decimal("100.00")
        )

        self.account2 = Account.objects.create(
            user=self.user2,
            account_number="2222222222",
            balance=Decimal("50.00")
        )

    def test_new_account_starts_with_zero_balance(self):
        user = User.objects.create_user(
            username="newcustomer",
            password="SecureTestPassword123!"
        )

        account = Account.objects.create(user=user)

        self.assertEqual(account.balance, Decimal("0.00"))

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_customer_sees_only_their_transactions(self):
        Transaction.objects.create(
            transaction_type="transfer",
            sender=self.account1,
            recipient=self.account2,
            amount=Decimal("10.00"),
            description="Customer one's transaction"
        )

        Transaction.objects.create(
            transaction_type="deposit",
            recipient=self.account2,
            amount=Decimal("20.00"),
            description="Customer two private transaction"
        )

        self.client.force_login(self.user1)

        response = self.client.get(reverse("transactions"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Customer one&#x27;s transaction"
        )
        self.assertNotContains(
            response,
            "Customer two private transaction"
        )

    def test_successful_transfer(self):
        self.client.force_login(self.user1)

        response = self.client.post(
            reverse("transfer"),
            {
                "recipient_account": self.account2.account_number,
                "amount": "25.00",
                "description": "Test transfer"
            }
        )

        self.assertEqual(response.status_code, 302)

        self.account1.refresh_from_db()
        self.account2.refresh_from_db()

        self.assertEqual(self.account1.balance, Decimal("75.00"))
        self.assertEqual(self.account2.balance, Decimal("75.00"))

        self.assertTrue(
            Transaction.objects.filter(
                transaction_type="transfer",
                sender=self.account1,
                recipient=self.account2,
                amount=Decimal("25.00")
            ).exists()
        )

    def test_transfer_with_insufficient_funds_is_rejected(self):
        self.client.force_login(self.user1)

        response = self.client.post(
            reverse("transfer"),
            {
                "recipient_account": self.account2.account_number,
                "amount": "150.00",
                "description": "Excessive transfer"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.account1.refresh_from_db()
        self.account2.refresh_from_db()

        self.assertEqual(self.account1.balance, Decimal("100.00"))
        self.assertEqual(self.account2.balance, Decimal("50.00"))

        self.assertFalse(
            Transaction.objects.filter(
                description="Excessive transfer"
            ).exists()
        )

    def test_self_transfer_is_rejected(self):
        self.client.force_login(self.user1)

        response = self.client.post(
            reverse("transfer"),
            {
                "recipient_account": self.account1.account_number,
                "amount": "10.00",
                "description": "Self transfer"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.account1.refresh_from_db()

        self.assertEqual(self.account1.balance, Decimal("100.00"))

        self.assertFalse(
            Transaction.objects.filter(
                description="Self transfer"
            ).exists()
        )

    def test_successful_simulated_deposit(self):
        self.client.force_login(self.user1)

        response = self.client.post(
            reverse("deposit"),
            {
                "amount": "50.00",
                "description": "Test simulated deposit"
            }
        )

        self.assertEqual(response.status_code, 302)

        self.account1.refresh_from_db()

        self.assertEqual(self.account1.balance, Decimal("150.00"))

        self.assertTrue(
            Transaction.objects.filter(
                transaction_type="deposit",
                recipient=self.account1,
                amount=Decimal("50.00")
            ).exists()
        )

    def test_successful_withdrawal(self):
        self.client.force_login(self.user1)

        response = self.client.post(
            reverse("withdraw"),
            {
                "amount": "30.00",
                "description": "Test withdrawal"
            }
        )

        self.assertEqual(response.status_code, 302)

        self.account1.refresh_from_db()

        self.assertEqual(self.account1.balance, Decimal("70.00"))

        self.assertTrue(
            Transaction.objects.filter(
                transaction_type="withdrawal",
                sender=self.account1,
                amount=Decimal("30.00")
            ).exists()
        )

    def test_withdrawal_cannot_exceed_balance(self):
        self.client.force_login(self.user1)

        response = self.client.post(
            reverse("withdraw"),
            {
                "amount": "150.00",
                "description": "Excessive withdrawal"
            }
        )

        self.assertEqual(response.status_code, 302)

        self.account1.refresh_from_db()

        self.assertEqual(self.account1.balance, Decimal("100.00"))

        self.assertFalse(
            Transaction.objects.filter(
                description="Excessive withdrawal"
            ).exists()
        )

    def test_deposit_requires_post_request(self):
        self.client.force_login(self.user1)

        response = self.client.get(reverse("deposit"))

        self.assertEqual(response.status_code, 405)

    def test_withdrawal_requires_post_request(self):
        self.client.force_login(self.user1)

        response = self.client.get(reverse("withdraw"))

        self.assertEqual(response.status_code, 405)
