"""
Корневой URL-конфиг проекта passgen.

Здесь подключаем:
- админку Django;
- все маршруты приложения vault (вход, выход, регистрация,
  список/добавление/редактирование/удаление учётных записей).
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    # Админка Django (для отладки можно зайти под суперпользователем).
    path('admin/', admin.site.urls),

    # Все остальные страницы — в приложении vault.
    path('', include('vault.urls')),
]
