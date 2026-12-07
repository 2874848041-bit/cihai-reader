# 扩充书目任务书（新增中国典籍 + 世界名著）

工作目录：`/Users/funyard/WorkBuddy/2026-12-07-12-04-06/cet4app`

## 背景

App 的「阅读」模块已有 50 本书（英文原文 + 中文译文，译文由多个 Agent 正在并行翻译，
写入 `gen/tr_*.txt`）。现在要**新增书目**，且**绝对不能破坏已有书籍和已有译文**。

## 一、要新增的书

### A. 中国典籍（中文直接用原文，不需要翻译）

原文与英译本都已下载在 `/tmp/gut/`：

| bookid | 中文名 | 英文名 | 中文原文 | 英译本 | 结构 |
|---|---|---|---|---|---|
| analects | 论语 | The Analects of Confucius | 23839.txt | analects.txt（Legge 译，PG 3330） | 20 篇，篇内编号章节 |
| taote | 道德经 | Tao Te Ching | 7337.txt | taote.txt（Legge 译，PG 216） | 81 章 |
| artwar | 孙子兵法 | The Art of War | 23864.txt | artwar.txt（Giles 译，PG 132） | 13 篇 |

**对齐要求（关键）**：
- 以「章」或「篇」为对齐单位：**英文一段 = 中文一段**，段数必须完全一致。
- 中文用古籍原文（繁体可，原貌优先；不要自己改写、不要加注释、不要翻译成白话）。
- 英文用古登堡英译本原文。
- 每本书的每个对齐单位作为一个段落（paragraph）；短篇型（kind='short'）或长篇型
  （kind='novel'，以「篇」为章）都可以，你判断哪种更合适：
  - 论语：建议 novel，20 篇 = 20 章，每章内每小节一段
  - 道德经：建议 novel，81 章
  - 孙子兵法：建议 novel，13 篇
- 英文段落过长（超过 110 词）时可按句子切分，但**切分后中文也要相应切分**，
  保证段数一致。若难以保证，就整章作为一段（App 支持长段落）。
- 英文里的编者注、导言、版权声明、目录**不要**收录。

### B. 世界名著（英文公版译本，中文后续由翻译 Agent 补）

已下载在 `/tmp/gut/`：

| bookid | 中文名 | 英文名 | 作者 | 来源文件 |
|---|---|---|---|---|
| anna | 安娜·卡列尼娜 | Anna Karenina | Leo Tolstoy | 1399.txt |
| crime | 罪与罚 | Crime and Punishment | Fyodor Dostoevsky | 2554.txt |
| miserables | 悲惨世界 | Les Misérables | Victor Hugo | 135.txt |
| monte_cristo | 基督山伯爵 | The Count of Monte Cristo | Alexandre Dumas | 1184.txt |
| bovary | 包法利夫人 | Madame Bovary | Gustave Flaubert | 2413.txt |
| metamorphosis | 变形记 | The Metamorphosis | Franz Kafka | 5200.txt |
| quixote | 堂吉诃德 | Don Quixote | Miguel de Cervantes | 996.txt |
| odyssey | 奥德赛 | The Odyssey | Homer | 1727.txt |
| gitanjali | 吉檀迦利 | Gitanjali | Rabindranath Tagore | 7164.txt |

**要求**：按现有 `extract_books.py` 的 `NOVELS` 逻辑解析（章标题正则 + minline 跳过目录），
每本都要先探测真实章节结构再定正则；`zh` 留空（待翻译）。

## 二、实现方式（必须增量，不能覆盖）

**严禁重跑会覆盖全量的流程**。现有 `extract_books.py` 会重写 `app/books.js` 和
`app/chapters/*.js`（把 zh 清空），而 `merge_tr.py --write` 目前会因部分单元未译完而拒绝写入，
所以**不能**用「重跑 extract + merge」的方式加书。

请写一个新脚本 `add_books.py`，做**增量添加**：

1. 解析新书，生成与 `data/books_en.json` 同结构的数据（典籍带 `zh` 字段）。
2. **追加**到 `data/books_en.json`（保留原有 50 本不动）。
3. **增量写入** `app/books.js`：
   - `window.CET4_BOOKS` 索引数组追加新书条目（字段与现有一致：
     id / zh / en / author / kind / ch / paras / words / tr / titles）
   - `window.CET4_SHORT` 追加新短篇数据（若 kind='short'）
   - 典籍的 `tr` 字段填已译段数（= 段落数，因为中文原文直接内置）
4. **只写新书的章节文件** `app/chapters/<id>_<n>.js`，格式与现有一致：
   `window.__CH&&window.__CH("<id>",<n>,{"t":...,"paras":[...],"zh":[...]});`
   典籍的 `zh` 直接填中文原文。
5. 同步改 `merge_tr.py` 与 `tr_tool.py`：
   - 读 `data/books_en.json` 时，若某单元有内置 `zh`（典籍），视为**已译**：
     `tr_tool.py list/status/check` 不把它列为待翻译；`merge_tr.py --write` 写入时保留其内置 zh。
   - 现有的 `gen/tr_*.txt` 逻辑保持不变。

## 三、验收标准

1. `python3 add_books.py` 成功，新书全部出现在 `app/books.js` 索引里。
2. **回归检查**：原有 50 本书的索引条目、章节文件、`gen/tr_*.txt` 一个字节都不能变。
   请用 `git status`（若非 git 仓库，就先备份再 diff）确认只新增/修改了预期文件。
3. `python3 tr_tool.py status` 的总段落数包含新书，且典籍计入"已译"。
4. 抽查典籍：随机挑 3 个章，核对中英确实对应同一章（不要出现张冠李戴）。
5. 用 node 跑一个最小校验：加载 `app/books.js`、`app/chapters/<新书>_1.js`，
   确认每章 `paras.length === zh.length`（典籍）或 `zh` 为空数组（世界名著）。
6. 世界名著的段落数、章节数要合理（不要把目录、版权页、编者导言收进来）。

## 四、禁止

- 不要动 `gen/tr_*.txt`、`gen/gloss/`、`gen/tmp/`（翻译 Agent 正在写）
- 不要修改 `app/index.html`
- 不要运行 `build_single.py`、不要发布
- 不要删除任何已有文件

## 五、汇报

完成后汇报：新增了哪些书、各自章节数与段落数、典籍中英对齐抽查结果、
回归检查结论、有无卡住的地方。
