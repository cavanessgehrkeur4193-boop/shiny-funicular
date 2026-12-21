# Система управления историческим музеем / 历史博物馆管理系统

**Студент / 学生:** Сяо Ханьжуй  
**Репозиторий / 仓库:** https://github.com/cavanessgehrkeur4193-boop/shiny-funicular  
**Стек / 技术栈:** Android-клиент + Django-бэкенд, Python 3.13, Django 6.1.1, SQLite  
**客户端 / 客户端:** Android (Java/Kotlin) + WebView-карта

---

## 1. Что сделано / 已做内容

**Русский:**  
Я делаю учебный проект «Система управления историческим музеем». Клиент — Android-приложение, серверная часть — Django. На втором шаге я создал Django-проект, адреса и описания страниц, прототипы view. На третьем шаге я описал данные приложения пятью моделями, связал их, зарегистрировал в админке и применил миграции. Это учебная версия: страницы показывают структуру будущего приложения, реальная оплата пока не реализована.

**中文:**  
我在做课程设计项目「历史博物馆管理系统」。客户端是 Android，服务端是 Django。第二步我建了 Django 项目、页面地址和说明、view 原型。第三步我用五个模型描述了应用数据，写好它们的关系、注册到后台并完成迁移。这是课程版本，页面用来展示未来应用的结构，暂不做真实支付。

Подробные отчёты по шагам лежат в папке `docs/`:  
各步骤的详细说明放在 `docs/` 目录里：

- `docs/01_theme_and_subject_area.md` — тема и предметная область / 主题与领域
- `docs/02_application_page_description.md` — адреса и прототипы страниц / 页面地址与原型
- `docs/03_Модели_приложения.md` — модели приложения / 应用模型
- `docs/04_Шаблоны_страниц.md` — шаблоны страниц / 页面模板
- `docs/05_Пользователи.md` — пользователи и роли / 用户与角色
- `docs/06_Презентация.md` — презентация проекта / 项目演示文稿

---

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
py -3.9 manage.py check
py -3.9 manage.py runserver
```

Откройте / 打开：

```text
http://127.0.0.1:8000/
http://127.0.0.1:8000/admin/
```

---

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

---

## 4. Структура базы данных / 数据库结构

**Русский:**  
В приложении `museums` пять моделей. Ниже — их назначение. Схема связей и описание полей есть в `docs/03_Модели_приложения.md`.

**中文:**  
`museums` 应用里有五个模型，下面是它们的用途。关系图和字段说明见 `docs/03_Модели_приложения.md`。

| Модель / 模型 | Назначение / 用途 |
|---|---|
| `UserProfile` | Роль пользователя: посетитель, сотрудник музея, администратор / 用户角色：游客、博物馆员工、管理员 |
| `Hall` | Зал музея с координатами на карте / 带地图坐标的展厅 |
| `Exhibit` | Экспонат зала с аудиогидом / 带语音导览的展品 |
| `Order` | Заказ на посещение, статусы `created`/`confirmed`/`cancelled` / 参观订单，三种状态 |
| `MapMarker` | Аватар и подпись на наклонной карте 47° / 47° 倾斜地图上的头像和标牌 |

---

## 5. Структура проекта / 项目结构

```text
museum_management_system/
├── manage.py
├── requirements.txt
├── requirements_py39.txt
├── requirements_py311.txt
├── .gitignore
├── museum/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── museums/
│   ├── apps.py
│   ├── views.py
│   ├── urls.py
│   ├── models.py
│   ├── admin.py
│   ├── forms.py
│   ├── decorators.py
│   ├── migrations/
│   │   ├── __init__.py
│   │   └── 0001_initial.py
│   └── templates/museums/
│       ├── base.html
│       ├── management_base.html
│       ├── home.html, login.html, register.html, profile.html, map.html
│       ├── hall_list.html, hall_detail.html
│       ├── exhibit_list.html, exhibit_detail.html
│       ├── order_create.html, order_list.html
│       ├── prototype.html
│       ├── management_home.html, management_halls.html, management_exhibits.html
│       └── management_orders.html, management_markers.html,
│           management_users.html, management_stats.html
└── docs/
    ├── 01_theme_and_subject_area.md
    ├── 02_application_page_description.md
    ├── 03_Модели_приложения.md
    ├── 04_Шаблоны_страниц.md
    ├── 05_Пользователи.md
    └── 06_Презентация.md
```

---

## 6. Проверка / 检查

```bash
py -3.9 manage.py check
py -3.9 manage.py makemigrations museums
py -3.9 manage.py migrate
```

Ожидаемый результат: `System check identified no issues (0 silenced)` и `Applying museums.0001_initial... OK`.  
预期结果：`System check identified no issues (0 silenced)` 和 `Applying museums.0001_initial... OK`。

---

## 7. Загрузка в Git / 上传到 Git

```bash
git clone https://github.com/cavanessgehrkeur4193-boop/shiny-funicular.git
cd shiny-funicular
# Скопируйте содержимое museum_management_system в корень репозитория
# 把 museum_management_system 里的内容复制到仓库根目录
git add .
git commit -m "Add Django museum management system: models and migrations"
git push origin main
```
