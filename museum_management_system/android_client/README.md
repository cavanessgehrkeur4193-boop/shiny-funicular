# Android-клиент / Android 客户端

基础 Kotlin 客户端，连接同仓库 `../` 下的 Django 后端 JSON API。**零第三方依赖**：只用 `HttpURLConnection` + `org.json` + `WebView`，Android Studio 打开即可编译。

## Запуск / 运行步骤

1. 先在 Django 项目根目录启动后端：
   ```powershell
   cd ..
   py -3.9 manage.py migrate
   py -3.9 seed_demo.py
   py -3.9 manage.py runserver 127.0.0.1:8000 --noreload
   ```
2. 用 Android Studio 打开 `android_client/`，选择 Pixel 模拟器运行（Gradle 7.5 / AGP 7.4.2 / Kotlin 1.8.22 / minSdk 26）。
3. 演示账号：`visitor1 / visitor12345`，也可以在登录页切换到注册。客户端只面向游客角色；员工与管理员走网页端。

> 模拟器访问宿主机 Django 用 `http://10.0.2.2:8000`（写在 `ApiClient.kt`）。真机测试时把 `BASE_URL` 改成电脑的局域网 IP，并在 `network_security_config.xml` 加上该 IP。

## Связь с бэкендом / 与后端的连接

| Kotlin 页面 | Django 接口 |
|---|---|
| `LoginActivity` | `POST /api/login/`、`POST /api/register/` |
| `HallListActivity` | `GET /api/halls/` |
| `ExhibitListActivity` | `GET /api/exhibits/?hall_id=`、`GET /api/exhibits/?dynasty=`、`GET /api/search/?q=` |
| `OrderCreateActivity` | `POST /api/orders/` |
| `OrderListActivity` | `GET /api/orders/list/`（含 `status` 与 `reject_reason`，退回时显示理由） |
| `MapActivity` | `GET /api/markers/`（只返回员工已拖入地图的展馆头像）+ `assets/map.html` |
| `ProfileActivity` | `GET/POST /api/profile/` |

后端还提供：`GET /api/exhibitions/`、`GET /api/exhibitions/<id>/`、`GET /api/tickets/`、`GET/POST /api/reviews/`、`GET/POST /api/payments/`、`GET/POST /api/permissions/`（管理员权限列表）、`GET /api/stats/`（参观与售票统计）。

## Изображения и аудио / 图片与音频

- 展品默认图：`res/drawable/default_exhibit.png`；后端在 `image_url`／`avatar_url` 为空时自动回退到 `/static/museums/img/default_exhibit.png`、`default_hall.png`、`default_avatar.png`。
- 网页端员工可在展品详情卡片里上传图片，文件保存到 `/static/museums/uploads/`，并写入 `Exhibit.image_url`；Android 通过 `/api/halls/`、`/api/exhibits/` 自动拿到上传后的绝对图片地址。
- 按课程范围，音频导览播放与音频上传暂不实现，仅保留展品模型的 `audio_url` 字段。

登录后 `AppState` 把 token 存进 `SharedPreferences`，`ApiClient` 自动在请求头加 `Authorization: Token <token>`。地图页通过 `AndroidBridge.onHallClick(hallId, hallName)` 把展厅头像点击传回 Kotlin，再跳到该展厅的展品列表。`assets/map.html` 固定 47° 倾斜，展馆头像与文字 `rotateX(-90deg)` 垂直于斜面，带拖拽、光标处缩放与从入口出发的 SVG 自动路线（可按「显示／隐藏路线」切换）；员工在网页端把新展厅头像拖入地图后，Android 端会自动显示该头像与新路线。

## Проверка сборки / 编译验证

```powershell
.\gradlew.bat assembleDebug --offline
```

产物：`app/build/outputs/apk/debug/app-debug.apk`（已内置 `assets/map.html`）。
