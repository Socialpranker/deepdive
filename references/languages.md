# Run languages

The skill's instructions are in English. A run is written in the language of the user's request: Russian (`ru`), English (`en`) or Chinese (`zh`). Read this file at Phase 1 of every run, and again at step 6.9.

## Choosing the run language

1. Take the language of the request as the user wrote it. A Russian request with English terms in it is a Russian run; a request in Chinese characters is `zh`, simplified or traditional alike.
2. The user can override it in words ("answer in English", «отчёт по-русски», "用中文写"); the override wins.
3. A language other than these three: write the run in English and say so in one line before Phase 3.
4. Write the result as `lang: ru|en|zh` on its own line in `plan.md` §0, right above the "Request verbatim" block. Every script reads it from there (`scripts/i18n.py`). With it, the gates hold the headings below to that language: a heading from another column is an error. Without it they guess the language from the text, accept a heading in any of the three and warn.

## What goes in the run language

In the run language: the technical report, `memo.md`, `readout.md`, the HTML/PDF, the questions in Phase 8, `application.md`, and the 5–8 line summary at Finish-up.

Not translated: quotes in `sources/` and `evidence/` stay in the source's own language; the file names, CSV columns, ledger codes (`C12`, `[s07]`), statuses (`supported`, `contested`), `root:` and other machine fields stay as the templates spell them. In the report a quote in another language gets a translation next to it in the run language, marked as a translation.

## Headings

Write the first column of your language exactly. The gates in `validate_phases.py`, `blocked_report.py` and the builders match these strings; a heading in another wording is a missing heading. The table is the same data as `HEADINGS` in `scripts/i18n.py`.

| Key | ru | en | zh |
|---|---|---|---|
| request_verbatim | Запрос дословно | Request verbatim | 原始请求 |
| answer | Ответ | Answer | 回答 |
| recommendation | Рекомендация | Recommendation | 推荐 |
| adversarial_review | Adversarial review | Adversarial review | 对抗审查 |
| source_card | Разбор | Analysis | 分析 |
| not_opened (line marker) | Не открылось: | Not opened: | 未能打开： |
| found | Что нашлось | What was found | 找到了什么 |
| do | Делать | Do | 应做 |
| dont | Не делать | Don't | 不应做 |
| what_changes_decision | Что поменяет решение | What would change the decision | 什么会改变决策 |
| unknowns | Чего не знаем | What we don't know | 尚不清楚的 |
| against | Что говорит против | What argues against | 反方论据 |
| glossary | Словарь | Glossary | 术语表 |
| options | Варианты | Options | 选项 |
| map | Карта | Map | 格局图 |
| white_space | Где пусто | White space | 空白地带 |
| what_is_changing | Что меняется | What is changing | 正在发生的变化 |
| args_for | Доводы за | Arguments for | 支持论据 |
| args_against | Доводы против | Arguments against | 反对论据 |
| what_changes_verdict | Что изменило бы вердикт | What would change the verdict | 什么会改变结论 |
| how_it_works | Как устроено | How it works | 工作原理 |
| common_confusions | Где обычно путают | Common confusions | 常见误解 |
| questions | Вопросы | Questions | 问题 |
| findings | Находки | Findings | 发现 |
| open_questions | Открытые вопросы | Open Questions | 开放问题 |

Also accepted, so that older runs still pass: `TL;DR` for the answer in English, `结论` in Chinese, `Рекомендации`, `Ремедиация` / `Remediation` / `Red team` / `整改` for the review section, and `Open Questions` in a Russian run.

## Card labels in readout.md

The builder numbers the cards and prints these labels itself ("Option 1", "Against 2"). A heading in `readout.md` holds only the statement; a label typed in front of it is cut off.

| Key | ru | en | zh |
|---|---|---|---|
| option | Вариант | Option | 选项 |
| player | Игрок | Player | 参与者 |
| for | За | For | 支持 |
| against | Против | Against | 反对 |
| question | Вопрос | Question | 问题 |
| finding | Находка | Finding | 发现 |

## Words the gates look for

These are in `WORDS` in `scripts/i18n.py`; write them in your language where the instructions ask for them.

- Hypothesis table header: `| Гипотеза | Вердикт | Опора |`, `| Hypothesis | Verdict | Support |`, `| 假设 | 判定 | 依据 |`. Areas of a map: `| Область | Статус | Опора |`, `| Area | Status | Support |`, `| 领域 | 状态 | 依据 |`.
- The last line of the "Answer" in `readout.md`: «Уверенность: высокая | средняя | низкая, потому что …», "Confidence: high | medium | low, because …", "置信度：高 | 中 | 低，因为…".
- A plan row or a table row with nothing found says «искали, не нашли», "searched, nothing found", "未找到".
- A default pick in the answer is named as one: «по умолчанию берите X», "go with X by default", "默认选 X". A condition that flips it starts with «если», "if/unless/when", "如果/除非".
- A `quota_waiver:` line in `plan.md` never gives money as the reason; the gate rejects «бюджет», "budget", "cost", "预算", "成本" there.
- A table column or row that answers yes or no becomes circles on the page when every cell holds one of these words alone: «да», «есть» / «частично» / «нет» / «не указано», «неизвестно»; "yes" / "partly", "partial" / "no" / "not stated", "unknown"; "是", "有" / "部分" / "否", "无" / "未说明", "未知" (`TEXT` in `scripts/readout_page.py`).
- An appendix that overrides the text says so: «поправки ниже имеют приоритет над текстом», "the corrections below take precedence over the text", "以下更正为准".

## Chinese text

Sentences end at 。！？ with no space after them; the scripts split there. Numbers use Arabic digits; 万 and 亿 are fine in prose (`1.2亿`), and `numbers.csv` holds the plain value. Percentage points are 个百分点. Use full-width punctuation in Chinese sentences and ASCII inside code and file names.

## Step 6.9: plain-language pass

For a Russian run use the `humanizer-ru` skill if it is installed. For English and Chinese runs, and for Russian without that skill, go through `readout.md` with this list and fix each hit:

1. Every term is explained where it first appears, for a reader who has not seen the report.
2. Each paragraph says one thing and opens with it; no paragraph opens with a throat-clearing phrase ("It is worth noting", "值得注意的是").
3. No ledger codes, file names or English jargon left in a Russian or Chinese text where a plain word exists.
4. No stacked hedges ("may potentially", "可能或许"); one qualifier, placed where the doubt is.
5. No promotional words ("robust", "seamless", "game-changing", "强大的", "颠覆性").
6. No lists of three adjectives or triads built for rhythm; no closing summary that repeats the paragraph.
7. Numbers keep their unit, date and source as in the report; rounding does not change their meaning.
8. Read the answer section aloud: if a colleague would not say it that way, rewrite it.
