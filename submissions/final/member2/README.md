# Member 2 LaTeX 论文版

主文件：latex/main.tex。正文、标题、引用和三线表全部为黑色；架构图由 TikZ 绘制。

本目录维护 A-II、B-II 的论文源码。B-II 及架构图已与 B-I 的 Firestore 选型和 C-I 部署计划对齐。
按作业第 5 页排除表格正文与参考文献后，保守源文件计数 670，不超过 700；此口径额外计入标题、表格题注、图注、图中文字、引用数字及页码。PDF 计数构建提取为 531，完整 PDF（连表格正文与完整参考文献）为 831。使用较大的源文件结果作为限额依据，详见 word-count.json。

latex/rubric-check.tex 是逐项评分要求核对与团队依赖说明，可单独编译；latex/source-register.tex 登记版本、区域、GA 状态、查阅日期和官方依据。这两份属于工作核对资料，不并入论文正文。

Humanizer v3.1.0 复核记录对应前版。Firestore 修订核对了存储、数据流、权限、容量假设和引用。

Firestore、Cloud Run 和按日导出属于拟议生产方案。现有验证环境使用 PythonAnywhere 和 SQLite。课程原文禁止 AI 生成文本，包括改写，请按课程规定使用。

从 `latex/` 目录编译 `main.tex`，或在 [小组合稿](../main.tex) 中查看。计数及校验 JSON 记录上一次构建。
