# 查卡参数

脚本：`scripts/cards.py`。查询已发布加速卡。有结果扣 1 网站积分，同一筛选再查不重复扣。条数变化不算新的筛选。

## 参数

至少填写一项。

| 参数 | 含义 |
| --- | --- |
| `--q` | 型号或关键词，例如 `H100`、`昇腾 910B` |
| `--domestic` | `1` 只要国产卡，`0` 只要非国产 |
| `--memory-gb-min` | 显存下限，单位 GB |
| `--fp16-min` | FP16 下限，单位 TFLOPS |
| `--fp8-min` | FP8 下限，单位 TFLOPS |
| `--vendor` | 厂商，例如 `NVIDIA`、`华为昇腾` |
| `--limit` | 返回条数，1 到 50，默认 20 |

## 返回

标准输出是接口 JSON。回答时只使用这些字段：

| 字段 | 含义 |
| --- | --- |
| `cards[].name` | 卡名 |
| `cards[].vendor` | 厂商 |
| `cards[].is_domestic` | 是否国产 |
| `cards[].memory_gb` | 显存 GB |
| `cards[].fp16_tflops` | FP16 |
| `cards[].fp8_tflops` | FP8 |
| `cards[].int8_tops` | INT8 |
| `cards[].tdp_w` | 功耗 W |
| `cards[].summary` | 简介 |
| `cards[].attrs` | 参数表，含 `field_label` 与 `field_value` |
| `cards[].prices` | 库内价格。用户没问价格时不必展开 |
| `total` | 命中总数。大于本次 `cards` 长度时还有下一页 |
| `charged` | 这次是否新扣了积分 |
| `suggestions` | 没有命中时的相近卡名 |

`memory_gb`、`fp16_tflops`、`fp8_tflops` 为空表示库里没有这项，回答时说明没有记录，不要补一个数。

错误在标准错误输出，常见为未配置 Key、缺少筛选条件、访问 Key 无效、积分不足。
