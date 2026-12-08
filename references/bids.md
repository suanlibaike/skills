# 招投标

脚本：`scripts/bids.py`。上传可编辑的 Word 招标文件，由网站流水线生成投标稿。公司名称、资质、人员和报价只来自用户在网站保存的企业知识库，以及招标文件里读到的内容。知识库没有的项保持空白，不要编造。

生成成功扣 20 网站积分。同一份文件再生成不重复扣。创建前会检查余额。逐段改写、重写某一段仍在网站 AI 招投标里做，本脚本不改已生成的段落。

## 命令

先看有哪些公司。没有公司时请用户到 https://www.suanlibaike.com/bid/company 补齐，不要在对话里收集证照号再写进命令。

```text
python3 <本技能目录>/scripts/bids.py companies
python3 <本技能目录>/scripts/bids.py create --file "招标文件.docx"
python3 <本技能目录>/scripts/bids.py create --file "招标文件.docx" --company-id 12
python3 <本技能目录>/scripts/bids.py create --file "招标文件.docx" --company-id none
python3 <本技能目录>/scripts/bids.py get --id 8
python3 <本技能目录>/scripts/bids.py section --id 8 --section 章节id
python3 <本技能目录>/scripts/bids.py export --id 8 --out "投标文件.docx"
```

| 参数 | 含义 |
| --- | --- |
| `--file` | Word 文件，`.docx` 或 `.doc`。可重复，最多 6 个 |
| `--company-id` | 企业知识库里的公司编号。不写则用默认公司。`none` 表示不套用公司资料 |
| `--template-id` | 可选，用户已有的投标模板编号 |
| `--id` | 任务编号 |
| `--section` | `get` 返回的章节 `id` |
| `--out` | 导出的 docx 保存路径。不写则用接口给出的文件名，写在当前目录 |

`create` 提交后立即返回，状态一般是 `fill_running`。用 `get` 看进度，直到 `fill_ready` 或 `fill_failed`。不要在 `fill_running` 时编造章节正文。

## 返回

`companies` 只有编号、名称、是否默认、资料份数和缺了哪些项，没有证照原文。

`get` 里引用 `status`、`filename`、`facts`、`sections`、`company`、`charged`、`error`。章节正文用 `section` 返回的 `blocks`，其中段落文字在 `text`。`export` 成功时标准输出只有保存路径和字节数，不要把文件内容贴进对话。

扫描件或几乎没有文字的 Word 会被拒绝。积分不足、文件过大、同时生成超过 3 份时，把标准错误里的原因告诉用户。
