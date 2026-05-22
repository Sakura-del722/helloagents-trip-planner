# 系统架构说明

HelloAgents Trip Planner 当前采用前后端分离结构：

- 前端负责旅行需求表单、行程展示、地图可视化、本地编辑、预算和点位重算、PDF / PNG 导出。
- 后端负责请求校验、智能体协作、工具调用、预算计算、静态地图导出和统一响应结构生成。
- 外部 API 通过 Tools 层封装，并保留 mock fallback，避免外部服务异常影响主流程。

## 分层设计

```mermaid
flowchart TD
    A["Vue3 + TypeScript 前端"] --> B["FastAPI API 层"]
    B --> C["Service 层"]
    C --> D["Agent 层"]
    D --> E["Tools 层"]
    E --> F["高德 Web 服务 API"]
    E --> G["mock fallback"]
    C --> H["Pydantic Models"]
    D --> D1["ScenicSearchAgent"]
    D --> D2["FoodSearchAgent"]
    D --> D3["WeatherQueryAgent"]
    D --> D4["HotelRecommendAgent"]
    D --> D5["TripChatEditAgent"]
    D1 --> E
    D2 --> E
    D3 --> E
    D4 --> E
    D5 --> E
    A --> I["ExportMapPreview"]
    I --> J["POST /api/map/static-preview"]
    J --> K["MapExportService"]
    K --> L["高德静态地图 API"]
    K --> M["fallback SVG 路线图"]
    A --> N["ItineraryReviewPanel"]
    N --> O["POST /api/trip/review"]
    O --> P["ItineraryReviewAgent"]
    P --> Q["RouteService"]
    Q --> R["高德路线 API / fallback distance"]
    A --> S["TripChatEditPanel"]
    S --> T["POST /api/trip/chat-edit"]
    T --> U["TripChatEditAgent"]
    U --> V["LLMTool"]
    V --> W["LLM API / rule fallback"]
```

### API 层

位置：`backend/app/api`

- 暴露 HTTP 接口。
- 接收并校验请求模型。
- 返回统一响应模型。
- 当前核心行程生成接口为 `POST /api/trip/generate`。
- 导出静态地图接口为 `POST /api/map/static-preview`。
- 路线摘要接口为 `POST /api/map/route-summary`。
- 行程合理性审查接口为 `POST /api/trip/review`。
- 对话式修改行程接口为 `POST /api/trip/chat-edit`。
- 行程解释接口为 `POST /api/trip/explain`。

### Models 层

位置：`backend/app/models`

- 使用 Pydantic 定义请求和响应结构。
- 当前稳定响应模型为 `TripPlanResponse`。
- 前端 `frontend/src/types/trip.ts` 与后端模型保持字段一致。

### Services 层

位置：`backend/app/services`

- `trip_service.py`：对 API 层提供行程生成入口，调用协调型 Agent。
- `budget_service.py`：根据行程天数、人数、酒店价格和门票等信息计算预算。
- `map_export_service.py`：根据前端提交的 `map_points` 生成导出专用地图图片 data URL。
- `route_service.py`：根据每日点位顺序估算路线距离和交通时间，优先使用高德路线 API，失败时使用本地直线距离估算。

### MapExportService

`MapExportService` 负责 PDF / PNG 导出时的静态地图预览。

主要职责：

- 接收前端传入的当前 `map_points`。
- 过滤无效经纬度，并限制参与静态地图请求的点位数量，避免 URL 过长。
- 按 `day_index` 和原始顺序组织路线点。
- 使用后端 `AMAP_API_KEY` 调用高德静态地图 API。
- 将静态地图图片转换为 `data:image/png;base64,...`。
- 当高德静态地图不可用时，生成 `data:image/svg+xml;base64,...` 的简化路线图。
- 不向前端返回任何 API Key。

## Agent 层职责

位置：`backend/app/agents`

### PlannerCoordinatorAgent

- 协调景点（`ScenicSearchAgent`）、餐饮（`FoodSearchAgent`）、天气（`WeatherQueryAgent`）、酒店（`HotelRecommendAgent`）四个 Agent。
- 编排每日行程结构：上午景点 → 中午餐饮 → 下午景点 → 晚上夜景/自由活动/晚餐。
- 景点 item 的 type 为 `spot`，餐饮 item 的 type 为 `restaurant`，严格区分不混排。
- 生成 `map_points`（含景点和带坐标的餐饮点位）。
- 调用预算计算逻辑。
- 组装最终 `TripPlanResponse`。

### ScenicSearchAgent

- 根据目的地和偏好搜索景点 / POI（仅景点、地标、历史建筑、博物馆、公园、观景台等，不搜索餐饮）。
- 对用户偏好自动分类：美食类偏好交给 `FoodSearchAgent`，夜景类搜索"夜景/观景台/江景/地标"，历史文化类搜索"博物馆/历史建筑/古镇"，默认搜索"景点/风景名胜/公园/地标"。
- 优先调用 `AmapTool.search_pois`。
- 当真实数据不足或异常时用景点类 mock 补足。

### FoodSearchAgent

- 专用餐饮搜索 Agent，根据 destination 和用户偏好（美食、火锅、小吃、夜市等）搜索餐饮 POI。
- 优先调用 `AmapTool.search_pois` 搜索真实餐饮数据。
- 真实 API 失败或无结果时使用 mock fallback（重庆包含火锅、小面、八一好吃街、较场口夜市）。
- 所有餐饮 item 的 `type` 均为 `restaurant`，与景点 (`spot`) 严格区分。

### WeatherQueryAgent

- 根据目的地和日期范围生成每天的天气信息。
- 当前通过 `WeatherTool` 返回 mock 天气。
- 日期异常时保底返回至少 2 天天气，避免接口崩溃。

### HotelRecommendAgent

- 根据目的地、预算和人数推荐酒店。
- 优先调用 `AmapTool.search_pois(destination, ["酒店", "住宿"])` 获取真实酒店 POI，使用真实名称、地址和经纬度。
- 根据人均预算判断酒店档次（低/中/高），price_per_night 按规则估算。
- 真实 API 失败或结果不适合时 fallback 到 mock 推荐。

### ItineraryReviewAgent

`ItineraryReviewAgent` 是规则型行程审查 Agent，接收完整 `TripPlanResponse`，输出 `overall_score`、`level`、`summary`、`suggestions`、`day_summaries` 和 `issues`。

主要职责：

- 审查预算是否超支，并根据超支比例区分 `warning` 和 `danger`。
- 审查每日行程密度，识别过密或过轻松的日期。
- 审查重复景点，提示删除或替换重复地点。
- 审查餐饮安排，提示缺少午餐、晚餐或美食体验的日期。
- 审查天气适配，识别雨天、大风等天气下户外行程过多的问题。
- 审查门票费用，提示单日门票压力。
- 审查坐标数据，提示缺少经纬度的景点无法进入地图和路线估算。
- 复用 `RouteService` 审查路线跨度和交通时间压力。

### TripChatEditAgent

`TripChatEditAgent` 是对话式行程修改 Agent，接收用户自然语言指令和完整的 `TripPlanResponse`，返回修改后的 `TripPlanResponse`、修改摘要、操作列表和修改来源标识。

主要职责：

- 接收前端提交的当前 `tripPlan` 和用户自然语言指令。
- 优先尝试 LLM 修改路径：如果配置了 `LLM_API_KEY` 且 `USE_MOCK_TOOLS=false`，组装 prompt 调用 `LLMTool.generate_text`，解析 LLM 返回的 JSON 并校验为 `TripPlanResponse`。
- LLM 不可用、调用失败或返回不可解析 JSON 时，自动进入 `rule_fallback` 规则引擎。
- `rule_fallback` 基于关键词匹配实现常见修改需求：轻松行程、预算控制、美食、夜景、雨天/室内、删除重复、按名称删除。
- 所有修改都会重建 `map_points` 和重算 `budget_summary`，保证返回数据一致性。

#### LLMTool 与 rule_fallback 的关系

```
用户指令
    │
    ▼
TripChatEditAgent.edit()
    │
    ├─ 有 LLM_API_KEY 且 USE_MOCK_TOOLS=false？
    │   ├─ 是 ──► LLMTool.generate_text()
    │   │           │
    │   │           ├─ 成功 + JSON 可解析 ──► source="llm"
    │   │           │
    │   │           └─ 失败 / 不可解析 ──► source="rule_fallback"
    │   │
    │   └─ 否 ──► source="rule_fallback"
    │
    ▼
返回 TripChatEditResponse
```

- `rule_fallback` 是 LLM 的安全兜底，确保没有 API Key 或 LLM 不可用时功能依然可用。
- `rule_fallback` 的修改结果是确定性的、可预测的，基于明确的关键词规则。
- LLM 路径可以理解更复杂的自然语言（如"把第三天下午的行程调整到上午"），但依赖外部 API 的可用性和响应质量。
- 两种路径的响应结构完全一致，前端无需感知修改来源即可正常更新界面。

#### 为什么对话式修改独立为一个 Agent

- 对话式修改和行程生成属于不同职责：`PlannerCoordinatorAgent` 负责从零生成计划，`TripChatEditAgent` 负责在已有计划基础上按自然语言指令修改。
- 对话式修改不重新搜索景点、不重新查询天气、不重新推荐酒店，只操作已有行程数据。
- 独立 Agent 可以在不修改 `POST /api/trip/generate` 响应结构的前提下持续改进修改能力。
- 未来可以扩展为多轮对话 Agent，保持上下文历史，而不影响其他接口。

#### 对话式修改后的前端刷新机制

对话式修改成功后，前端 `TripChatEditPanel` 通过 `emit("update:tripPlan", response.trip_plan)` 将新的 `tripPlan` 传递给父组件 `App.vue`。`App.vue` 更新 `plan` 后，以下组件会自动响应：

- `MapPanel`：根据新的 `map_points` 重新渲染地图点位。
- `BudgetPanel`：根据新的 `budget_summary` 重新渲染预算明细。
- `RouteSummaryPanel`：检测到 `plan` 变化后重新调用 `POST /api/map/route-summary`。
- `ItineraryReviewPanel`：检测到 `plan` 变化后重新调用 `POST /api/trip/review`。
- `ItineraryExplanationPanel`：检测到 `plan` 变化后重新调用 `POST /api/trip/explain`。
- `ExportMapPreview`：根据新的 `map_points` 重新调用 `POST /api/map/static-preview`。
- `ExportButton`：导出内容反映修改后的行程。
- `SavedTripsPanel`：用户可保存修改后的行程到历史。

所有这些都是通过 Vue 响应式数据绑定自动完成的，无需手动触发。

#### 未来扩展：多轮对话 Agent

当前 `POST /api/trip/chat-edit` 是无状态的，每次请求独立处理。未来可扩展为多轮对话：

- 后端增加对话上下文管理，记录历史修改指令和对应的行程状态。
- 前端 `TripChatEditPanel` 改为对话式界面，支持连续的问答交互。
- LLM 路径可以利用上下文理解指代消解（如"再少一个"、"换一个便宜点的"）。
- `rule_fallback` 也可以根据上下文状态（如"上一步做了什么"）调整行为。
- 多轮对话接口可复用当前 `/api/trip/chat-edit` 的路径，增加 `session_id` 或上下文字段。
- 保持当前单次修改接口不变，后端兼容无上下文的调用方式。

## 审查规则列表

当前审查规则不依赖 LLM，所有结果都可解释：

| 规则 | 触发条件 | 结果 |
| --- | --- | --- |
| 预算审查 | `budget_summary.is_over_budget=true` | 生成预算 warning / danger |
| 行程密度 | 每日行程项超过 6 个或 8 个 | 生成 schedule warning / danger |
| 轻松行程 | 每日行程项不超过 2 个 | 生成 schedule info |
| 重复景点 | 多个行程项名称重复 | 生成 duplicate warning |
| 餐饮安排 | 某天缺少餐饮类行程项 | 生成 meal warning |
| 天气适配 | 雨、雷、暴雨、大风、雪、高温、低温、寒、沙尘等天气下户外点位较多 | 生成 weather warning，suggestion 根据具体天气类型给出针对性建议 |
| 门票费用 | 单日门票费用乘人数较高 | 生成 budget info / warning |
| 坐标数据 | 景点缺少 latitude / longitude | 生成 data info |
| 路线压力 | 单日交通时间或路线距离过高 | 生成 route warning / danger |

## ItineraryReviewAgent 与 RouteService 的关系

路线距离和交通时间不是 `TripPlanResponse` 的固定字段，因此行程审查时会基于当前 `trip_plan.map_points` 临时调用 `RouteService`：

1. `ItineraryReviewAgent` 将 `map_points` 转换为路线点位。
2. `RouteService` 按 `day_index` 分组，并按当前点位顺序估算相邻点之间的距离和时间。
3. 如果可用，`RouteService` 尝试高德路线 API。
4. 如果高德路线 API 不可用，使用 Haversine 直线距离和道路系数进行 fallback 估算。
5. `ItineraryReviewAgent` 根据每日总交通时间和总距离生成路线类问题。

这种关系让审查 Agent 可以利用已有路线能力，但不会改变 `TripPlanResponse` 字段结构。

## 为什么行程审查独立为 Agent

行程审查和行程生成属于不同职责：

- `PlannerCoordinatorAgent` 负责生成计划。
- `ItineraryReviewAgent` 负责评估当前计划是否合理。
- 用户编辑后的行程不需要重新生成，只需要独立审查。
- 独立接口 `POST /api/trip/review` 可以被页面展示、导出、历史行程加载等场景复用。
- 后续接入 LLM 或更复杂规则时，不需要改动 `POST /api/trip/generate` 的响应结构。

## 规则型审查和未来 LLM 审查

当前审查为规则型实现，优点是稳定、可解释、无需外部模型 Key。

后续可以在保持接口不变的前提下扩展：

- 使用 LLM 将规则结果整理成更自然的说明。
- 使用 LLM 生成分日期的优化方案。
- 使用 LLM 根据用户偏好调整建议语气和优先级。
- 将规则审查结果作为 LLM 输入，避免模型凭空判断。
- 在 LLM 不可用时继续返回规则型审查结果。

## Tools 层职责

位置：`backend/app/tools`

### AmapTool

- 封装高德地图相关能力。
- 支持 POI 搜索、地理编码、路线规划占位。
- `USE_MOCK_TOOLS=false` 且 `AMAP_API_KEY` 存在时尝试调用真实高德 Web 服务 API。
- API 失败、无 Key、超时、解析失败或数据不足时自动 fallback。

### WeatherTool

- 封装天气查询能力。
- `USE_MOCK_TOOLS=false` 且 `AMAP_API_KEY` 存在时，通过高德地理编码获取目的地 adcode，再调用高德天气 API 获取真实天气预报（`extensions=all`，最多 4 天预报）。
- 如果预报天数不足用户行程天数，自动用最后一天天气补足；如果 `extensions=all` 无数据，尝试 `extensions=base` 获取实时天气作为参考。
- 返回数据始终保持 `date`、`condition`、`temperature`、`suggestion` 四个字段，与 `WeatherInfo` 模型兼容。
- `suggestion` 根据天气类型自动生成（如降雨 → 携带雨具，晴天 → 防晒补水，大风 → 避免高处活动等）。
- 无 Key、`USE_MOCK_TOOLS=true`、API 请求失败或解析异常时自动 fallback 到 mock 天气。
- 不在日志中输出 API Key，不输出含 Key 的完整 URL。

### UnsplashTool

- 封装图片搜索能力。
- 当前不接入 `TripPlanResponse`。
- 无 Key 或请求失败时返回空列表或 mock 数据。

### LLMTool

- 封装大模型调用能力。
- 当前主流程不依赖 LLM。
- `TripChatEditAgent` 在配置 `LLM_API_KEY` 且 `USE_MOCK_TOOLS=false` 时使用 LLM 理解自然语言修改指令。
- 无 Key、LLM 调用失败或返回不可解析 JSON 时，`TripChatEditAgent` 自动使用 `rule_fallback`。
- 无 Key 时返回 mock 文本。

## fallback 机制

项目的 fallback 目标是：即使没有外部 API Key 或外部服务失败，核心行程生成接口也必须可用。

触发 fallback 的常见情况：

- `USE_MOCK_TOOLS=true`
- 缺少 `AMAP_API_KEY`
- 高德 API 网络请求失败
- 高德 API 返回非成功状态
- 外部 API 超时
- 返回字段缺失或经纬度解析失败
- 真实结果数量不足
- 天气 API 无法解析 adcode
- 天气 API 返回无 forecasts 且无 lives

fallback 后系统仍会返回完整的 `TripPlanResponse`，前端可继续展示行程、预算和点位列表。

## 静态地图导出流程

1. 用户生成或编辑行程。
2. 前端根据当前行程重算 `map_points`。
3. `ExportMapPreview` 将当前 `map_points` 发送到 `POST /api/map/static-preview`。
4. 后端 `MapExportService` 读取 `backend/.env` 中的 `AMAP_API_KEY`。
5. 后端调用高德静态地图 API，并把图片转换为 base64 data URL。
6. 前端将 `image_data_url` 放入导出区域的 `img` 标签中。
7. `ExportButton` 在导出前等待静态地图图片加载完成。
8. `html2canvas` 截取导出区域，PDF / PNG 中包含可视化路线地图。

## 为什么不在前端拼接高德静态地图 URL

高德静态地图 URL 需要携带后端 Web 服务 API Key。如果前端直接拼接 URL，Key 会暴露在浏览器源码、网络请求和导出内容中。

当前设计将静态地图请求放在后端完成：

- 前端只提交点位数据。
- 后端读取本地环境变量中的 `AMAP_API_KEY`。
- 后端返回不含 Key 的 base64 data URL。
- 前端只负责展示图片。

这样可以保留导出地图能力，同时避免把真实后端 API Key 暴露给浏览器。

## fallback SVG 机制

当高德静态地图不可用时，后端会生成简化 SVG 路线图。

触发条件包括：

- `USE_MOCK_TOOLS=true`
- 后端缺少 `AMAP_API_KEY`
- 点位经纬度无效
- 高德静态地图请求失败或超时
- 高德返回内容不是图片

fallback SVG 会使用白色背景、路线折线、点位圆点、序号和地点名称，确保 PDF / PNG 导出中仍有直观的路线地图，而不是只有经纬度列表。
