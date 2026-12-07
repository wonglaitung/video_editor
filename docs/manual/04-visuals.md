# 第 4 章 画面主线：版式与 UI motion

## 本章目标

知道每种画面适合表达什么，并能为一个分镜选对版式。

## 4.1 对话版：让智能体选画面

```text
这是分镜 JSON。请为每段选择最合适的画面类型：
- 概念解释用 text 或 ui desk
- 对比用 compare
- 步骤用 flow 或 steps
- 结构关系用 diagram
- 章节用 section 或带 part 的 ui/video
先只给选择理由和修改后的 JSON，不要生成视频。
```

拿到结果后检查：

- 是不是每页只有一个重点
- 卡片是不是太多
- 章节页是不是太短
- 风格是不是统一

## 4.2 主题

| 主题 | 适合 |
|---|---|
| `dark` | 科技、安全、金融 |
| `light` | 课程、产品、清爽讲解 |
| `ui` / `viz` | 浅灰网格、白卡片、便签、科普动效 |

## 4.3 场景类型

| 类型 | 用途 | 关键字段 |
|---|---|---|
| `title` | 开场标题 | `text`, `subtitle` |
| `agenda` | 全片结构 | `items` |
| `section` | 章节分隔 | `number`, `title`, `part` |
| `text` | 一段解释 | `text` |
| `bullets` | 并列要点 | `items` |
| `compare` | 改前/改后 | `left`, `right` |
| `steps` | 操作步骤 | `steps` |
| `quote` | 一句观点 | `text`, `author` |
| `image` | 单张图 | `path` |
| `image_grid` | 多张图 | `images` |
| `chart` | 柱状/折线 | `chart`, `data`, `labels` |
| `code` | 代码片段 | `code` |
| `diagram` | 结构示意 | `layout`, `cards/nodes/...` |
| `ui` | UI motion | `layout`, `cards`, `notes` |
| `video` | ComfyUI b-roll | `prompt` 或 `path` |

## 4.4 UI motion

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

### 版式

| layout | 适合 |
|---|---|
| `desk` | 并列概念、便签、方法卡 |
| `browser` | 系统、后台、网页流程 |
| `nodes` | 节点、工作流、链路 |
| `flow` | 3–6 步流程 |
| `kanban` | 待办、进行中、已完成 |
| `compare` | 两方对比 |
| `hero` | 全出血图片 + 标题，需 `path` |

### 卡片

```json
{"title": "关键卡点", "desc": "发布前等审核", "icon": "lock", "color": "orange"}
```

图标：

`doc` / `folder` / `browser` / `check` / `chart` / `lock` / `bot` / `node` / `spark`

颜色：

`pink` / `blue` / `green` / `orange` / `purple` / `yellow`

### 便签

```json
"notes": ["人说了算", "先定边界"]
```

最多 3 张。

### hero 片头

```json
{
  "type": "ui",
  "layout": "hero",
  "path": "assets/hero.png",
  "eyebrow": "TRUSTED AI",
  "title": "标题",
  "subtitle": "副标题"
}
```

`hero` 会把图片铺满画面，并加上渐变压暗和标题。

### UI 版式效果

![desk 版式](assets/images/ui-desk.png)
*desk：浮动卡片 + 便签，适合并列概念。*

![flow 版式](assets/images/ui-flow.png)
*flow：横向流程，适合 3–6 步。*

![nodes 版式](assets/images/ui-nodes.png)
*nodes：节点工作流，适合链路和依赖。*

![compare 版式](assets/images/ui-compare.png)
*compare：改前/改后对比。*

![kanban 版式](assets/images/ui-kanban.png)
*kanban：三列看板，适合任务状态。*

![browser 版式](assets/images/ui-browser.png)
*browser：浏览器窗口 + 侧栏，适合系统和后台。*

![hero 片头](assets/images/ui-hero.png)
*hero：全出血图片 + 标题，适合 ComfyUI 封面图做片头。*

## 4.5 图表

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

- `bar`：柱状图
- `line`：折线图
- `animate`：生长动画
- `engine: "matplotlib"`：更精细

## 4.6 示意图

![diagram flow 示例](assets/images/diagram-flow.png)

`diagram` 支持：

- `cards`
- `matrix`
- `layers`
- `flow`
- `tracks`

示例：

```json
{
  "type": "diagram",
  "layout": "flow",
  "title": "意图检测",
  "nodes": [
    {"title": "状态机", "desc": "约束路径"},
    {"title": "网关", "desc": "工具白名单"},
    {"title": "账本", "desc": "全过程留痕"}
  ]
}
```

![chart 示例](assets/images/chart-bar.png)

## 4.7 排版规则

- 一屏不超过 4 个主要信息块
- 标题不超过 12 字
- 卡片标题不超过 8 字
- 描述不超过 20 字
- 中英文之间留空格
- 重要信息放中央安全区
- 手机上看一遍

## 4.8 常见错误

### 画面太满

删掉一半卡片，或拆成两页。

### 每页都一样

标题页、章节页、对比页、流程页交替使用。

### 文字太小

手机屏幕上看一遍。看不清就删字或放大。

### 风格不统一

整片统一主题，不要一部分深色一部分浅色。

### 写实 b-roll 配动漫 hero

风格必须一致。写实 b-roll 用写实 hero，动漫 b-roll 才用动漫 hero。

## 4.9 小练习

做一个 4 场景 UI motion 分镜：

1. `desk`：三个方法卡
2. `flow`：四步流程
3. `compare`：改前/改后
4. `nodes`：一条工作流

要求：

- 每页不超过 4 个主要元素
- 至少用 3 种颜色
- 手机尺寸下可读

## 本章检查清单

- [ ] 我知道每种场景适合什么
- [ ] 我会用 `compare`
- [ ] 我会用 `flow` / `nodes`
- [ ] 我知道 UI 需要 `theme: "ui"` + `type: "ui"`
- [ ] 我知道 `hero` 需要 `path`
- [ ] 我知道 hero 和 b-roll 风格要一致

下一章讲声音和字幕。
