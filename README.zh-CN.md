<div align="center">
<img src="assets/logo.svg" width="96" height="96" alt="deepdive logo">

# Deepdive

### 面向 Claude Code 的结构化研究技能

[English](README.md) · **中文** · [Русский](README.md#на-русском)

</div>

---

## 这是什么

Deepdive 是一个 [Claude Code 技能](https://docs.anthropic.com/claude/docs/skills)。它把"帮我研究一下这个问题"变成一个有 <!--gen:count:phases-->13<!--/gen--> 个阶段的流程：先重新表述问题并写出假设，再由多个子代理并行检索，对来源做三角验证，最后安排对抗性审查。

研究结果是一个文件夹，一个月后回来仍然看得懂。报告里的每个论断都对应 `sources/` 中的一个来源文件和一段原文引用，`plan.md` 记录了每一步为什么这样选。

## 中文请求怎么运行

技能根据请求本身的语言确定这次运行的语言，并在 `plan.md` 第 0 节写入 `lang: zh`。之后的产物都用中文写：报告、`memo.md`、给人读的 `readout.md` 以及由它生成的页面。章节标题来自 `references/languages.md` 中的对照表，例如"原始请求"、"回答"、"建议"、"判定"。

阶段检查（gate）同时接受俄文、英文和中文三种标题，所以中文运行不会因为标题语言而被拦下。中文句子按"。！？"切分。

技能自身的说明文件（`SKILL.md` 和 `references/`）是英文的，模型读的是英文说明，写给你的是中文结果。

## 安装

```bash
git clone https://github.com/Socialpranker/deepdive.git \
  ~/.claude/skills/deepdive
```

然后在 Claude Code 会话里直接用中文提问即可，例如：

- "深入研究一下 Postgres 逻辑复制和 CDC 工具的取舍"
- "调研一下国内 SaaS 的定价方式"
- "用数据论证这个假设"

## 里面有什么

- <!--gen:count:phases-->13<!--/gen--> 个阶段，从重新表述问题到决策复盘。
- <!--gen:count:genres-->6<!--/gen--> 种报告类型：qa、explainer、decision、landscape、validation、custom。
- <!--gen:count:blocks-->106<!--/gen--> 个报告模块，每个都带模板和反面示例。
- <!--gen:count:channels-->29<!--/gen--> 个检索渠道，附带付费墙的替代路线。
- <!--gen:count:stat_sources-->460<!--/gen-->+ 个统计数据来源。
- <!--gen:count:api-->47<!--/gen-->+ 个可直接调用的 API。

详细说明见英文版 [README](README.md) 和 [Quickstart](QUICKSTART.md)。

## 许可

MIT，见 [LICENSE](LICENSE)。
