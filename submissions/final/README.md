# Group 12 论文 LaTeX 源码

小组合稿入口为 [main.tex](main.tex)，按 A-I、A-II、A-III、B-I、B-II、C-I、C-II 的顺序载入章节。每位成员也有可单独编译的入口。

| 成员 | 范围 | 独立入口 | 正文源码 |
|---|---|---|---|
| Li Jingqi | A-I、B-I | [Member 1](member1/main.tex) | [A-I](../../docs/A1-cloud-concepts/report.tex)、[B-I](../../docs/B1-platform-comparison/report.tex) |
| Fan Li | A-II、B-II | [Member 2](member2/latex/main.tex) | [A-II](member2/latex/sections/a2.tex)、[B-II](member2/latex/sections/b2.tex)、[架构图 TikZ](member2/latex/figures/architecture.tikz) |
| Wang Zhaoyang | A-III、C3 | [Member 3](member3/main.tex) | [A-III](../../docs/A3-foundational-systems/report.tex)、[C-II](../../docs/C3-data-processing/report.tex)、[C-II 复现与证据](../../docs/C3-data-processing/appendix.tex) |
| Cheng Shaozhe | C1 | [Member 4](member4/main.tex) | [C-I 原型](../../docs/C1-system-implementation/report.tex) |
| Zhu Changxu | C2 | [Member 5](member5/main.tex) | [C-I 部署](../../docs/C2-cloud-deployment/report.tex) |

从入口所在目录运行两次 `pdflatex -interaction=nonstopmode -halt-on-error main.tex`。合稿直接读取表中的章节。请在章节源码中编辑，并保留仓库目录结构，以便加载图和引用。

当前合稿沿用各成员的现有文稿。定稿时统一引用与图表编号，核对 2,250–2,750 词的正文范围，在封面后放签名贡献表、末尾放评分表，并补齐实验证据。课程规定最终提交文件名为 `Group 12_ASG_SWE309.pdf`。代码 ZIP 可选，且应与论文版本一致。

定稿说明：学号（`student-ids.tex`）和课程评分表（`marking-rubric.pdf`，作业说明 Appendix 1）只放在本地，不上传公开仓库；两个文件放在 `main.tex` 同一目录下编译时会自动加入。证据按作业 Deliverable 2 放在附录 A–D（含操作步骤）。
