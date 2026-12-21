from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import UserProfile


class RegisterForm(UserCreationForm):
    """Форма регистрации с выбором роли.

    带角色选择的注册表单。
    """

    ROLE_CHOICES = [
        (UserProfile.ROLE_VISITOR, "Посетитель / 游客"),
        (UserProfile.ROLE_STAFF, "Сотрудник музея / 博物馆员工"),
    ]

    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        label="Роль / 角色",
        help_text="Администратор назначается вручную. / 管理员由后台手动指定。",
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        label="Телефон / 电话",
    )

    class Meta:
        model = User
        fields = ("username", "password1", "password2", "role", "phone")

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            UserProfile.objects.update_or_create(
                user=user,
                defaults={
                    "role": self.cleaned_data["role"],
                    "phone": self.cleaned_data["phone"],
                },
            )
        return user
