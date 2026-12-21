# 第三步：应用模型 / Шаг 3: Модели приложения

**学生 / Студент:** Сяо Ханьжуй  
**项目仓库 / Репозиторий проекта:** https://github.com/cavanessgehrkeur4193-boop/shiny-funicular

---

## 0. 这一步对应什么要求 / Что требуется на этом шаге

**Русский:**  
В задании есть только название «Задание по моделям приложения». Я понял его так: нужно описать данные приложения моделями Django, показать связи между ними, зарегистрировать модели в админке и создать миграции. Я ориентировался на структуру учебного проекта моего однокурсника, где тоже есть таблица моделей, схема связей и файлы миграций.

**中文:**  
任务列表里只写了「应用模型任务」这个标题，没有更细的原文要求。我按自己的理解来做：用 Django 模型描述应用里的数据、写清模型之间的关系、把模型注册到后台、再生成迁移。我参考了同学仓库的结构，他那里也是模型表、关系图和迁移文件这几部分。

| № | 我理解的要求 / Требование | 在项目里的位置 / Где сделано |
|---|---|---|
| 1 | 创建应用的数据模型 / Создать модели данных приложения | `museums/models.py` |
| 2 | 描述模型之间的关系 / Описать связи между моделями | 本文件第 2、3 节 / Разделы 2, 3 этого файла |
| 3 | 把模型注册到 Django 后台 / Зарегистрировать модели в админке | `museums/admin.py` |
| 4 | 创建并应用迁移 / Создать и применить миграции | `museums/migrations/0001_initial.py` |

---

## 1. 我建立了哪些模型 / Какие модели я создал

**Русский:**  
Я добавил в приложение `museums` пять моделей. Одна описывает роль пользователя, две — структуру музея (залы и экспонаты), одна — заказ на посещение, ещё одна — метки на интерактивной карте. Все модели лежат в `museums/models.py`, в админке они зарегистрированы в `museums/admin.py`.

**中文:**  
我在 `museums` 应用里建了五个模型：一个描述用户角色，两个描述博物馆结构（展厅和展品），一个是参观订单，还有一个是互动地图上的标注。模型都写在 `museums/models.py`，后台注册写在 `museums/admin.py`。

```text
museums/
├── models.py                      # 五个模型 / пять моделей
├── admin.py                       # 后台注册 / регистрация в админке
├── migrations/
│   └── 0001_initial.py            # 首次迁移 / первая миграция
├── urls.py
├── views.py
└── templates/museums/
```

| Модель / 模型 | Назначение / 用途 |
|---|---|
| `UserProfile` | Профиль и роль пользователя / 用户资料和角色 |
| `Hall` | Зал музея / 展厅 |
| `Exhibit` | Экспонат в зале / 展厅里的展品 |
| `Order` | Заказ на посещение / 参观订单 |
| `MapMarker` | Метка с аватаром на карте / 地图上带头像的标注 |

---

## 2. 数据库结构 / Структура базы данных

**Русский:**  
Ниже — краткая таблица моделей и схема связей. По ним видно, какие поля и правила я задал для каждой модели.

**中文:**  
下面是模型简表和关系图，能看出我给每个模型设了哪些关键字段和规则。

| Модель / 模型 | Назначение / 用途 | Ключевые поля и правила / 关键字段与规则 |
|---|---|---|
| `UserProfile` | Профиль пользователя / 用户资料 | `user` (OneToOne), `role` (`visitor`/`staff`/`admin`), `phone` |
| `Hall` | Зал / 展厅 | `name`, `code` (unique), `floor`, `map_x`, `map_y`, `is_active` |
| `Exhibit` | Экспонат / 展品 | `name`, `code` (unique), `dynasty`, `hall` (FK), `is_published` |
| `Order` | Заказ / 订单 | `user` (FK), `hall` (FK), `exhibit` (FK), `visit_date`, `time_slot`, `status` |
| `MapMarker` | Метка карты / 地图标注 | `hall` (OneToOne), `avatar_url`, `label_x`, `label_y` |

```mermaid
erDiagram
    USER ||--o| USERPROFILE : profile
    USER ||--o{ ORDER : orders
    HALL ||--o{ EXHIBIT : exhibits
    HALL ||--o{ ORDER : orders
    EXHIBIT ||--o{ ORDER : orders
    HALL ||--o| MAPMARKER : map_marker

    USERPROFILE {
        int id PK
        int user_id FK
        string role
        string phone
    }
    HALL {
        int id PK
        string name
        string code
        string floor
        int map_x
        int map_y
        bool is_active
    }
    EXHIBIT {
        int id PK
        string name
        string code
        string dynasty
        int hall_id FK
        bool is_published
    }
    ORDER {
        int id PK
        int user_id FK
        int hall_id FK
        int exhibit_id FK
        date visit_date
        string time_slot
        string status
    }
    MAPMARKER {
        int id PK
        int hall_id FK
        string avatar_url
        int label_x
        int label_y
    }
```

**Русский:**  
Я выбрал разные варианты `on_delete` намеренно. У заказа ссылка на зал стоит с `PROTECT`: если на зал уже есть заказы, удалить зал нельзя, иначе история заказов испортится. Ссылка на экспонат стоит с `SET_NULL`: если экспонат удалят, сам заказ останется, а поле экспоната станет пустым. У профиля и метки связь с пользователем и залом жёсткая (`CASCADE`) — они не имеют смысла без своей главной записи.

**中文:**  
`on_delete` 我不是随便选的。订单里的展厅用了 `PROTECT`：如果这个展厅已经有订单，就不允许删除，否则订单历史会坏掉。展品用了 `SET_NULL`：展品被删掉后订单还在，只是展品字段变空。用户资料和地图标注用了 `CASCADE`，因为它们离开各自的主记录就没有意义。

---

## 3. 每个模型详细写法 / Подробное описание моделей

### 3.1 UserProfile — 用户资料

**Русский:**  
Я не стал менять встроенную модель пользователя Django, а привязал к ней отдельный профиль через `OneToOneField`. Так у каждого пользователя есть одна запись с ролью. Ролей три: посетитель, сотрудник музея и администратор. Роль «сотрудник музея» я добавил специально: в моей работе преподаватель указал, что администратор не должен сам править экспонаты, часть его обязанностей должна перейти сотруднику.

**中文:**  
我没有改 Django 自带的用户模型，而是用 `OneToOneField` 给它挂了一个单独的资料表。这样每个用户对应一条带角色的记录。角色有三种：游客、博物馆员工、管理员。「博物馆员工」这个角色是我专门加的，因为毕业设计里老师指出管理员不该自己改展品，一部分职责要分给员工。

| Поле / 字段 | Тип / 类型 | Описание / 说明 |
|---|---|---|
| `user` | OneToOneField(User) | Связь с пользователем / 与用户一对一关联 |
| `role` | CharField | `visitor` / `staff` / `admin` |
| `phone` | CharField | Телефон, может быть пустым / 电话，可为空 |

```python
class UserProfile(models.Model):
    ROLE_VISITOR = "visitor"
    ROLE_STAFF = "staff"
    ROLE_ADMIN = "admin"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_VISITOR)
    phone = models.CharField(max_length=20, blank=True)
```

### 3.2 Hall — 展厅

**Русский:**  
В зале я храню название, уникальный код, описание, этаж и координаты на карте. Поля `map_x` и `map_y` нужны для моей наклонной карты под 47°: по ним я ставлю метку зала в нужном месте. Поле `is_active` позволяет временно закрыть зал, не удаляя его.

**中文:**  
展厅里我存了名称、唯一编号、描述、楼层和地图坐标。`map_x`、`map_y` 是给我那个 47° 倾斜地图用的，靠它们把展厅标牌放到对应位置。`is_active` 可以临时关闭展厅而不用删除它。

| Поле / 字段 | Тип / 类型 | Описание / 说明 |
|---|---|---|
| `name` | CharField(100) | Название зала / 展厅名称 |
| `code` | CharField(30), unique | Код зала / 展厅编号 |
| `description` | TextField | Описание / 描述 |
| `floor` | CharField(30) | Этаж / 楼层 |
| `image_url` | CharField(255) | Фото зала / 展厅图片 |
| `map_x`, `map_y` | IntegerField | Координаты на карте / 地图坐标 |
| `is_active` | BooleanField | Открыт ли зал / 是否开放 |

### 3.3 Exhibit — 展品

**Русский:**  
Каждый экспонат принадлежит одному залу, поэтому у него есть внешний ключ `hall`. Я добавил поля dynasty и audio_url: в моём приложении предусмотрен аудиогид, для которого нужна ссылка на аудиофайл. Код экспоната тоже уникальный.

**中文:**  
每个展品属于一个展厅，所以它有一个外键 `hall`。我加了朝代和音频地址字段：我的应用里计划做语音导览，需要存音频文件地址。展品编号同样是唯一的。

| Поле / 字段 | Тип / 类型 | Описание / 说明 |
|---|---|---|
| `hall` | ForeignKey(Hall, CASCADE) | Родительский зал / 所属展厅 |
| `name` | CharField(120) | Название / 展品名称 |
| `code` | CharField(30), unique | Код / 展品编号 |
| `dynasty` | CharField(60) | Династия / 朝代 |
| `description` | TextField | Описание / 介绍 |
| `image_url` | CharField(255) | Фото / 图片地址 |
| `audio_url` | CharField(255) | Аудиогид / 音频导览地址 |
| `is_published` | BooleanField | Опубликован ли / 是否发布 |

### 3.4 Order — 参观订单

**Русский:**  
В заказе я храню пользователя, зал, дату, время и количество. Статусов три: `created`, `confirmed`, `cancelled`. Это упрощённая версия диаграммы состояний заказа, которую я исправил в дипломе: там тоже были создание, подтверждение и отмена. Поле `created_at` заполняется автоматически.

**中文:**  
订单里我存了用户、展厅、日期、时间和数量。状态有三个：`created`、`confirmed`、`cancelled`。这是我毕业设计里订单状态图的简化版，当时老师让我检查那张图，里面也是创建、确认、取消这几个状态。`created_at` 会自动填写。

| Поле / 字段 | Тип / 类型 | Описание / 说明 |
|---|---|---|
| `user` | ForeignKey(User, CASCADE) | Кто оформил / 下单用户 |
| `hall` | ForeignKey(Hall, PROTECT) | Зал / 展厅 |
| `exhibit` | ForeignKey(Exhibit, SET_NULL) | Экспонат, необязательно / 展品，可空 |
| `visit_date` | DateField | Дата посещения / 参观日期 |
| `time_slot` | CharField(50) | Время / 时间段 |
| `quantity` | PositiveIntegerField | Количество / 数量 |
| `status` | CharField(20) | created / confirmed / cancelled |
| `created_at` | DateTimeField | Авто / 自动创建时间 |

### 3.5 MapMarker — 地图标注

**Русский:**  
Эта модель может показаться лишней, но она нужна именно для моей карты. На наклонной карте у каждого зала стоит вертикальная табличка с аватаром и подписью. В `MapMarker` я вынес адрес аватара и координаты подписи отдельно от данных зала. Связь с залом один к одному: у зала может быть только одна табличка.

**中文:**  
这个模型看起来多余，但它正是为我那个地图准备的。在倾斜地图上，每个展厅都立着一块带头像和文字的牌子。我把头像地址和牌子坐标单独放进 `MapMarker`，和展厅本身的数据分开。和展厅是一对一关系：一个展厅只有一块牌子。

| Поле / 字段 | Тип / 类型 | Описание / 说明 |
|---|---|---|
| `hall` | OneToOneField(Hall, CASCADE) | Зал / 展厅 |
| `avatar_url` | CharField(255) | Аватар на табличке / 牌子上头像 |
| `label_x`, `label_y` | IntegerField | Положение подписи / 牌子坐标 |
| `short_description` | CharField(200) | Краткая подпись / 简短说明 |

---

## 4. 注册到 Django 后台 / Регистрация в админке

**Русский:**  
Все пять моделей я зарегистрировал в `museums/admin.py`. Для каждой указал, какие столбцы показывать в списке, по чему фильтровать и что искать. Так данные можно править через стандартную админку Django без отдельного интерфейса.

**中文:**  
五个模型我都注册到了 `museums/admin.py`，每个都设了列表显示字段、筛选字段和搜索字段。这样直接用 Django 自带后台就能改数据，不用另写界面。

```python
@admin.register(Hall)
class HallAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "floor", "is_active")
    list_filter = ("is_active", "floor")
    search_fields = ("name", "code")
```

---

## 5. 迁移 / Миграции

**Русский:**  
После моделей я выполнил две команды. Первая создала файл `0001_initial.py`, вторая применила его к базе SQLite. Команда `check` не показала ошибок. В базе появились пять таблиц с префиксом `museums_`.

**中文:**  
模型写好后我执行了两条命令：第一条生成 `0001_initial.py`，第二条把它应用到 SQLite 数据库。`check` 没有报错，数据库里出现了五张带 `museums_` 前缀的表。

```bash
cd museum_management_system
py -3.9 manage.py makemigrations museums
py -3.9 manage.py migrate
py -3.9 manage.py check
```

```text
Migrations for 'museums':
  museums\migrations\0001_initial.py
    - Create model Exhibit
    - Create model Hall
    - Create model UserProfile
    - Create model Order
    - Create model MapMarker
    - Add field hall to exhibit

Applying museums.0001_initial... OK
System check identified no issues (0 silenced).
```

**Русский:**  
Проверил через подключение к базе: таблицы `museums_userprofile`, `museums_hall`, `museums_exhibit`, `museums_order`, `museums_mapmarker` действительно созданы.

**中文:**  
我又连到数据库确认了一次：`museums_userprofile`、`museums_hall`、`museums_exhibit`、`museums_order`、`museums_mapmarker` 五张表确实建好了。

---

## 6. 小结 / Итог

**Русский:**  
На третьем шаге я описал данные приложения пятью моделями, показал связи между ними, зарегистрировал их в админке и применил миграции. Модели повторяют структуру моего дипломного проекта: есть посетитель, сотрудник музея и администратор, залы и экспонаты, заказы с тремя статусами и метки для наклонной карты. Пока это только структура данных — формы и бизнес-логика появятся позже.

**中文:**  
第三步我用五个模型描述了应用的数据，写清了它们之间的关系，注册到后台并完成了迁移。模型对应我毕业设计里的结构：游客、博物馆员工和管理员，展厅和展品，三种状态的订单，还有倾斜地图的标注。目前还只是数据结构，表单和业务逻辑留到后面做。

---

**项目仓库 / Репозиторий проекта:**  
https://github.com/cavanessgehrkeur4193-boop/shiny-funicular
