from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Hall, UserProfile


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
                    "plain_password": self.cleaned_data["password1"],
                },
            )
        return user


class HallCreateForm(forms.ModelForm):
    """Форма создания зала: не более 25 залов. / 创建展厅表单：最多 25 个展厅。"""

    class Meta:
        model = Hall
        fields = ("code", "name", "floor", "description", "map_x", "map_y", "is_active")
        labels = {
            "code": "Код / 展厅编号",
            "name": "Название / 展厅名称",
            "floor": "Этаж / 楼层",
            "description": "Описание / 展厅介绍",
            "map_x": "Координата X / 地图 X",
            "map_y": "Координата Y / 地图 Y",
            "is_active": "Открыт / 是否开放",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def clean(self):
        cleaned = super().clean()
        if Hall.objects.count() >= Hall.MAX_HALLS:
            raise forms.ValidationError(
                "Достигнут лимит: не более {} залов. / 已达上限：最多创建 {} 个展厅。".format(
                    Hall.MAX_HALLS, Hall.MAX_HALLS
                )
            )
        return cleaned


class AdminAccountCreateForm(UserCreationForm):
    """Создание аккаунта любой роли администратором. / 管理员创建任意角色账号。"""

    ROLE_CHOICES = [
        (UserProfile.ROLE_VISITOR, "Посетитель / 游客"),
        (UserProfile.ROLE_STAFF, "Сотрудник музея / 博物馆员工"),
        (UserProfile.ROLE_ADMIN, "Администратор / 管理员"),
    ]

    role = forms.ChoiceField(choices=ROLE_CHOICES, label="Роль / 角色")
    email = forms.EmailField(required=False, label="Эл. почта / 邮箱")
    phone = forms.CharField(max_length=20, required=False, label="Телефон / 电话")

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2", "role", "phone")

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            user.email = self.cleaned_data.get("email", "")
            user.save(update_fields=["email"])
            UserProfile.objects.update_or_create(
                user=user,
                defaults={
                    "role": self.cleaned_data["role"],
                    "phone": self.cleaned_data.get("phone", ""),
                    "plain_password": self.cleaned_data["password1"],
                },
            )
        return user
