---
name: biological-pathway-craft
description: Generate or source-preserving edit a biological mechanism/pathway diagram from papers, tables, case text, or an existing SVG. Builds an evidence-quoted biological entity/relation model with gene/protein/receptor/complex classes, explicit activation/inhibition/binding/PTM/recruitment/transport semantics, compartment and transmembrane constraints, and legend-backed numeric colour/width encodings; renders editable layered SVG; reads back arrow geometry, symbols, compartments, labels, and data scales; exports 300-dpi PNG and vector PDF. Use when asked to draw or edit a molecular mechanism, signalling pathway, receptor–cytosol–nucleus cascade, gene-regulatory network, complex, or related source-bound biological figure.
---

# 生物机制与通路图：语义模型 → 约束渲染 → 回读核验 → 合规导出

目标不是把名词连成“看起来像通路”的图，而是交付**每条边、每个区室和每种编码都可被质疑并回溯**的机制陈述。Agent 负责阅读材料与生物判断；脚本负责格式校验、确定性布局、SVG 回读与导出。全程在 `/app/work` 工作，最终产物进 `/app/output`。

先完整读取 `/input/case.json`、task.md 和真实材料，**不得按领域标签、名称或常识补造材料中不存在的关系、位置或数值**。默认契约与结果字段见 `references/output-schema.md`。

## 必须遵守的科学约束

1. **证据先于绘制**：每条 relation 必须有逐字 `evidence.quote` 和 locator；没有引文就拒画。论断只能弱于或等于原文强度。
2. **语义与几何一致**：`from`/`to` 表示语句主体/客体（“A inhibits B” ⇒ from=A, to=B），不表示布局方向。渲染后必须检查箭头尖端或抑制杠确实落在语义目标一侧。
3. **未知不猜**：方向未明用 `direction: "unknown"`，虚线、`?`、无方向端标；间接/推测证据用 `direct: false`，虚线展示。
4. **生物实体不混类**：基因、蛋白、受体、复合物、家族成员、小分子、细胞类型和过程分别写 `bio_class`。同一基因与其蛋白不得合并；同一分子在不同区室的状态用不同 id（如 ERK_C/ERK_N），并在 `synonyms`/`uncertainty` 说明。
5. **修饰不泛化**：材料明确写磷酸化、泛素化、乙酰化、甲基化时分别用 `phosphorylates`/`ubiquitinates`/`acetylates`/`methylates`，默认标签 P/Ub/Ac/Me；仅在材料未指明修饰类型时用 `modifies` + 明确 label。募集与共定位不是激活或结合。
6. **区室位置可核验**：胞外、膜、胞质、核等用 `groups[].kind` 声明；实体的 `compartment` 必须与组成员关系一致。跨膜蛋白设 `membrane_spanning: true` 且必须属于 `kind: "membrane"` 的膜带；膜 contained ≠ 普通组框包含。
7. **数字不裸画**：任何进入节点颜色或边宽的 `value` 都需数值型 `domain/range` 定义和独立 `data_evidence.quote`；未报告值为 `null`，使用 missing 色/默认宽，绝不按 0 绘制。
8. **可编辑主源唯一**：SVG 与 model.json 都是主源；结构性修改先改 model 再重渲染。禁止只改 data 属性、颜色或 SVG 文字来制造“貌似已修复”的图。

## Step 1 — 读输入并立即保底

确认 `case_id`、材料路径、图面约束、需要新建还是编辑、要求的 SVG/PNG/PDF 和 `output_contract`（可能是 dict、list 或缺省）。

立即生成契约-shaped result.json 保底：所有契约字段顶层存在、未产出字段显式 null + `null_reasons`、`status: "running"`：

```bash
python /skills/weekly-skill/scripts/init_result.py \
  --case /input/case.json --work /app/work --output /app/output
```

脚本不可用时由 Agent 按同结构手写，保底不等待渲染。材料缺失或 case 不可读也保持该文件，写清失败原因。

## Step 2 — 解析材料，建立定位索引

```bash
python /skills/weekly-skill/scripts/parse_sources.py \
  --input <材料文件或目录> --out /app/work/materials_index.json
```

读回文件 sha256、页文本、章节和图表位置。引文必须从解析结果逐字复制（只可修 PDF 换行）。figure03 等主图对应的主要生物学原文优先于二手综述；材料明确提供的源数据表优先于从最终图片猜数。

扫描件文字过少 → OCR 后重跑；仍不可读 → 仅使用可读材料并在 result.json 标出缺口。不得用模糊视觉印象补数值。

## Step 3 — Agent 抽取生物实体、关系与图面约束

不要交给模板或命名关键词脚本代替判断。按 `references/model-schema.md` 建立 model.json，并按需参考 `references/biological-rules.md`。

- 每个实体：稳定 id、源文 `label`、功能性 `type`、`bio_class`、evidence；有材料依据时补 `authoritative_id`、`synonyms`、`compartment`。
- 每条关系：id、from、to、受控 type、direction、`direct`、evidence；修饰/转运加 label。
- 每个区室或复合物组：id、label、kind、members、evidence。`complex` 是复合物；`extracellular/membrane/cytoplasm/nucleus/organelle/cell/tissue` 是区室，二者不能混用。
- 明确受体—胞内—核内层级时，用实体 `rank` 辅助布局（0 胞外、1 膜、2+ 胞内）。rank 只是图面约束，不能改变 from/to 语义；反馈边允许逆势返回。
- 分支、反馈环、并行模块全覆盖；无法用引文支持的常见连接单独列为 uncertainty，不画成已证实关系。

## Step 4 — 定义数据编码与图例，画前校验

只有材料真有数值时才加：

```json
"encoding": {
  "node_fill": {"label": "log2 fold change", "domain": [-1, 1],
                "colors": ["#2166AC", "#F7F7F7", "#B2182B"],
                "missing": "#E5E7EB", "unit": "log2FC"},
  "edge_width": {"label": "evidence confidence", "domain": [0, 1],
                 "range": [1.0, 4.0]}
}
```

实体/关系上的 `value` 与对应 `data_evidence` 分开记录：前者证明实体/关系存在，后者证明这个数值与单位。颜色用 2 或 3 个色标，3 色 scale 的中点是 domain 中点；域外值只钳制且必须报告 warning，不能隐藏。只有节点填充色与边宽两个受控通道；节点大小、形状等未定义编码不得擅自赋予数据含义。

画前运行：

```bash
python /skills/weekly-skill/scripts/model_check.py /app/work/model.json
```

error 必须修复。`direction_uncertain`、`cycle_in_rank_graph`、`value_outside_domain` 等 warning 是可合法存在的科学/布局状态，必须保留进报告，不得靠编造消除。

## Step 5 — 渲染可编辑分层 SVG

```bash
python /skills/weekly-skill/scripts/make_schematic.py /app/work/model.json \
  -o /app/work/figure.svg --report /app/work/layout.json
```

输出 `node-*`、`edge-*`、`group-*`、`legend` 分组，元素带实体类别、关系语义和 `data-evidence-*`/`data-value-evidence-*`。布局采用最长路径分层并应用显式 rank；反馈环仅从 rank 计算中排除，不删边。膜渲染为跨膜蛋白穿过的膜带，而非把整个受体当胞内节点包围。画布不足时加宽，不裁剪。

## Step 6 — 回读、修复并导出

```bash
python /skills/weekly-skill/scripts/verify_svg.py \
  /app/work/model.json /app/work/figure.svg --out /app/work/verify.json
```

逐项检查：entity/relation 覆盖、生物类别、端标语义、箭头几何方向、组框/跨膜位置、文本适配、节点与组框无歧义重叠、关系图例、数据颜色和线宽是否按同一 scale 生成。fail=0 才可记 complete；warn 要如实列出。若失败，修模型后重渲染，不能手改结果骗检查。

目检 PNG，尤其检查膜名称、分组名称、长标签和密集分支的可读性。自动检查通过不替代目检。

通过后导出：

```bash
python /skills/weekly-skill/scripts/export_svg.py /app/work/figure.svg \
  -o /app/output --pdf
```

交付 figure.svg、model.json、300dpi PNG 和矢量 PDF，并保留导出报告中的尺寸、DPI、白底、PDF 可选文字与后端降级记录。把 SVG、model.json 也复制进 `/app/output`。

## Step 7 — 填结果契约并最终复核

按 output_contract 和 `references/output-schema.md` 填 result.json：editable_source、exported_artifacts、rendered_preview、entity_relation_table、verification_report、sources 以及 case 自有字段。包括 layout/verify/export 报告、来源版本与 sha256、uncertainty、change_records；未产出项保持 null + 原因。

```bash
python /skills/weekly-skill/scripts/check_result.py \
  --result /app/output/result.json --case /input/case.json
```

最后抽查至少 3 个节点、3 条边和每个编码通道：SVG 引文确实命中材料定位，箭头和区室与材料一致，图例与 scale 一致。未完成或仅有部分证据时标 partial，不将 verify/export pass 当成“科学判断绝对正确”的证明。

## Source-preserving 编辑已有 SVG

- 局部编辑（标签、未编码颜色、边类型/标签、标题、无依赖元素删除）：写 edits JSON，使用 `edit_svg.py`。每个操作必须给 reason；报告 `preserved.ok` 证明未动元素不变。
- **数据编码节点禁止手工 set_node_color**：先改 model.json 的 value/scale 再重渲染。修改边类型时同步改标签，避免 P/Ub 残留。
- 结构编辑（增删节点/边、改方向、改归属/跨膜位置）：重建或修改 model.json 后完整渲染和核验；不得原地翻转端标而不重路由。
- 外来无 data 属性 SVG：根据原材料重建模型，不臆造源。保留原文件、编辑原因和导出记录。

```bash
python /skills/weekly-skill/scripts/edit_svg.py figure.svg edits.json -o figure_edited.svg
```

## 失败处理

| 情况 | 处置 |
|-|-|
| 基因/蛋白同义或旧名 | 依原文区分 bio_class；权威 ID 无来源时不填；合并/保留决策写 uncertainty |
| 方向缺失 | unknown + `?`；不凭典型通路常识补箭头 |
| 关系只有间接证据 | direct=false、虚线；不升级成直接因果 |
| 区室冲突 | 保留有明确材料依据的位置，冲突双方定位进 uncertainty；仍冲突则 partial |
| 数值有值但无 data_evidence | model_check error，先回源补证据，不接受目测图色反推 |
| 扫描件、缺图或公式 | OCR/图表工具可读多少用多少；不可验证部分 null + 原因 |
| 元素过密 | 增大画布或拆成有明确关系的子图，绝不通过缩小到不可读来塞下 |
| 导出后端失败 | 自动降级且记录；PDF 若只能光栅或失败，status=partial，不声称矢量 |

## 适用边界与示例

本 Skill 不代替统计方法选择、差异分析、实验设计或权威数据库检索；不把关联、预测或家族共识画成已证实的分子机制。统计图的数值计算不属于本 Skill，值到通路编码的一致性属于本 Skill。

最小调用示例和真实开放论文衍生示例见 `/skills/weekly-skill/examples/README.md`；`multilevel-rtk` 是**明确标注的非真实合成接口夹具**，用于演示膜/区室/PTM/反馈/未知方向/编码，其余是标注为示例的论文衍生材料，均非正式案例结果。
