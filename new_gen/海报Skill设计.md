# 海报生成 Skill 落地设计（无 Playwright 版）

> 目标：把银行宣传海报做成**可版本化、可回归、可审计**的生成流程，让非设计人员稳定产出**既有设计感、又符合行内 VI 与合规要求**的成品。
> 技术结论：不依赖 Playwright / 浏览器，改用**声明式 JSON 布局 + Pillow 精准渲染**，配 `qrcode` 生成二维码、`fitz` 渲染矢量 SVG Logo、`reportlab` 导出 PDF。
> 设计立场：**合规与设计感不冲突**。设计感不靠「让 AI 自由画图」，也不靠「每张手工出图」，而是靠**设计师把有设计感的版式、主视觉风格、视觉系统一次性做成可复用资产**，AI 在资产库内按内容挑选与组合。
> 设计哲学沿用本项目已验证的原则：**AI 起草、代码裁决、人拍板；把判断变成资产；无依据不产出；软约束不算不变量**。

---

## 一、为什么不用 Playwright 也能做到「精准排版」

原方案的「HTML/CSS + 无头浏览器」本质是**声明式布局 + 浏览器排版引擎**。在不能装浏览器的环境里，用「声明式 JSON 布局 + Pillow 排版引擎」等价替代：

| 原方案 | 本方案 | 说明 |
|---|---|---|
| HTML/CSS 布局模板 | `templates/*.json` 布局模板 | 坐标/安全边距/字号/对齐全部声明化，可 diff、可回归 |
| 浏览器文本测量与换行 | Pillow `textbbox` 测量 + 按宽折行 + 自动缩字号 | 中文精确测量，杜绝溢出 |
| Playwright 截图 PNG | Pillow 直接输出高清 PNG | 1080×1920 / 公众号首图 / A4 一键适配 |
| 另存 PDF | `reportlab` 合成 PDF（同布局） | 打印版需要时生成 |
| `<img src=logo.svg>` | `fitz` 将 SVG Logo 渲染为高分辨率透明 PNG | 矢量源不重绘、不失真 |
| 前端二维码 | `qrcode` 库动态生成 | 可按尺寸校验最小物理大小 |

渲染链路更短、零浏览器依赖、确定性更强；缺点是复杂动效 CSS 不适用——而银行海报本就不需要动效。

### 设计感如何被工程化（不牺牲合规）

「有设计感」并非只能靠设计师逐张手工出图，可拆成四类可沉淀的资产：

| 设计感来源 | 资产化方式 | 产出者 |
|---|---|---|
| **版式骨架** | 10+ 套经设计师手工打磨的「版式原型库」（居中焦点 / 左右分栏 / 斜切构图 / 杂志排版 / 大数字强调 / 留白极简 / 卡片网格…），按活动调性分类，每套含对齐网格与留白比例 | 设计师一次性设计、版本化维护 |
| **主视觉插画** | 海报约 70% 观感来自主视觉与留白关系；用 ComfyUI 生成**无文字高质量主视觉**（风格 prompt + 构图/留白约束），每期不同 | 生图模型 / 版权图库 |
| **视觉系统（设计 token）** | 多套配色方案、字号张力（超大标题 vs 极小注释）、字重、留白比例、装饰元素（线条/色块/渐变蒙层）做成主题变体，按调性选用 | 设计师预设 |
| **排版节奏** | 对齐网格、三分法/黄金比定位、留白占比、蒙层透明度沉淀为模板参数，代码确定性执行 | 代码 |

**分工变化**：设计师不再逐张出图，而是设计并迭代「原型库 + token + 主视觉风格库」；AI 在划定骨架内挑选组合、填槽位、配色微调；**旗舰活动**走「设计师定制版式」通道，定稿后**回灌原型库**供后续复用。这样设计感来自资产库的质量与数量，而非每次自由发挥。

---

## 二、Skill 目录结构

```text
.claude/skills/poster/
├── SKILL.md                        # 用法、槽位契约、门禁与审批
├── scripts/
│   ├── poster.py                   # CLI 唯一入口：render / check / preview / templates
│   ├── layout.py                   # 模板加载、槽位解析、文本测量、折行与自动缩放
│   ├── render.py                   # Pillow 渲染：背景→蒙层→Logo→标题/数据→二维码→页脚
│   ├── compliance.py               # 违禁词、免责声明匹配、数字出处、VI/对比度门禁
│   ├── assets.py                   # 字体(含授权标签)、SVG Logo(fitz)、二维码(qrcode)、底图库(含授权)
│   ├── qc.py                       # 确定性视觉自检 + 可选 VLM 质检钩子
│   └── audit.py                    # 生成清单：版本/底图来源/字体授权/审批人/确认原话
├── templates/                      # 版式原型库（设计师打磨、可回灌扩充）
│   ├── archetypes.json             # 原型索引：id/调性/适用尺寸/主视觉留白位
│   ├── center_focus.json           # 居中焦点（大数字/主视觉居中）
│   ├── split_columns.json          # 左右分栏（左图右文 / 左文右图）
│   ├── diagonal.json               # 斜切构图（国潮/活动）
│   ├── editorial.json              # 杂志排版（大标题+留白+分栏正文）
│   ├── card_grid.json              # 卡片网格（多利益点/科普）
│   ├── minimal_whitespace.json     # 留白极简（高端理财）
│   └── ...                         # 持续扩充，旗舰定制稿回灌为新原型
├── tokens/
│   └── visual.json                 # 设计 token：多套配色/字号张力/字重/留白/装饰/适老档
├── config/
│   ├── vi.json                     # Logo、安全边距、字号下限、字体授权、免责声明模板
│   ├── forbidden.json              # 极限词/违禁词表
│   └── hero_styles.json            # 主视觉风格预设（商务蓝/国潮红/清新绿/适老暖色 + 留白约束）
└── examples/
    └── sample.slots.json           # 槽位填写示例
```

依赖：`Pillow`、`qrcode`、`PyMuPDF(fitz)`、`reportlab`；可选 `edge-tts`（不涉及）。

---

## 三、五层编排（不依赖 Playwright）

1. **文案与策划层（LLM，起草）**
   输入一句话需求 → 产出主标题、副标题、核心利益点、CTA，并按 `product_type` 匹配**合规免责声明模板 ID**。只填槽位，不碰锁定元件。

2. **主视觉层（ComfyUI / 版权图库，设计感的创意来源）**
   只生成**无文字**主视觉插画，按 `tokens/visual.json` 的调性套用 `config/hero_styles.json` 风格预设（商务蓝 / 国潮红 / 清新绿 / 适老暖色），提示词强制「与所选版式原型匹配的留白区（negative space）」，并可按原型指定「右侧留白 / 下方留白 / 对角留白」。底图须带授权元数据；ComfyUI 不可用时回退内部图库。AI 依据内容与调性从原型库选骨架、再生成匹配留白的主视觉，二者组合产生每期不同的设计感。

3. **精准排版层（Pillow + 版式原型 + 设计 token，代码裁决）**
   按选中的版式原型 `templates/<archetype>.json` 与 `tokens/visual.json` 的视觉 token，把确定性元件叠到主视觉上：
   - 官方 Logo：矢量 SVG 源经 `fitz` 渲染，**严禁 AI 重绘**；
   - 主/副标题与数据：行内授权字体，按宽测量折行、必要时自动缩字号；
   - 二维码：`qrcode` 动态生成；
   - 底部合规小字/页脚：固定样式，字号与对比度受门禁约束。

4. **自检与微调层（确定性规则为主，VLM 为辅）**
   合规与可读性检查（溢出、越界、遮挡、对比度、Logo 安全边距、字号下限、二维码最小尺寸）是**硬门禁**；设计感的可测代理指标（留白占比、字号层级张力、对齐一致性、视觉重心、主视觉与文字区不打架）做初筛；VLM 视觉质检只作**审美改进建议**，不作为放行依据。发现问题自动调参（加大蒙层、缩字号、换原型/配色）重渲染，**最终审美由人把关**。

5. **合规与审计层（规则引擎 + 人工审批）**
   违禁词扫描、免责声明强制匹配、数字出处校验；生成 `audit.json` 留存版本、底图来源、字体授权、审批人与确认原话。

---

## 四、版式原型示例（`center_focus.json`，居中焦点）

```json
{
  "template_id": "center_focus",
  "tone": "festive",
  "version": 1,
  "sizes": {
    "mobile": [1080, 1920],
    "wechat_cover": [900, 383],
    "a4": [2480, 3508]
  },
  "safe_area": {"top": 0.06, "bottom": 0.06, "left": 0.08, "right": 0.08},
  "slots": {
    "headline":  {"required": true, "max_chars": 18, "min_size": 64},
    "subtitle":  {"required": false, "max_chars": 32, "min_size": 32},
    "rate":      {"required": true, "numeric": true, "source_required": true},
    "term":      {"required": true, "numeric": true, "source_required": true},
    "cta":       {"required": true, "max_chars": 12},
    "qr":        {"required": true, "min_px": 140},
    "background":{"required": false, "style": "guochao_red", "negative_space": "lower"}
  },
  "locked": {
    "logo": "config/vi.json#logo",
    "disclaimer": "config/vi.json#disclaimer_by_product_type",
    "footer": "config/vi.json#footer"
  },
  "blocks": [
    {"id": "logo",      "anchor": "top_left",  "size": [0.22, 0.07]},
    {"id": "headline",  "anchor": "upper",     "y": 0.16, "align": "center"},
    {"id": "subtitle",  "anchor": "below",     "y": 0.25, "align": "center"},
    {"id": "rate",      "anchor": "middle",    "y": 0.42, "align": "center", "emphasis": true},
    {"id": "cta",       "anchor": "lower",     "y": 0.68, "align": "center"},
    {"id": "qr",        "anchor": "bottom_right", "y": 0.74},
    {"id": "disclaimer","anchor": "bottom",    "y": 0.90, "align": "left", "min_size": 20}
  ]
}
```

槽位填写示例（`examples/sample.slots.json`）：

```json
{
  "template": "center_focus",
  "size": "mobile",
  "product_type": "wealth",
  "slots": {
    "headline": "新春理财精选",
    "subtitle": "稳健配置 · 期限灵活",
    "rate": {"value": "3.5%", "source": "产品说明书 p.3 / 2026-01-15 定价表"},
    "term": {"value": "90天", "source": "产品说明书 p.3"},
    "cta": "扫码了解详情",
    "qr": "https://example.internal/promo",
    "background": "assets/bg_red_gold.png"
  }
}
```

`rate` / `term` 带 `source` 是**硬要求**：缺来源即拒绝渲染（数字出处门禁，同 finonto 的 `G001`）。

---

## 五、门禁与不变量（代码强制，不靠提示词自觉）

| 门禁 | 规则 | 失败后果 |
|---|---|---|
| **违禁词** | 扫描全部文案：保本、稳赚、最高、第一、绝对、无风险等 | 拒绝出片 |
| **数字出处** | 所有 `numeric: true` 槽位必须有非空 `source` | 拒绝出片 |
| **免责声明** | 按 `product_type` 从 `vi.json` 强制带出，LLM 不可改写或跳过 | 拒绝出片 |
| **VI 合规** | Logo 安全边距/最小尺寸、色板范围、字体授权标签有效 | 拒绝出片 |
| **可读性** | 正文对比度 ≥ 4.5:1、大字 ≥ 3:1；适老模板字号下限；文字不越界、不压杂色 | 微调重渲，仍不过则拒绝 |
| **二维码** | 像素尺寸 ≥ 模板 `min_px`，纠错级别满足印刷/屏幕场景 | 拒绝出片 |
| **确认凭据** | 审批需 `authorized_by` + `confirm_note`（人提供，模型不得代填） | 不允许标记已批准 |
| **事实绑定** | 任一槽位或底图变更后，旧审批作废，须重新确认 | 防止旧确认为新内容背书 |

VLM 质检只输出建议清单，不拥有放行权。

---

## 六、多尺寸与微调工作流

- **多尺寸不是等比缩放**：每个 `size` 按 `safe_area` 与字号下限重新计算坐标，保证 1080×1920、公众号首图、A4 各自合规；A4 额外执行印刷分辨率与二维码物理尺寸检查。
- **保留源码**：每次输出 `poster.png`（及可选 `poster.pdf`）同时落盘 `poster.slots.json`；业务说「标题再大点 / 利率标红」，Agent 修改槽位或模板参数后秒级重渲，不回设计部排队。
- **版本与回归**：模板、VI、词表均为可 diff 资产；改门禁须附正反例与回归测试（模仿 `tests/smoke.sh`）。

---

## 七、落地顺序

1. **MVP（1–2 周）**：`layout.py` + `render.py` + `compliance.py` 三件套，设计师先打磨 3 套高完成度原型（如 `center_focus` / `split_columns` / `card_grid`）+ 2 套视觉 token，仅开放文案/数据/二维码/主视觉槽位；**同时上线违禁词、数字出处、免责声明三道门禁**。原型库从第一天就是「设计师作品」，而非占位线框，保证首批成品就有设计感。
2. **进阶**：扩充原型库至 10+ 套、ComfyUI 主视觉风格预设、设计感代理指标初筛 + VLM 审美建议、自然语言改槽位、旗舰定制稿回灌原型库、PDF 导出、审计看板。
3. **边界**：先内部宣贯试水，外部客户营销需人工审批，不做全自动发布。

---

## 八、与本项目现有资产的复用

- `video-explainer`：`fit_safe`（安全区/模糊底衬）、来源页脚、`set_theme_accent` 变体、来源门禁思路可直接迁移。
- `finonto`：`G001` 来源闸门与「无依据不产出」用于海报数字槽位。
- `opencode`：门禁与确认原则（人凭据、变更即作废、状态变更披露）用于审批与审计层。

本设计仅为方案文档，尚未创建 Skill 代码；确认后可依目录结构实现 MVP。
