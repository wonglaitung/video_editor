# 第 5 章 画面系统

## 本章目标

知道每种画面适合表达什么，并能为一个分镜选对版式。

## 5.1 先选主题

| 主题 | 适合 |
|---|---|
| `dark` | 科技、安全、金融、发布会 |
| `light` | 课程、产品、清爽讲解 |
| `ui` / `viz` | 浅灰网格、白卡片、便签、科普动效 |

第一次建议用 `dark` 或 `ui`。`ui` 需要配合 `type: "ui"` 才能发挥效果。

## 5.2 场景类型总览

| 类型 | 用途 | 关键字段 |
|---|---|---|
| `title` | 开场标题 | `text`, `subtitle` |
| `agenda` | 全片结构 | `title`, `items` |
| `section` | 章节分隔 | `number`, `title`, `subtitle`, `part` |
| `text` | 一段解释 | `title`, `text` |
| `bullets` | 并列要点 | `title`, `items` |
| `compare` | 改前/改后、A/B | `left`, `right` |
| `steps` | 操作步骤 | `title`, `steps` |
| `quote` | 一句观点 | `text`, `author` |
| `image` | 单张图 | `path`, `title` |
| `image_grid` | 多张图 | `images` |
| `chart` | 柱状/折线 | `chart`, `data`, `labels` |
| `code` | 代码片段 | `code` |
| `diagram` | 结构示意 | `layout`, `cards/nodes/layers...` |
| `ui` | UI motion 动效 | `layout`, `cards`, `notes` |
| `video` | ComfyUI b-roll | `prompt` 或 `path` |

## 5.3 标题页

```json
{
  "type": "title",
  "text": "银行业可信 AI 落地",
  "subtitle": "规则先行，工程兜底"
}
```

建议：

- 标题不超过 12 字
- 副标题不超过 20 字
- 标题页不要停留超过 8 秒

## 5.4 目录页

```json
{
  "type": "agenda",
  "title": "本片结构",
  "items": ["真实教训", "四类缺口", "业务安全", "技术安全", "底线"]
}
```

目录页适合 3–6 项。超过 6 项建议改用 `ui` + `flow` 或拆成两页。

## 5.5 章节页

```json
{
  "type": "section",
  "number": "02",
  "title": "四类缺口与框架",
  "subtitle": "两轨七控，一个意图检测层",
  "part": "PART 02 / 05"
}
```

章节页的旁白通常很短，比如“第二部分，四类缺口与框架。”，所以画面停留 2–4 秒即可。

## 5.6 对比页

```json
{
  "type": "compare",
  "title": "旧打法为什么失效",
  "left": {"title": "传统安全", "items": ["守系统边界", "单次问答"]},
  "right": {"title": "AI 风险", "items": ["意图与工具调用", "连续动作"]}
}
```

对比页最适合：

- 改前/改后
- 传统方案/新方案
- 误区/正确做法
- 人工/AI 分工

每侧建议 3–5 条，不要超过 6 条。

## 5.7 步骤页

```json
{
  "type": "steps",
  "title": "四个落地场景",
  "steps": ["知识问答", "智能催收", "市场风险", "反洗钱"]
}
```

步骤超过 6 个时，考虑用 `ui` + `flow` 或拆成两页。

## 5.8 图表

```json
{
  "type": "chart",
  "title": "效率对比",
  "chart": "bar",
  "data": [17, 27, 29],
  "labels": ["改前", "方案A", "方案B"],
  "animate": true
}
```

- `chart: "bar"`：柱状图
- `chart: "line"`：折线图
- `animate: true`：生长动画
- `engine: "matplotlib"`：更精细，但需要 matplotlib

图表只放必要数据。观众在视频里没有时间研究复杂坐标轴。

## 5.9 示意图

`diagram` 支持：

- `cards`：2 列卡片
- `matrix`：2×2 矩阵
- `layers`：分层图
- `flow`：横向流程
- `tracks`：双轨 + 底部横切层

示例：

```json
{
  "type": "diagram",
  "layout": "flow",
  "title": "意图检测：路径、边界、账本",
  "nodes": [
    {"title": "意图状态机", "desc": "约束执行路径"},
    {"title": "确定性网关", "desc": "工具白名单"},
    {"title": "归因账本", "desc": "全过程留痕"}
  ]
}
```

示意图适合表达结构关系。不要用它堆长文本。

## 5.10 UI motion

UI motion 是这套项目最有辨识度的画面系统：

- 浅灰网格背景
- 白色圆角卡片
- 彩色便签
- 浏览器窗口
- 节点和虚线箭头
- 三列看板
- 改前/改后对比

需要同时设置：

```json
{
  "theme": "ui",
  "segments": [
    {
      "narration": "把 AI 当新员工来带。",
      "visual": {
        "type": "ui",
        "layout": "desk",
        "title": "把 AI 当新员工来带",
        "cards": [
          {"title": "岗位说明书", "desc": "写清边界", "icon": "doc", "color": "pink"}
        ]
      }
    }
  ]
}
```

### UI 版式

| layout | 适合 |
|---|---|
| `desk` | 多个并列概念、便签、方法卡 |
| `browser` | 系统、后台、工具、网页流程 |
| `nodes` | 节点、工作流、链路 |
| `flow` | 3–6 步流程 |
| `kanban` | 待办、进行中、已完成 |
| `compare` | 两方对比 |
| `hero` | 全出血图片 + 标题，需 `path` |

### 卡片字段

```json
{"title": "关键卡点", "desc": "发布前等审核", "icon": "lock", "color": "orange"}
```

图标可选：

`doc` / `folder` / `browser` / `check` / `chart` / `lock` / `bot` / `node` / `spark`

颜色可选：

`pink` / `blue` / `green` / `orange` / `purple` / `yellow`

### 便签

```json
"notes": ["人说了算", "先定边界", "不碰硬规矩"]
```

最多 3 张，别让画面太满。

### hero 片头

```json
{
  "type": "ui",
  "layout": "hero",
  "path": "Trusted_AI/hero.png",
  "eyebrow": "TRUSTED AI · BANKING",
  "title": "银行业可信 AI 落地",
  "subtitle": "规则先行，工程兜底"
}
```

`hero` 会把图片铺满画面，并加上渐变压暗和标题。适合把 ComfyUI 生成的 hero 图用作片头。

## 5.11 排版规则

- 一屏不超过 4 个主要信息块
- 标题不超过 12 字
- 卡片标题不超过 8 字
- 描述不超过 20 字
- 正文行宽不要太长
- 中英文之间留空格
- 数字和单位不要拆行
- 重要信息放画面中央安全区

## 5.12 常见错误

### 画面太满

解药：删掉一半卡片，或者拆成两页。

### 每页都长得一样

解药：标题页、章节页、对比页、流程页交替使用。

### 文字太小

解药：手机屏幕上看一遍。看不清就删字或放大。

### UI 风格不统一

解药：整片统一 `theme: "ui"`，不要一部分深色一部分浅色。

### 写实 b-roll 配动漫 hero

解药：风格必须一致。写实 b-roll 用写实 hero，动漫 b-roll 才用动漫 hero。

## 5.13 小练习

做一个 4 场景的 UI motion 分镜：

1. `desk`：三个方法卡
2. `flow`：四步流程
3. `compare`：改前/改后
4. `nodes`：一条工作流

要求：

- 每页不超过 4 个主要元素
- 至少用 3 种颜色
- 在手机尺寸下检查可读性

## 本章检查清单

- [ ] 我知道每种场景类型适合什么
- [ ] 我会用 `compare` 做对比
- [ ] 我会用 `flow` / `nodes` 画流程
- [ ] 我知道 UI motion 需要 `theme: "ui"` + `type: "ui"`
- [ ] 我知道 `hero` 需要 `path`
- [ ] 我知道画面不能太满
- [ ] 我知道 hero 和 b-roll 风格要一致

下一章讲配音和字幕。
