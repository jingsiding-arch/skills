# Chinese-medicine / TCM terms that ASR commonly mangles

For zh talking-head videos on TCM (补肾, 中医, 体质, 养生), faster-whisper frequently
transcribes formula names, herb names, and physician names as homophones. Restore them
with a context-aware pass instead of quoting the raw ASR output.

## Formula / pill names (方剂)
| ASR (wrong) | Correct |
|---|---|
| 肾气完 / 肾气丸 | 肾气丸 |
| 左归完 / 左归丸 | 左归丸 |
| 右归完 / 右归丸 | 右归丸 |
| 六位地黄完 / 六味地黄丸 | 六味地黄丸 |
| 度众 | 杜仲 |

## Herbs / materia medica (药材)
| ASR (wrong) | Correct |
|---|---|
| 黄金 (in 补肾 context) | 黄精 |
| 熟地 / 熟地黄 | 熟地黄 (熟地 is acceptable shorthand) |
| 龟甲胶 / 鹿角胶 | 龟甲胶 / 鹿角胶 (usually transcribed correctly) |
| 人参 | 人参 (usually correct) |

## People / source texts
| ASR (wrong) | Correct |
|---|---|
| 张景悦 / 张景岳 | 张景岳 (明代医家, 《景岳全书》) |

## Concepts
| ASR (wrong) | Correct |
|---|---|
| 弃有于精不足 (garbled) | 气有余而精不足 |
| 肚子生羊 / 肚子生气 | 动则生阳 / 动则生气 (活动使阳气/气生化) |

## Method
1. Transcribe with ASR first (gives timing + spoken continuity).
2. Read the full transcript once for TCM context (补肾/肾虚/精血/气).
3. Replace formula and herb names using the table above + domain knowledge.
4. Mark the summary as "ASR整理版, 药名已按上下文校正, 非逐字原文".

No OCR is possible on these pure talking-head videos (no hardcoded subtitles), so the
terminology pass is the only recovery path — don't skip it.
