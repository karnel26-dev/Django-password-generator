"""
Формы приложения vault.

Здесь две формы:
1) RegisterForm — форма регистрации нового пользователя
   (наследник стандартной UserCreationForm Django).
2) AccountForm — форма для создания и редактирования учётной записи
   (ModelForm на основе модели Account).
"""

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Account


# ----------------------------- Форма регистрации -----------------------------

class RegisterForm(UserCreationForm):
    """Форма регистрации.

    Наследуемся от UserCreationForm, чтобы получить готовую логику:
    проверку совпадения паролей, валидаторы и хеширование пароля
    при сохранении пользователя.
    """

    class Meta:
        # Используем стандартную модель пользователя.
        model = User
        # Поля формы: достаточно одного логина — пароли UserCreationForm добавит сам.
        fields = ('username',)


# ----------------------- Форма учётной записи (ModelForm) -----------------------

class AccountForm(forms.ModelForm):
    """Форма для создания/редактирования учётной записи.

    Поля created_at и password_changed_at в форме не редактируются:
    они проставляются автоматически в модели/вью.
    """

    class Meta:
        model = Account
        # Перечисляем только те поля, которые пользователь заполняет вручную.
        fields = ('site', 'login', 'password')
        widgets = {
            # Текстовое поле под пароль: показываем как обычный input,
            # чтобы было видно при заполнении (это учебный проект).
            'password': forms.TextInput(attrs={'autocomplete': 'off'}),
        }
