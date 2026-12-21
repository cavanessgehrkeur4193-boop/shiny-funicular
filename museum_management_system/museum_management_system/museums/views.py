from django.shortcuts import render


def page(title, description, features, template="museums/prototype.html"):
    def view(request):
        return render(
            request,
            template,
            {
                "title": title,
                "description": description,
                "features": features,
            },
        )

    return view


home = page(
    "首页 / Главная",
    "Here the visitor enters the museum system. / 游客从这里进入博物馆系统。",
    [
        " exhibitions / 展览入口",
        " tickets and orders / 门票与订单",
        " interactive map / 互动地图",
        " profile / 个人中心",
    ],
)

login = page(
    "登录页 / Страница входа",
    "Prototype of the login page. / 登录页面原型。",
    [
        " username / 账号",
        " password / 密码",
        " role determination / 角色判断",
    ],
)

hall_list = page(
    "展厅列表 / Список залов",
    "List of museum halls. / 展厅列表。",
    [
        " hall name / 展厅名称",
        " short description / 简介",
        " image / 图片",
        " detail link / 详情入口",
    ],
)

hall_detail = page(
    "展厅详情 / Детали зала",
    "Detailed information about one hall. / 单个展厅的详细信息。",
    [
        " description / 介绍",
        " exhibits in the hall / 展厅展品",
        " map link / 地图入口",
    ],
)

exhibit_list = page(
    "展品列表 / Список экспонатов",
    "Exhibits can be opened from the hall page. / 展品可以从展厅页面进入。",
    [
        " exhibit image / 展品图片",
        " name and dynasty / 名称和朝代",
        " detail link / 详情入口",
    ],
)

exhibit_detail = page(
    "展品详情 / Детали экспоната",
    "Detailed information about one exhibit. / 单个展品的详细信息。",
    [
        " description / 介绍",
        " audio guide / 音频导览",
        " order entry / 订单入口",
    ],
)

order_create = page(
    "创建订单 / Создание заказа",
    "Prototype of ticket reservation. / 门票预约原型。",
    [
        " date / 日期",
        " time slot / 时间段",
        " quantity / 数量",
        " submit order / 提交订单",
    ],
)

order_list = page(
    "我的订单 / Мои заказы",
    "List of orders created by the visitor. / 游客创建的订单列表。",
    [
        " order number / 订单号",
        " order status / 订单状态",
        " cancel or view / 取消或查看",
    ],
)

profile = page(
    "个人中心 / Профиль",
    "Simple user profile page. / 简单个人中心页面。",
    [
        " role / 角色",
        " my orders / 我的订单",
        " logout / 退出登录",
    ],
)

management_home = page(
    "管理首页 / Главная админки",
    "Main page for museum staff and administrator. / 博物馆员工和管理员的管理首页。",
    [
        " exhibit management / 展品管理",
        " order management / 订单管理",
        " map markers / 地图标注",
    ],
)

management_halls = page(
    "展厅管理 / Управление залами",
    "Prototype of hall management page. / 展厅管理页面原型。",
    [
        " create hall / 新增展厅",
        " edit hall / 修改展厅",
        " delete hall / 删除展厅",
    ],
)

management_exhibits = page(
    "展品管理 / Управление экспонатами",
    "Prototype of exhibit management page. / 展品管理页面原型。",
    [
        " edit exhibit data / 修改展品信息",
        " upload image / 上传图片",
        " upload audio / 上传音频",
    ],
)

management_orders = page(
    "订单管理 / Управление заказами",
    "Prototype of order processing page. / 订单处理页面原型。",
    [
        " view orders / 查看订单",
        " change status / 修改状态",
        " search / 查询",
    ],
)

management_markers = page(
    "地图标注管理 / Метки карты",
    "Prototype for managing interactive map labels. / 互动地图标注管理原型。",
    [
        " marker position / 标注位置",
        " hall avatar / 展厅头像",
        " short description / 简短说明",
    ],
)

management_users = page(
    "用户与角色 / Пользователи и роли",
    "Administrator page for users and roles. / 管理员用户与角色页面。",
    [
        " visitor / 游客",
        " staff / 员工",
        " administrator / 管理员",
    ],
)

management_stats = page(
    "基础统计 / Простая статистика",
    "Prototype of simple statistics page. / 简单统计页面原型。",
    [
        " number of orders / 订单数量",
        " popular exhibits / 热门展品",
        " visits / 访问量",
    ],
)

map_page = page(
    "互动地图 / Интерактивная карта",
    "Static image simulated as a 47-degree 3D map. / 用静态图片模拟 47 度 3D 地图。",
    [
        " fixed 47 degree tilt / 固定 47 度",
        " zoom and drag / 缩放和拖拽",
        " vertical hall labels / 垂直展厅标牌",
    ],
    template="museums/map.html",
)
