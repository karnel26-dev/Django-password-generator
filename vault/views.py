"""
Представления (views) приложения vault.

Все вью написаны как обычные функции — так проще читать и комментировать.
Доступ к "пользовательским" страницам закрыт декоратором @login_required:
неавторизованного гостя редиректит на страницу входа (LOGIN_URL в settings.py).
"""

import secrets
import string

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import AccountForm, RegisterForm
from .models import Account


# ----------------------------- Генератор паролей -----------------------------

def generate_password(length: int = 16,
                      use_digits: bool = True,
                      use_special: bool = True) -> str:
    """Возвращает случайный пароль с учётом параметров сложности.

    Параметры:
    - length: длина пароля (количество символов).
    - use_digits: включать ли цифры (0–9).
    - use_special: включать ли спецсимволы.

    Буквы (a-z, A-Z) всегда включены, иначе при выключенных цифрах и
    спецсимволах алфавит был бы пустым. Используем secrets — он
    криптографически безопаснее random.
    """
    # Базовый алфавит — буквы в обоих регистрах.
    alphabet = string.ascii_letters
    if use_digits:
        alphabet += string.digits
    if use_special:
        alphabet += "!@#$%^&*()-_=+"

    # Собираем строку из length случайных символов выбранного алфавита.
    return ''.join(secrets.choice(alphabet) for _ in range(length))


# ------------------------------ Корень сайта ------------------------------

def root_view(request):
    """Перенаправление с корня сайта.

    Если пользователь уже вошёл — отправляем на список учётных записей,
    иначе — на страницу входа.
    """
    if request.user.is_authenticated:
        return redirect('account_list')
    return redirect('login')


# ------------------------------ Вход ------------------------------

def login_view(request):
    """Кастомная страница аутентификации (без LoginView).

    GET  — показываем форму с полями "логин" и "пароль".
    POST — пробуем аутентифицировать; при успехе входим в систему
           и редиректим на список учётных записей.
    """
    # Уже авторизованных пользователей сразу отправляем на их страницу.
    if request.user.is_authenticated:
        return redirect('account_list')

    error = None  # текст ошибки, который покажем в шаблоне (если будет)

    if request.method == 'POST':
        # Считываем введённые значения из формы.
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        # authenticate() проверяет логин/пароль и возвращает User или None.
        user = authenticate(request, username=username, password=password)
        if user is not None:
            # login() сохраняет пользователя в сессии — он "вошёл".
            login(request, user)
            return redirect('account_list')

        # Если сюда дошли — пара логин/пароль не подошла.
        error = 'Неверный логин или пароль.'

    # Для GET и для POST с ошибкой возвращаем ту же страницу.
    return render(request, 'vault/login.html', {'error': error})


# ------------------------------ Выход ------------------------------

@require_http_methods(['POST'])
def logout_view(request):
    """Выход из системы.

    Принимаем только POST — это защищает от случайного выхода
    по обычной ссылке (CSRF-токен в форме на base.html).
    """
    logout(request)
    return redirect('login')


# ------------------------------ Регистрация ------------------------------

def register_view(request):
    """Страница регистрации нового пользователя.

    GET  — показываем пустую форму.
    POST — валидируем форму, создаём пользователя, сразу логиним его
           и отправляем на список учётных записей.
    """
    # Если пользователь уже вошёл — нет смысла показывать регистрацию.
    if request.user.is_authenticated:
        return redirect('account_list')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            # form.save() создаст пользователя и захеширует пароль.
            user = form.save()
            # Сразу авторизуем пользователя, чтобы он не вводил логин/пароль ещё раз.
            login(request, user)
            return redirect('account_list')
    else:
        # Пустая форма для GET-запроса.
        form = RegisterForm()

    return render(request, 'vault/register.html', {'form': form})


# ------------------------ Список учётных записей ------------------------

@login_required
def account_list_view(request):
    """Страница со списком всех учётных записей текущего пользователя."""
    # Берём только записи, принадлежащие текущему пользователю.
    accounts = Account.objects.filter(owner=request.user)
    return render(request, 'vault/account_list.html', {'accounts': accounts})


# --------- Опции генерации пароля (общие для create и edit) ---------

def _password_options(request):
    """Считывает из GET параметры сложности пароля и при необходимости
    генерирует пароль.

    Возвращаемый словарь полей:
    - gen_length: текущая длина (для подстановки в input);
    - gen_digits: включены ли цифры (для чекбокса);
    - gen_special: включены ли спецсимволы (для чекбокса);
    - generated_password: сгенерированный пароль или None.

    Пароль создаётся, только если в GET явно есть generate=1
    (то есть нажата кнопка "Сгенерировать"). Иначе показываем
    дефолтные значения опций без подстановки пароля в форму.
    """
    is_generate = request.GET.get('generate') == '1'

    # Длина пароля — целое число в безопасных пределах.
    try:
        length = int(request.GET.get('length', '16'))
    except (TypeError, ValueError):
        length = 16
    # Ограничиваем разумным диапазоном, чтобы не сломать форму.
    length = max(4, min(length, 128))

    if is_generate:
        # HTML-чекбоксы при отправке формы шлют value="on" если включены,
        # и не шлют ничего, если выключены. Отсюда такая проверка.
        use_digits = request.GET.get('digits') == 'on'
        use_special = request.GET.get('special') == 'on'
        password = generate_password(
            length=length,
            use_digits=use_digits,
            use_special=use_special,
        )
    else:
        # На "чистый" GET показываем форму с обоими чекбоксами включёнными.
        use_digits = True
        use_special = True
        password = None

    return {
        'gen_length': length,
        'gen_digits': use_digits,
        'gen_special': use_special,
        'generated_password': password,
    }


# ----------------- Добавление новой учётной записи -----------------

@login_required
def account_create_view(request):
    """Страница добавления новой учётной записи.

    На GET может также сгенерировать случайный пароль с заданными
    параметрами сложности (длина, цифры, спецсимволы) — см. _password_options.
    """
    if request.method == 'POST':
        form = AccountForm(request.POST)
        if form.is_valid():
            # commit=False — создаём объект, но пока не сохраняем в БД.
            account = form.save(commit=False)
            # Привязываем учётную запись к текущему пользователю.
            account.owner = request.user
            account.save()  # save() в модели сам выставит password_changed_at
            return redirect('account_detail', pk=account.pk)
        # Если форма невалидна — просто покажем её заново с ошибками.
        opts = _password_options(request)
    else:
        # Считаем параметры генерации; если нажата "Сгенерировать" —
        # подставим полученный пароль в поле формы.
        opts = _password_options(request)
        initial = {}
        if opts['generated_password']:
            initial['password'] = opts['generated_password']
        form = AccountForm(initial=initial)

    return render(request, 'vault/account_form.html', {
        'form': form,
        # Заголовок и текст кнопки переиспользуем в шаблоне формы.
        'title': 'Добавить учётную запись',
        'submit_label': 'Создать',
        **opts,
    })


# ------------- Просмотр одной учётной записи -------------

@login_required
def account_detail_view(request, pk):
    """Страница с информацией об одной учётной записи."""
    # get_object_or_404 + фильтр owner=request.user не даст посмотреть чужую запись:
    # если pk принадлежит другому пользователю, вернётся 404.
    account = get_object_or_404(Account, pk=pk, owner=request.user)
    return render(request, 'vault/account_detail.html', {'account': account})


# ------------- Редактирование учётной записи -------------

@login_required
def account_edit_view(request, pk):
    """Страница редактирования учётной записи.

    Так же, как и при создании, можно нажать "Сгенерировать" —
    это подставит новый случайный пароль в поле формы (но не сохранит,
    пока пользователь не нажмёт "Сохранить").
    """
    account = get_object_or_404(Account, pk=pk, owner=request.user)

    if request.method == 'POST':
        # instance=account — заполняем форму существующим объектом
        # и применяем изменения к нему же.
        form = AccountForm(request.POST, instance=account)
        if form.is_valid():
            form.save()  # save() сам обновит password_changed_at, если пароль изменился
            return redirect('account_detail', pk=account.pk)
        opts = _password_options(request)
    else:
        opts = _password_options(request)
        if opts['generated_password']:
            # Сохраняем существующие сайт/логин (через instance), но в поле
            # пароля подставляем свежий сгенерированный — initial перекрывает.
            form = AccountForm(
                instance=account,
                initial={'password': opts['generated_password']},
            )
        else:
            form = AccountForm(instance=account)

    return render(request, 'vault/account_form.html', {
        'form': form,
        'title': 'Изменить учётную запись',
        'submit_label': 'Сохранить',
        **opts,
    })


# ------------- Удаление учётной записи -------------

@login_required
def account_delete_view(request, pk):
    """Удаление учётной записи с подтверждением.

    GET  — показываем страницу-подтверждение.
    POST — действительно удаляем запись и возвращаемся к списку.
    """
    account = get_object_or_404(Account, pk=pk, owner=request.user)

    if request.method == 'POST':
        account.delete()
        return redirect('account_list')

    return render(request, 'vault/account_confirm_delete.html', {'account': account})
