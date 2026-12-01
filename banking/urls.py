
from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),

    path('register/', views.register_view, name='register'),

    path('login/', views.login_view, name='login'),

    path('logout/', views.logout_view, name='logout'),

    path('transfer/', views.transfer_view, name='transfer'),

    path('transactions/', views.transactions_view, name='transactions'),

    path('profile/', views.profile_view, name='profile'),

    path('profile/edit/', views.edit_profile_view, name='edit_profile'),

    path('deposit/', views.deposit_view, name='deposit'),

    path('withdraw/', views.withdrawal_view, name='withdraw'),

    path(
    'profile/change-password/',
    views.change_password_view,
    name='change_password'
),
]
