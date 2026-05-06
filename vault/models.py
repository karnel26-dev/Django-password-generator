"""
Модели приложения vault.

В этом файле описана модель Account — одна запись в "хранилище паролей":
сайт, логин, пароль, дата создания, дата изменения пароля.
Каждая запись принадлежит конкретному пользователю (стандартная модель User).
"""

from django.conf import settings
from django.db import models
from django.utils import timezone


class Account(models.Model):
    """Учётная запись пользователя для конкретного сайта.

    Поля:
    - owner: владелец записи (ссылка на стандартного User);
    - site: сайт/сервис, к которому относится учётная запись;
    - login: логин (имя пользователя) на этом сайте;
    - password: пароль для входа на сайт;
    - created_at: дата и время создания записи (заполняется автоматически);
    - password_changed_at: дата и время последнего изменения пароля
      (обновляется в методе save() при изменении пароля).
    """

    # Связь с пользователем: при удалении пользователя удаляются и все его записи.
    # related_name='accounts' позволяет в шаблонах писать user.accounts.all().
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='accounts',
        verbose_name='Владелец',
    )

    # Сайт, к которому относится учётная запись (обычное текстовое поле).
    site = models.CharField('Сайт', max_length=255)

    # Логин пользователя на сайте.
    login = models.CharField('Логин', max_length=255)

    # Пароль. Для простоты учебного проекта храним как обычный текст.
    # В реальном проекте обязательно нужно шифровать!
    password = models.CharField('Пароль', max_length=255)

    # Дата создания записи. auto_now_add=True заполнит поле автоматически
    # при первом сохранении объекта.
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    # Дата изменения пароля. Сами обновим её в методе save() при изменении пароля,
    # поэтому auto_now здесь НЕ используем.
    password_changed_at = models.DateTimeField('Дата изменения пароля')

    class Meta:
        verbose_name = 'Учётная запись'
        verbose_name_plural = 'Учётные записи'
        # По умолчанию сортируем по дате создания, новые сверху.
        ordering = ['-created_at']

    def __str__(self):
        # Удобное строковое представление, видно в админке и в shell.
        return f'{self.site} ({self.login})'

    def save(self, *args, **kwargs):
        """Переопределяем save(), чтобы автоматически обновлять
        дату изменения пароля при его смене.
        """
        if self.pk:
            # Объект уже существует — сравним старый и новый пароль.
            # Если пароль изменился, обновим password_changed_at.
            old = Account.objects.filter(pk=self.pk).only('password').first()
            if old is not None and old.password != self.password:
                self.password_changed_at = timezone.now()
        else:
            # Новый объект — впервые задаём password_changed_at,
            # если его не указали явно.
            if not self.password_changed_at:
                self.password_changed_at = timezone.now()

        # Вызываем стандартный save() для собственно сохранения в БД.
        super().save(*args, **kwargs)
