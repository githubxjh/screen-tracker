# 当前交接面板

> 最后更新：2026-04-25

## 当前阶段

**开源准备 + RFC-0001 草案阶段。** 上一阶段的 UI 视觉重设计已完成，当前重点是让项目可对外展示、收集社区反馈。

---

## 已完成

- ✅ **开源基础设施准备**：
  - MIT LICENSE
  - CONTRIBUTING.md（哲学、代码风格、文档约定）
  - `.gitignore` 更新（排除 IDE/个人/临时文件）
  - `docs/screenshot.png`（UI 实时截图）
- ✅ **README.md 全面重写**：
  - 第一性原理描述（"注意力镜子"）
  - 诚实状态评估（什么能用，什么还差）
  - UI 截图 + 架构图 + 快速启动
- ✅ **start.bat 一键启动脚本**
- ✅ **RFC-0001 草案完成**：
  - `RFC-0001-correction-memory-hybrid-ai.md`
  - 问题分析、CorrectionMemory 方案、三级分类管道、LLM 兜底设计
  - 针对社区的 6 个问题
- ✅ **STATUS.md 更新**：（已同步）

---

## 下一步（按优先级）

1. **【用户决定方向】** 是否推送到 GitHub、发起 Discussion，还是先实现起手体验改进
2. **【如果做体验改进】** start.bat 的开箱可用性打磨（安装检测、错误提示更友好）
3. **【如果做社区分享】** 创建 GitHub 仓库 → 发起 Discussion → 收集反馈
4. **【如果做功能实现】** 按 RFC-0001 实现 CorrectionMemory（`src/correction_memory.py` + 相似度引擎）

---

## 关键文件

| 文件 | 作用 |
|------|------|
| `LICENSE` | MIT 许可 |
| `CONTRIBUTING.md` | 贡献指南 |
| `RFC-0001-correction-memory-hybrid-ai.md` | CorrectionMemory + Hybrid AI RFC 草案 |
| `README.md` | ✅ 已重写：第一性原理、截图、诚实状态 |
| `docs/screenshot.png` | UI 实时截图 |
| `start.bat` | 一键启动脚本 |

---

## 容易踩的坑

- 当前截图是实时截取的，数据库中有 mock 数据和真实采集数据，在不同机器上可能显示为空
- `start.bat` 只检测了常见 Python 路径，如果用户装在奇怪路径会找不到
- README 里的 GitHub Discussion 链接是占位符——还没创建仓库
- RFC-0001 当前还是个人草案，没有经过 REVIEW_PROTOCOL.md 的评审流程——这是有意设计（先社区反馈，再正式评审）

---

## 恢复方式

下一个 AI 接手时：
1. 读 `AGENTS.md` 了解项目规则
2. 读 `STATUS.md` 了解当前现实状态
3. 读本文件了解当前阶段和中断点
4. 读 `RFC-0001-correction-memory-hybrid-ai.md` 了解当前讨论中的方向
5. 从用户决策点开始继续
