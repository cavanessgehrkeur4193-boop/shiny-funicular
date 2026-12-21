# Step 2 Django Project / 第二步 Django 项目

**Студент / 学生:** Сяо Ханьжуй  
**Репозиторий / 仓库:** https://github.com/cavanessgehrkeur4193-boop/shiny-funicular

## 1. Что сделано / 已做内容

**Русский:**  
На втором этапе я создал Django-проект для приложения «Система управления историческим музеем». В проекте есть адреса страниц, описание страниц и прототипы view. Это учебная версия: страницы показывают структуру будущего приложения, но не реализуют реальную оплату и не подключают настоящую базу данных.

**中文:**  
第二步我创建了历史博物馆管理系统的 Django 项目。项目里有页面地址、页面说明和 view 原型。这是课程设计版本，页面用来展示未来应用的结构，暂不做真实支付，也不接入复杂数据库逻辑。

## 2. Запуск / 运行方式

Если у вас Python 3.13 или новее / 如果你是 Python 3.13 或更新版本:

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Если у вас Python 3.11 / 如果你是 Python 3.11:

Django 6.1.1 требует Python 3.12+, поэтому используйте совместимую версию:  
Django 6.1.1 需要 Python 3.12+，所以请使用兼容版本：

```bash
pip install -r requirements_py311.txt
python manage.py migrate
python manage.py runserver
```

Если у вас Python 3.9 / 如果你是 Python 3.9:

Для локального запуска можно использовать уже установленную версию Django 4.2.30:  
本地运行可以继续使用已经安装好的 Django 4.2.30：

```bash
py -3.9 -m pip install -r requirements_py39.txt
py -3.9 manage.py migrate
py -3.9 manage.py runserver
```

Откройте / 打开：

```text
http://127.0.0.1:8000/
```

## 3. Основные страницы / 主要页面

| Адрес / 地址 | Страница / 页面 |
|---|---|
| `/` | Главная / 首页 |
| `/login/` | Вход / 登录页 |
| `/halls/` | Список залов / 展厅列表 |
| `/halls/1/` | Детали зала / 展厅详情 |
| `/exhibits/` | Список экспонатов / 展品列表 |
| `/exhibits/1/` | Детали экспоната / 展品详情 |
| `/orders/create/` | Создание заказа / 创建订单 |
| `/orders/` | Мои заказы / 我的订单 |
| `/profile/` | Профиль / 个人中心 |
| `/map/` | Интерактивная карта / 互动地图 |
| `/management/` | Главная админки / 管理首页 |
| `/management/halls/` | Управление залами / 展厅管理 |
| `/management/exhibits/` | Управление экспонатами / 展品管理 |
| `/management/orders/` | Управление заказами / 订单管理 |
| `/management/map-markers/` | Метки карты / 地图标注管理 |
| `/management/users/` | Пользователи и роли / 用户与角色 |
| `/management/stats/` | Статистика / 统计页 |

## 4. Структура проекта / 项目结构

```text
museum_management_system/
├── manage.py
├── requirements.txt
├── requirements_py39.txt
├── requirements_py311.txt
├── museum/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── museums/
│   ├── apps.py
│   ├── views.py
│   ├── urls.py
│   └── templates/museums/
│       ├── base.html
│       ├── prototype.html
│       └── map.html
└── docs/
    └── 02_application_page_description.md
```

## 5. Загрузка в Git / 上传到 Git

```bash
git clone https://github.com/cavanessgehrkeur4193-boop/shiny-funicular.git
cd shiny-funicular
# Скопируйте contents of museum_management_system into this repository
# 把 museum_management_system 里的内容复制到这个仓库中
git add .
git commit -m "Add Django museum management system project"
git push origin main
```
