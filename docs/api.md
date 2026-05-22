# API 文档

当前后端服务基于 FastAPI，默认 API 前缀为 `/api`。

## 接口列表

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查 |
| POST | `/api/trip/generate` | 生成旅行计划 |
| POST | `/api/trip/review` | 审查当前行程合理性 |
| POST | `/api/trip/chat-edit` | 对话式修改行程 |
| POST | `/api/trip/explain` | 行程解释说明 |
| POST | `/api/map/static-preview` | 生成导出专用静态地图预览 |
| POST | `/api/map/route-summary` | 获取路线距离与交通时间摘要 |

## GET `/api/health`

用于检查后端服务是否正常运行。

响应示例：

```json
{
  "status": "ok",
  "message": "backend is running"
}
```

## POST `/api/trip/generate`

根据用户输入生成结构化旅行计划。

### 请求格式

```ts
interface TripGenerateRequest {
  destination: string;
  start_date: string;
  end_date: string;
  budget: number;
  people_count: number;
  preferences: string[];
}
```

请求示例：

```json
{
  "destination": "重庆",
  "start_date": "2026-06-10",
  "end_date": "2026-06-12",
  "budget": 2000,
  "people_count": 2,
  "preferences": ["美食", "夜景", "历史文化"]
}
```

### 响应格式概览

响应模型为 `TripPlanResponse`：

```ts
interface TripPlanResponse {
  trip_id: string;
  destination: string;
  start_date: string;
  end_date: string;
  people_count: number;
  preferences: string[];
  days: ItineraryDay[];
  hotel: Hotel;
  budget_summary: BudgetSummary;
  map_points: MapPoint[];
}
```

### ItineraryDay

```ts
interface ItineraryDay {
  day_index: number;
  date: string;
  title: string;
  items: ItineraryItem[];
  weather: WeatherInfo;
}
```

### ItineraryItem

```ts
interface ItineraryItem {
  time: string;
  type: string;
  name: string;
  description: string;
  address: string;
  duration: string;
  ticket_price: number;
  latitude: number | null;
  longitude: number | null;
}
```

`type` 当前常用值：

- `spot`
- `restaurant`
- `transport`
- `free_time`

### WeatherInfo

```ts
interface WeatherInfo {
  condition: string;
  temperature: string;
  suggestion: string;
}
```

### Hotel

```ts
interface Hotel {
  name: string;
  address: string;
  price_per_night: number;
  latitude: number | null;
  longitude: number | null;
}
```

### BudgetSummary

```ts
interface BudgetSummary {
  ticket_cost: number;
  hotel_cost: number;
  food_cost: number;
  transport_cost: number;
  other_cost: number;
  total_cost: number;
  budget_limit: number;
  is_over_budget: boolean;
}
```

### MapPoint

```ts
interface MapPoint {
  name: string;
  type: string;
  day_index: number;
  latitude: number;
  longitude: number;
  address: string;
}
```

## 前端本地编辑说明

前端编辑行程时不会调用后端保存，也不会改变后端 API。

编辑后前端会本地重算：

- `map_points`：从所有带有效经纬度的行程项重新生成。
- `budget_summary`：根据门票、人数、酒店、餐饮、交通和其他费用重新估算。

因此 PDF / PNG 导出内容会反映用户当前编辑后的行程。

## POST `/api/trip/review`

对当前 `TripPlanResponse` 进行规则型行程合理性审查。该接口由前端 `ItineraryReviewPanel` 调用，用户编辑、删除、排序、加载历史行程或恢复原始行程后，前端会重新提交当前 `tripPlan` 并刷新审查结果。

本阶段不接入 LLM，后端不会返回任何 API Key。

### 请求格式

```ts
interface ItineraryReviewRequest {
  trip_plan: TripPlanResponse;
}
```

请求示例：

```json
{
  "trip_plan": {
    "...": "TripPlanResponse"
  }
}
```

### 响应格式

```ts
interface ItineraryReviewResponse {
  overall_score: number;
  level: "excellent" | "good" | "needs_attention" | "risky";
  summary: string;
  issues: ReviewIssue[];
  day_summaries: DayReviewSummary[];
  suggestions: string[];
}

interface ReviewIssue {
  level: "info" | "warning" | "danger";
  category: string;
  day_index: number | null;
  title: string;
  description: string;
  suggestion: string;
}

interface DayReviewSummary {
  day_index: number;
  score: number;
  issue_count: number;
  warning_count: number;
  danger_count: number;
  summary: string;
}
```

响应示例：

```json
{
  "overall_score": 86,
  "level": "good",
  "summary": "整体行程较合理，仅有少量可优化项。",
  "suggestions": [
    "建议适当减少第二天的景点数量。",
    "建议检查预算中交通费用是否充足。"
  ],
  "day_summaries": [
    {
      "day_index": 1,
      "score": 90,
      "issue_count": 1,
      "warning_count": 1,
      "danger_count": 0,
      "summary": "第 1 天安排较合理。"
    }
  ],
  "issues": [
    {
      "level": "warning",
      "category": "route",
      "day_index": 1,
      "title": "当天交通时间较长",
      "description": "第 1 天景点之间交通时间较长。",
      "suggestion": "建议减少跨区域景点或调整住宿位置。"
    }
  ]
}
```

说明：

- `level` 可取 `excellent`、`good`、`needs_attention`、`risky`。
- `issues[].level` 可取 `info`、`warning`、`danger`。
- `category` 当前可能包含 `budget`、`route`、`weather`、`schedule`、`duplicate`、`meal`、`data`。
- 本阶段为规则型审查，不依赖 LLM。
- 后端不会返回任何 API Key。

## POST `/api/trip/chat-edit`

使用自然语言对话式修改已生成的旅行计划。用户可输入自由文本指令，后端 `TripChatEditAgent` 会智能解析并修改行程。

该接口由前端 `TripChatEditPanel` 调用。修改成功后，前端会自动更新当前 `tripPlan`，并触发地图、预算、路线摘要、审查、解释的自动刷新。

### 请求格式

```ts
interface TripChatEditRequest {
  trip_plan: TripPlanResponse;
  instruction: string;
}
```

请求示例：

```json
{
  "trip_plan": {
    "...": "TripPlanResponse"
  },
  "instruction": "第二天太累了，帮我轻松一点"
}
```

### 响应格式

```ts
interface TripChatEditResponse {
  trip_plan: TripPlanResponse;
  change_summary: string;
  applied_actions: string[];
  warnings: string[];
  source: "llm" | "rule_fallback" | string;
}
```

响应示例（LLM 修改成功）：

```json
{
  "trip_plan": {
    "...": "修改后的 TripPlanResponse"
  },
  "change_summary": "已根据你的要求减少部分行程安排。",
  "applied_actions": [
    "已减少第二天的部分行程项"
  ],
  "warnings": [],
  "source": "llm"
}
```

响应示例（fallback 规则修改）：

```json
{
  "trip_plan": {
    "...": "修改后的 TripPlanResponse"
  },
  "change_summary": "已减少部分行程项，共删减 3 项",
  "applied_actions": [
    "已减少部分行程项，共删减 3 项"
  ],
  "warnings": [],
  "source": "rule_fallback"
}
```

### 修改来源说明

| source 值 | 含义 |
| --- | --- |
| `llm` | 使用 LLM 理解自然语言指令并修改行程 |
| `rule_fallback` | 使用内置规则引擎匹配指令并修改行程 |

### 修改来源选择逻辑

1. 后端检查是否配置了 `LLM_API_KEY` 且 `USE_MOCK_TOOLS=false`。
2. 如果满足条件，将当前 `tripPlan` 和用户指令发送给 LLM，要求返回严格 JSON。
3. 如果 LLM 调用成功并返回可解析的 `TripPlanResponse`，直接使用 LLM 修改结果，`source=llm`。
4. 如果 LLM 不可用、调用失败、返回不可解析 JSON 或未配置 API Key，自动进入 `rule_fallback`，`source=rule_fallback`。

### rule_fallback 支持的指令

| 指令类型 | 触发关键词 | 修改行为 |
| --- | --- | --- |
| 轻松行程 | 轻松、太累、减少景点、少一点、别太满、放松 | 每日删减 1 个非餐饮行程项 |
| 预算控制 | 预算、便宜、省钱、降低预算、少花 | 降低门票价格和酒店每晚价格 |
| 多安排美食 | 美食、多安排美食、加餐饮、加小吃、吃、餐厅 | 为缺餐饮的日期添加餐厅项 |
| 多安排夜景 | 夜景、夜游、晚上 | 在最后一天添加夜景观赏时间 |
| 删除重复景点 | 删除重复、去重、重复景点 | 删除同名的重复行程项 |
| 雨天/室内 | 雨天、下雨、室内、避雨 | 为缺少室内活动的日期添加室内备选 |
| 删除指定行程项 | 删除、去掉、移除、不要 + 行程项名称 | 按名称精确匹配删除 |

### 说明

- 返回的 `trip_plan` 保持 `TripPlanResponse` 完整结构。
- 后端不会返回任何 API Key。
- 修改后的 `trip_plan.map_points` 和 `trip_plan.budget_summary` 已由后端重新计算。
- `change_summary` 为修改摘要文本。
- `applied_actions` 为已执行操作的列表。
- `warnings` 为警告信息列表，为空时表示无警告。
- 当指令无法被 `rule_fallback` 理解时，`warnings` 中会包含提示信息。

## POST `/api/trip/explain`

对当前行程进行自然语言解释说明。

### 请求格式

```ts
interface ItineraryExplanationRequest {
  trip_plan: TripPlanResponse;
}
```

请求示例：

```json
{
  "trip_plan": {
    "...": "TripPlanResponse"
  }
}
```

### 响应格式

```ts
interface ItineraryExplanationResponse {
  explanation: string;
  source: string;
}
```

响应示例：

```json
{
  "explanation": "该行程在 3 天时间内覆盖了重庆的核心景点……",
  "source": "mock"
}
```

说明：

- 该接口为规则型实现，不依赖 LLM。
- 后端不会返回任何 API Key。

## POST `/api/map/static-preview`

根据当前 `map_points` 生成导出专用静态地图预览。

该接口由前端 `ExportMapPreview` 使用。前端只提交当前编辑后的点位列表，后端读取本地 `backend/.env` 中的高德配置并调用高德静态地图 API。后端不会把 `AMAP_API_KEY` 返回给前端，也不会要求前端拼接带 Key 的静态地图 URL。

### 请求格式

```ts
interface StaticMapPreviewRequest {
  points: MapPoint[];
}
```

请求示例：

```json
{
  "points": [
    {
      "name": "解放碑",
      "type": "spot",
      "day_index": 1,
      "latitude": 29.56301,
      "longitude": 106.55156,
      "address": "重庆市渝中区解放碑"
    },
    {
      "name": "洪崖洞",
      "type": "spot",
      "day_index": 1,
      "latitude": 29.55884,
      "longitude": 106.57521,
      "address": "重庆市渝中区嘉陵江滨江路"
    }
  ]
}
```

### 成功响应

```json
{
  "image_data_url": "data:image/png;base64,...",
  "source": "amap_static",
  "message": "ok"
}
```

说明：

- `image_data_url` 可直接用于 `img` 标签展示。
- `source` 为 `amap_static` 时，表示图片来自高德静态地图 API。
- 图片已由后端转为 base64 data URL，前端不会接触真实高德后端 Key。

### fallback 响应

```json
{
  "image_data_url": "data:image/svg+xml;base64,...",
  "source": "fallback_svg",
  "message": "Amap static map unavailable, fallback svg generated"
}
```

说明：

- `source` 为 `fallback_svg` 时，表示后端生成了简化路线图。
- fallback SVG 会根据点位经纬度归一化到画布，用圆点和折线展示路线。
- 触发 fallback 的情况包括无有效点位、`USE_MOCK_TOOLS=true`、缺少后端 `AMAP_API_KEY`、高德静态地图请求失败、超时或返回内容不是图片。
