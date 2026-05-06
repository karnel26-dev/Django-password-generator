"""
URL-маршруты приложения vault.

Здесь все ссылки приложения: корень, вход/выход, регистрация
и работа с учётными записями.
"""

from django.urls import path

from . import views

urlpatterns = [
    # Корень сайта: редирект на список (если вошёл) или на вход.
    path('', views.root_view, name='root'),

    # Аутентификация и регистрация — кастомные вью-функции.
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),

    # Список всех учётных записей текущего пользователя.
    path('accounts/', views.account_list_view, name='account_list'),

    # Добавление новой учётной записи.
    path('accounts/new/', views.account_create_view, name='account_create'),

    # Просмотр конкретной записи.
    path('accounts/<int:pk>/', views.account_detail_view, name='account_detail'),

    # Изменение учётной записи.
    path('accounts/<int:pk>/edit/', views.account_edit_view, name='account_edit'),

    # Удаление с подтверждением.
    path('accounts/<int:pk>/delete/', views.account_delete_view, name='account_delete'),
]
