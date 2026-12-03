# C1 应用代码

负责人：Member 4。Flask 3.1 + SQLite，实现问卷提交、服务端评分校验、持久化、日志和 CSV 导出，以及员工后台（登录、看板、记录列表、筛选、按 ID 查询、每日报告、CSV 下载）。

## 目录

```
app/
├── backend/            服务端代码
│   ├── __init__.py     create_app()：组装应用、请求日志、错误页
│   ├── config.py       从环境变量读取所有配置
│   ├── routes.py       问卷页面、JSON 接口、健康检查
│   ├── staff.py        员工后台路由
│   ├── auth.py         员工登录、CSRF、登录失败锁定
│   ├── reports.py      读取 C3 批处理结果、百分比计算
│   ├── validation.py   评分校验（只接受 Good / OK / Poor）
│   ├── storage.py      存储层（当前为 SQLite；以后可加 Firestore）
│   ├── export.py       CSV 导出
│   ├── daily.py        每日任务：按天导出、计数、写入 REPORT_DIR/日期/
│   ├── aggregate.py    与 C3 相同规则的清洗计数（纯 Python）
│   └── logging_setup.py
├── frontend/
│   ├── templates/      页面模板（partials/head.html 统一引入样式；staff/ 为后台页面）
│   └── static/
│       ├── css/theme.css  主题样式（橙色、纯色、无渐变）
│       ├── js/dashboard.js  看板图表
│       ├── vendor/chart.js/  Chart.js 4.4.5（MIT）
│       └── vendor/soft-ui-dashboard/  模板编译后的 CSS 及 MIT 许可证
├── run.py              本地启动
├── wsgi.py             生产服务器入口（gunicorn）
├── export_csv.py       导出 CSV 的命令
├── daily_job.py        自动每日任务：导出前一天 CSV、清洗计数、发布到报告页
├── hash_password.py    生成员工密码哈希
├── seed_demo.py        生成演示用合成数据（仅开发环境）
├── requirements.txt    运行依赖
├── requirements-dev.txt 测试依赖
├── Dockerfile          容器镜像（Cloud Run）
└── .env.example        环境变量示例
```

运行时生成的 `instance/`（数据库、导出文件）和 `logs/` 已被 git 忽略，不会提交。

## 本地运行（Windows PowerShell）

```powershell
cd app
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python run.py
```

打开 http://127.0.0.1:8000 。

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 问卷页面 |
| POST | `/` | 表单提交；成功 303 跳转到感谢页，非法评分返回 400 |
| GET | `/thanks/<response_id>` | 感谢页，显示回复编号 |
| POST | `/api/responses` | JSON 提交，如 `{"rating": "Good", "comment": "..."}`；成功 201，非法 400 |
| GET | `/health` | 健康检查；正常 200，存储不可用 503 |
| GET/POST | `/staff/login` | 员工登录 |
| GET | `/staff/` | 看板：指标卡、近 14 天每日趋势、评分分布 |
| GET | `/staff/report?date=` | 每日报告（默认今天），含近 7 天表格和 C3 批处理结果，可打印 |
| GET | `/staff/responses` | 记录列表，支持 `rating`、`from`、`to`（YYYY-MM-DD）、`q`（ID 片段）、`page` |
| GET | `/staff/lookup?id=` | 按完整 ID 跳到详情页 |
| GET | `/staff/responses/<response_id>` | 单条记录详情（客服查询） |
| GET | `/staff/export.csv` | 下载 CSV |
| GET | `/staff/daily/<YYYY-MM-DD>.csv` | 下载每日任务导出的当天 CSV |
| POST | `/staff/logout` | 退出登录 |

用 PowerShell 测试非法评分被拒绝：

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/responses -ContentType application/json -Body '{"rating":"Excellent"}'
```

## 员工后台

打开 http://127.0.0.1:8000/staff 。

- **本地开发**：未设置 `STAFF_USERNAME` 和 `STAFF_PASSWORD_HASH` 时，自动启用演示账号，用户名 `staff`，密码 `survey-demo`，启动日志会给出警告。只在 `APP_ENV=development` 下生效。
- **云上部署**：必须设置这两个变量，否则后台不可用。密码哈希这样生成（输入密码不回显，只输出哈希）：

```powershell
python hash_password.py
```

安全措施：密码只存哈希；会话 Cookie 为 HttpOnly、SameSite=Lax，生产环境仅限 HTTPS；表单带 CSRF 令牌；同一用户名连续失败 5 次锁定 15 分钟；查看单条记录和导出都会在日志里记录员工用户名（访问审计）。

## 看板与每日报告

- **看板**（实时数据）：总回复数、今日回复数（与昨日对比）、Good 率、Poor 率；近 14 天按评分堆叠的柱状图；全部回复的评分分布环形图。
- **每日报告**（给管理层）：选定日期的回复数和各评分占比（与前一天对比）、评分比例条、近 7 天表格；点 “Print” 可打印或另存为 PDF。
- **C3 批处理结果**：报告页右侧显示 C3 用 PySpark 清洗后的统计（读取 `C3_COUNTS_PATH` 指向的 `counts.csv`，同目录有 `summary.json` 时一并显示清洗前后的条数）。本地开发未设置时，自动读取仓库里的 `data/aggregated/c3/extended/counts.csv`。页面明确区分实时数据和批处理结果。

演示前想让图表有数据，可以生成两周的合成数据（只在开发环境可用，数据写入本地数据库）：

```powershell
python seed_demo.py
```

## 样式

基于 Soft UI Dashboard 3 v1.1.0（Creative Tim，MIT 许可），只引入编译后的 CSS，未引入模板的脚本、统计代码、图标字体和图片。`theme.css` 覆盖为橙色主题、纯色、无渐变的简约风格。

## 导出 CSV

```powershell
python export_csv.py
```

文件写到 `instance/exports/responses-<时间>.csv`，字段为 `response_id,rating,submitted_at`，与 C3 一致。也可以在员工后台点 “Export CSV” 下载。导出后手动上传到 XMDrive。

## 日志

同时输出到终端和 `logs/app.log`。每条请求记录方法、路径、状态码和耗时；提交成功记录回复编号和评分，被拒绝记录原因。评论内容和 IP 地址不写入日志（PDPA）。

## 测试

```powershell
python -m pytest ..\tests\app
```

## 部署

启动命令、端口、环境变量和健康检查见 `coordination/interfaces.md` 的 “C1 → C2” 一节。

## 自动每日任务

`daily_job.py` 每天运行一次（PythonAnywhere 的 Scheduled task，或拟议设计中由 Cloud Scheduler 触发的 Cloud Run job），无需人工操作：

1. 导出前一天（马来西亚时间）的回复到 `instance/exports/daily/responses-YYYY-MM-DD.csv`；
2. 按 C3 规则清洗计数（每个 ID 只取第一条，评分必须精确为 Good/OK/Poor）；
3. 结果写入 `instance/reports/YYYY-MM-DD/`，员工报告页自动显示该日结果，并与实时数据核对；看板显示任务是否按时完成。

```bash
python daily_job.py                    # 前一天
python daily_job.py --date 2026-11-23  # 指定日期（重跑会覆盖）
python daily_job.py --catch-up 7       # 前一天，以及近 7 天里缺失的日期
python daily_job.py --engine spark     # 改用 C3 的 PySpark 作业（需要 pyspark 和 Java）
```

默认计数引擎是纯 Python：PythonAnywhere 免费版无法运行 Spark，而且每天约 500 条回复，单进程足够。它与 PySpark 作业使用同一组参考数据测试（`tests/app/test_daily.py`），结果一致。上传 XMDrive 仍是手动步骤（作业要求的证据）；拟议的云端设计中由 Cloud Storage 存储桶替代。
