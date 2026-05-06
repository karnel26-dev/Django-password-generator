"""
Регистрация моделей приложения vault в админке Django.
Это удобно для отладки: можно зайти в /admin/ и посмотреть данные.
"""

from django.contrib import admin

from .models import Account


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    # Колонки списка в админке.
    list_display = ('site', 'login', 'owner', 'created_at', 'password_changed_at')
    # Поиск по сайту и логину.
    search_fields = ('site', 'login')
    # Фильтр по владельцу.
    list_filter = ('owner',)
