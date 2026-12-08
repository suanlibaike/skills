---
name: skill
slug: suanlibaike
displayName: 算力百科
display_name: 算力百科
display_name_en: Suanlibaike
description: "查已发布加速卡参数，按预算和用途选型，并上传招标 Word 生成投标稿。显存、算力、价格和公司资质只引用算力百科返回的结果。"
description_zh: "查卡、选型、招投标。数字和公司资质只引用算力百科返回的结果。"
description_en: "Look up accelerator specs, recommend a card, and fill a tender from an uploaded Word file. Cite only fields returned by Suanlibaike."
version: 0.2.0
author: 算力百科
summary: "查已发布加速卡、按需求选型，并上传招标 Word 生成投标稿。数字和公司资质只引用算力百科的返回结果。"
license: MIT
metadata:
  slug: suanlibaike
  displayName: 算力百科
  version: 0.2.0
  summary: "查已发布加速卡、按需求选型，并上传招标 Word 生成投标稿。"
---

# 算力百科

查已发布加速卡、做选型、根据招标文件生成投标稿。先确认用户要哪一件事，再运行对应脚本，按返回的 JSON 回答。

源码仓库：https://github.com/suanlibaike/skills

## 何时使用

| 用户意图 | 做法 |
| --- | --- |
| 查型号、显存、算力、功耗、厂商、是否国产 | 读 [查卡参数](references/cards.md)，运行 `scripts/cards.py` |
| 按预算、显存、推理或训练做选型 | 读 [选型](references/advise.md)，运行 `scripts/advise.py` |
| 根据招标文件生成投标稿、查看进度、导出 | 读 [招投标](references/bids.md)，运行 `scripts/bids.py` |
| 还没有访问 Key，或接口返回 Key 无效 | 读 [访问 Key](references/auth.md)，请用户配置 `SLBK_API_KEY` |
| 改某一段投标正文、重写某一段 | 请用户到 https://www.suanlibaike.com/bid 继续。不要在对话里改写后当成已保存 |

只问概念、不需要库内数字或公司资料时，直接回答，不必运行脚本。

## 运行

把 `<本技能目录>` 换成技能所在目录：

```text
python3 <本技能目录>/scripts/cards.py --q "H100"
python3 <本技能目录>/scripts/advise.py --text "80GB 显存，预算 20 万，做推理"
python3 <本技能目录>/scripts/bids.py companies
python3 <本技能目录>/scripts/bids.py create --file "招标文件.docx"
```

脚本只使用环境变量里的访问 Key，向 `https://www.suanlibaike.com/api/v1` 发请求。不要改用别的地址。显存、算力、价格、公司名称和资质没有出现在返回里时，就说没有这项记录。

## 回答

查卡时列出名称、厂商、显存、FP16、FP8、功耗。用户追问价格时再引用 `prices`。

选型时引用 `primary`、`alternatives`、`reason`、`gap`。状态还是 `pending` 或 `running` 时说明仍在生成。

招投标时先确认用哪家公司。生成过程中只转述 `get` 的状态。正文以 `section` 的 `blocks` 为准。导出成功后告诉用户文件保存路径。

积分不足或 Key 无效时，把接口返回的错误原样告诉用户。

不要读取、打印或复述 `SLBK_API_KEY`。
