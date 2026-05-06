# Django-password-generator

Учебный проект на Django: персональное хранилище учётных записей с
встроенным генератором паролей. Каждый зарегистрированный пользователь
ведёт свой список записей вида «сайт + логин + пароль» и может
сгенерировать случайный пароль с настраиваемой сложностью прямо на
странице создания/редактирования записи.

Проект намеренно сделан простым:

- одно приложение `vault`;
- стандартная модель пользователя Django;
- функциональные views (`def view(request)`), без классов и DRF;
- минимум CSS, никакого JavaScript;
- много комментариев в коде.

---

## Возможности

- регистрация нового пользователя и вход/выход (свои view-функции, а не
  встроенные `LoginView`/`LogoutView`);
- список собственных учётных записей в виде таблицы;
- добавление, просмотр, редактирование и удаление записи (с
  подтверждением);
- встроенный генератор паролей с параметрами: длина, использование
  цифр, использование спецсимволов;
- автоматическое заполнение поля «дата создания» и автоматическое
  обновление поля «дата изменения пароля» при смене пароля;
- запись доступна только своему владельцу: попытка зайти на чужую
  страницу даёт 404.

---

## Стек

- Python 3.10
- Django 5.2
- SQLite (по умолчанию, файл `db.sqlite3` рядом с `manage.py`)

---

## Структура проекта

```
Django-password-generator/
├── manage.py                # стандартный CLI Django
├── db.sqlite3               # база (создаётся миграциями)
├── passgen/                 # пакет с настройками проекта
│   ├── settings.py          # настройки (см. ниже)
│   ├── urls.py              # корневой роутинг: admin/ + include('vault.urls')
│   ├── wsgi.py / asgi.py    # точки входа для серверов
│   └── __init__.py
└── vault/                   # единственное приложение
    ├── models.py            # модель Account
    ├── forms.py             # RegisterForm, AccountForm
    ├── views.py             # все view-функции и генератор паролей
    ├── urls.py              # маршруты приложения
    ├── admin.py             # регистрация Account в админке
    ├── migrations/          # миграции БД
    └── templates/vault/     # все HTML-шаблоны
        ├── base.html
        ├── login.html
        ├── register.html
        ├── account_list.html
        ├── account_form.html
        ├── account_detail.html
        └── account_confirm_delete.html
```

---

## Установка и запуск

В репозитории уже есть готовое виртуальное окружение `.venv/` с
установленным Django, поэтому отдельно ставить зависимости не нужно.

```bash
# применить миграции (создаст db.sqlite3 со всеми таблицами)
.venv/bin/python manage.py migrate

# (опционально) суперпользователь для входа в /admin/
.venv/bin/python manage.py createsuperuser

# запустить dev-сервер
.venv/bin/python manage.py runserver
```

После старта сервер слушает `http://127.0.0.1:8000/`. Корень редиректит
на `/login/` (если не вошёл) или на `/accounts/` (если вошёл).

Если нужно пересоздать виртуальное окружение с нуля:

```bash
python3 -m venv .venv
.venv/bin/pip install "Django==5.2.*"
```

---

## Маршруты (URL)

Корневой `passgen/urls.py` подключает админку и весь `vault.urls`.
Маршруты приложения:

| URL | View | Назначение |
|---|---|---|
| `/` | `root_view` | редирект: `/accounts/` для авторизованных, `/login/` для гостей |
| `/login/` | `login_view` | страница входа (своя HTML-форма) |
| `/logout/` | `logout_view` | выход; принимает только POST |
| `/register/` | `register_view` | страница регистрации |
| `/accounts/` | `account_list_view` | таблица всех учётных записей пользователя |
| `/accounts/new/` | `account_create_view` | добавление записи + панель генерации пароля |
| `/accounts/<pk>/` | `account_detail_view` | подробная страница записи + кнопки «Изменить»/«Удалить» |
| `/accounts/<pk>/edit/` | `account_edit_view` | редактирование записи + панель генерации |
| `/accounts/<pk>/delete/` | `account_delete_view` | страница подтверждения удаления |
| `/admin/` | Django admin | для отладки |

Все защищённые view имеют декоратор `@login_required`. Если гость
попадёт на любой из них — Django редиректит на `LOGIN_URL` (это
`'login'`, см. `passgen/settings.py`) с параметром `?next=...`.

---

## Модель данных

Файл `vault/models.py`. Одна модель — `Account`:

| Поле | Тип | Заполнение |
|---|---|---|
| `owner` | `ForeignKey(User, on_delete=CASCADE, related_name='accounts')` | проставляется во view: `account.owner = request.user` |
| `site` | `CharField(255)` | вручную пользователем |
| `login` | `CharField(255)` | вручную пользователем |
| `password` | `CharField(255)` | вручную или через генератор |
| `created_at` | `DateTimeField(auto_now_add=True)` | Django сам ставит при первом сохранении |
| `password_changed_at` | `DateTimeField` | проставляется в `Account.save()` |

`Meta.ordering = ['-created_at']` — новые записи сверху.

В переопределённом `Account.save()`:

- если объект новый и `password_changed_at` не задан — ставим текущее
  время;
- если объект уже существует — читаем из БД старый пароль, сравниваем с
  новым; при изменении ставим `password_changed_at = timezone.now()`.

То есть «дата изменения пароля» обновляется только когда реально поменялось
содержимое поля `password`, а не на любом сохранении формы.

---

## Аутентификация (без `LoginView`/`LogoutView`)

Все три страницы — вход, выход, регистрация — реализованы своими
функциями в `vault/views.py`.

### `login_view`

GET — рисует свой `login.html` с двумя полями: `username` и `password`.

POST — берёт поля из `request.POST`, передаёт их в
`django.contrib.auth.authenticate(...)`. Если он вернул `User` —
вызываем `login(request, user)` (этого и достаточно: пользователь
сохраняется в сессии) и редиректим на `account_list`. Иначе кладём в
контекст текст ошибки `'Неверный логин или пароль.'`, и шаблон его
показывает.

Уже авторизованного пользователя сразу шлёт на `account_list`.

### `logout_view`

Декорирован `@require_http_methods(['POST'])`. Это значит, что выход
нельзя вызвать обычной ссылкой — только формой с CSRF-токеном (форма
живёт в `base.html`, в правом верхнем углу). Вызывает `logout(request)`
и редиректит на `login`.

### `register_view`

Использует `RegisterForm` из `vault/forms.py` (наследник
`UserCreationForm`). Стандартная форма уже умеет валидировать пароль и
проверять совпадение `password1`/`password2`, нам остаётся только
вызвать `form.save()` и сразу залогинить нового пользователя через
`login(request, user)`.

Шаблон `register.html` отрисовывает поля формы вручную (`{{ form.username }}`,
`{{ form.password1 }}`, `{{ form.password2 }}`) — без `form.as_p`.

---

## Генерация паролей

Логика разделена на три слоя: HTML-форма с настройками → view-обвязка →
утилита.

### Слой 1: утилита `generate_password`

`vault/views.py:23`. Чистая функция, не знает ничего про HTTP/Django:

```python
def generate_password(length=16, use_digits=True, use_special=True) -> str:
    alphabet = string.ascii_letters
    if use_digits:
        alphabet += string.digits
    if use_special:
        alphabet += "!@#$%^&*()-_=+"
    return ''.join(secrets.choice(alphabet) for _ in range(length))
```

Использует `secrets.choice` — это криптостойкий аналог `random.choice`.
Буквы (a–z, A–Z) включены всегда: иначе при выключенных цифрах и
спецсимволах алфавит был бы пустым.

### Слой 2: «переходник» `_password_options`

`vault/views.py:160`. Адаптер между HTTP и утилитой. Делает три вещи:

1. **Парсит `request.GET`**: длину приводит к `int` с защитой от мусора
   и зажимает в диапазоне `[4, 128]`; чекбоксы читает по правилу
   «`request.GET.get('digits') == 'on'`» (HTML-чекбокс шлёт `'on'` если
   стоит галочка, и не шлёт ничего если не стоит).
2. **Решает, генерировать или нет**: только если в URL есть `generate=1`
   (то есть пользователь нажал кнопку «Сгенерировать», а не просто
   открыл страницу). Иначе показываем дефолты (длина 16, обе галочки) и
   ничего в форму не подставляем.
3. **Возвращает словарь** с ключами `gen_length`, `gen_digits`,
   `gen_special`, `generated_password`. Эти ключи нужны и view (для
   подстановки пароля в `AccountForm.initial`), и шаблону (чтобы панель
   настроек запомнила выбранные значения).

### Слой 3: view (`account_create_view`, `account_edit_view`)

```python
opts = _password_options(request)
initial = {}
if opts['generated_password']:
    initial['password'] = opts['generated_password']
form = AccountForm(initial=initial)            # для create
# ... либо для edit:
form = AccountForm(instance=account, initial={'password': opts['generated_password']})
return render(request, 'vault/account_form.html', {'form': form, **opts})
```

Если в редактировании уже есть запись — `instance=account` подставит в
форму существующие `site`/`login`/`password`. Явный `initial` имеет
приоритет, поэтому пароль в этом случае подменится сгенерированным.

### Слой 4: шаблон `account_form.html`

В шаблоне **две формы**:

1. **Верхняя**, `<form method="get">` — панель «Параметры генерации
   пароля». Содержит:
   - скрытое поле `<input type="hidden" name="generate" value="1">`;
   - `<input type="number" name="length" value="{{ gen_length }}">`;
   - `<input type="checkbox" name="digits" {% if gen_digits %}checked{% endif %}>`;
   - аналогичный чекбокс `name="special"`;
   - кнопку «Сгенерировать».

   Когда её отправляют, браузер делает обычный GET на ту же страницу с
   параметрами в URL: `?generate=1&length=20&digits=on&special=on`. JS
   не нужен — за всё отвечает сервер.

2. **Нижняя**, `<form method="post">` — основная форма `AccountForm`
   (сайт/логин/пароль), которая создаёт или сохраняет запись.

### Полный сценарий по клику «Сгенерировать»

1. Пользователь открыл `/accounts/new/`. View вызвал
   `_password_options(request)` — вернул дефолты, пароль не
   генерировался, форма пустая.
2. Пользователь поменял длину на 20 и нажал «Сгенерировать». Браузер
   ушёл по URL `/accounts/new/?generate=1&length=20&digits=on&special=on`.
3. View снова дёрнул `_password_options`. Тот распарсил параметры,
   вызвал `generate_password(20, True, True)`, положил результат в
   `generated_password`.
4. View передал пароль в `AccountForm(initial={'password': '...'})`,
   шаблон отрисовался с заполненным полем «пароль» и зелёной подсказкой
   «Сгенерирован пароль: ...».
5. Пользователь дописал сайт и логин, нажал «Создать». Это POST на
   `/accounts/new/`. View вызвал `form.save(commit=False)`, проставил
   `account.owner = request.user`, вызвал `account.save()`. В `save()`
   модели проставилось `password_changed_at`. Финальный редирект — на
   `account_detail`.

В режиме редактирования всё аналогично: пользователь заходит на
`/accounts/<pk>/edit/`, при клике «Сгенерировать» сайт/логин остаются
прежними (из `instance`), а в поле пароля попадает свежий случайный
пароль.

---

## Шаблоны

Все шаблоны лежат в `vault/templates/vault/`. Корневой —
`base.html` — содержит шапку (с навигацией и кнопкой выхода) и
минимальный CSS прямо в `<style>`. Остальные шаблоны наследуются от
него через `{% extends 'vault/base.html' %}` и переопределяют блоки
`title` и `content`.

| Шаблон | Что показывает |
|---|---|
| `base.html` | каркас страницы, шапка, форма выхода (POST) |
| `login.html` | форма входа (`username` + `password`), ссылка на регистрацию |
| `register.html` | форма регистрации (поля выводятся вручную, без `form.as_p`) |
| `account_list.html` | таблица записей; колонка «Сайт» — ссылка на детальную страницу |
| `account_form.html` | используется и для создания, и для редактирования; содержит панель генерации |
| `account_detail.html` | информация о записи + кнопки «Изменить»/«Удалить» |
| `account_confirm_delete.html` | подтверждение удаления (POST-форма) |

`account_list.html` показывает все колонки модели (сайт, логин, пароль,
дата создания, дата изменения пароля). Каждая строка делает ссылку на
`account_detail`, чтобы можно было кликнуть и попасть в карточку.

---

## Защита данных и доступ

- Все view, кроме входа/регистрации, закрыты `@login_required`.
- В `account_detail_view` / `account_edit_view` / `account_delete_view`
  объект ищется через `get_object_or_404(Account, pk=pk, owner=request.user)`.
  Это значит: если запись с таким `pk` существует, но принадлежит не
  тебе — получаешь 404, а не 403; чужие данные не утекают даже как факт
  существования.
- Удаление и выход работают только по POST, поэтому атака вида «открой
  ссылку» не срабатывает; CSRF-токен присутствует во всех формах.

---

## Ограничения учебного проекта

- Пароли в БД хранятся **в открытом виде** (поле `password` —
  обычный `CharField`). Это сделано намеренно: иначе пришлось бы
  заводить ключ шифрования, объяснять KDF и пр. — для учебных целей это
  лишнее. **Для реального хранилища так делать нельзя.**
- `SECRET_KEY` зашит в `settings.py`, `DEBUG=True`, `ALLOWED_HOSTS=[]` —
  настройки только для разработки.
- База — SQLite, для одного пользователя/тестов этого достаточно.
- Нет восстановления пароля от учётной записи самого приложения, нет
  смены email/пароля профиля и т. п. — только то, что было в задании.
