# Member 2 LaTeX 论文版

主文件：latex/main.tex。正文、标题、引用和三线表全部为黑色；架构图由 TikZ 绘制。

本目录维护 A-II、B-II 的论文源码。B-II 及架构图已与 B-I 的 Firestore 选型和 C-I 部署计划对齐。
2026-12-03 修订：正文（不含表格、图、题注、参考文献）A-II 254 词、B-II 455 词，合计 709，符合 700 的分工目标；标题另计 10 词。B-II 补充了服务模型与部署模型各自的对比、三个数据角色与 GFS/MapReduce/Bigtable 的对应、实例上限、使用指标、PDPA 措施，并与已实现的每日任务（`app/daily_job.py`）对齐；架构图批处理节点改为 `daily_job.py`。word-count.json、verification.json 及 diagrams/member2 下的 PDF/PNG 仍是上一版构建的记录，重新编译后需更新。

latex/rubric-check.tex 是逐项评分要求核对与团队依赖说明，可单独编译；latex/source-register.tex 登记版本、区域、GA 状态、查阅日期和官方依据。这两份属于工作核对资料，不并入论文正文。

Humanizer v3.1.0 复核记录对应前版。Firestore 修订核对了存储、数据流、权限、容量假设和引用。

Firestore、Cloud Run 和按日导出属于拟议生产方案。现有验证环境使用 PythonAnywhere 和 SQLite。课程原文禁止 AI 生成文本，包括改写，请按课程规定使用。

从 `latex/` 目录编译 `main.tex`，或在 [小组合稿](../main.tex) 中查看。计数及校验 JSON 记录上一次构建。
