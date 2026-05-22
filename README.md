# 智能旅行助手 / HelloAgents Trip Planner

一个基于 **Vue3 + TypeScript + FastAPI + 多智能体架构** 的智能旅行规划系统。

用户输入目的地、出行日期、预算、人数和兴趣偏好后，系统会生成包含景点、天气、酒店、预算和地图点位的旅行计划。前端支持地图可视化、点位 fallback、行程本地编辑、预算和地图点位自动重算、行程合理性审查，以及 PDF / PNG 导出。

> 当前项目已接入高德地图 Web 服务 API（POI、路线、静态地图、天气），并保留 mock / SVG fallback。HelloAgents、LLM、Unsplash、数据库等能力已预留工具层结构，但当前主流程不依赖它们。

## 功能模块

- **智能行程规划**：根据目的地、日期、预算、人数和兴趣偏好生成结构化旅行计划。
- **多智能体协作**：由 `PlannerCoordinatorAgent` 协调景点（`ScenicSearchAgent`）、餐饮（`FoodSearchAgent`）、天气（`WeatherQueryAgent`）、酒店（`HotelRecommendAgent`）等 Agent 生成完整行程。
- **高德地图 POI 搜索**：`AmapTool` 在配置 Key 且关闭 mock 时尝试调用真实高德 Web 服务 API。
- **高德天气 API**：`WeatherTool` 支持通过高德天气 API 获取真实天气预报（含未来 4 天预报和实时天气），自动解析 adcode；无 Key 或 `USE_MOCK_TOOLS=true` 时 fallback 到 mock 天气。出行日期超出预报范围时，系统使用最近可用天气或通用出行建议。
- **地图可视化**：前端配置高德 JS Key 后显示地图 marker 和游览折线；未配置时 fallback 为点位列表。
- **导出专用静态地图预览**：导出区域通过后端 `POST /api/map/static-preview` 获取高德静态地图 data URL；失败时使用后端生成的简化 SVG 路线图。
- **路线距离与交通时间估算**：通过后端路线估算接口计算每日交通摘要，并在失败时 fallback 到本地直线距离估算。
- **行程合理性审查 Agent**：通过 `ItineraryReviewAgent` 对当前编辑后的行程进行规则审查，输出评分、风险等级、问题列表和优化建议。
- **预算计算**：后端生成预算摘要，前端编辑行程后同步重算门票、总费用和是否超预算。
- **对话式修改行程**：用户可通过自然语言指令修改行程，后端 `TripChatEditAgent` 智能解析并应用修改，有 LLM 时优先使用 LLM，无 LLM Key 时自动 fallback 到规则引擎。
- **行程编辑**：支持删除、编辑、上移 / 下移、添加自定义行程项。
- **历史行程保存**：使用浏览器 localStorage 保存、加载、删除和清空历史行程。
- **PDF / PNG 导出**：导出当前编辑后的旅行计划，并在导出时隐藏编辑控件。
- **mock fallback 机制**：无 API Key、网络失败、API 返回异常或数据不足时自动 fallback，不阻断主流程。
- **环境变量配置**：后端和前端分别通过 `.env` 配置 API Key、服务地址和 mock 开关。

## 技术栈

| 层级 | 技术 |
| --- | --- |
| 前端 | Vue3、TypeScript、Vite、Axios、高德地图 JS API、html2canvas、jsPDF |
| 后端 | Python、FastAPI、Pydantic、python-dotenv、高德 Web 服务 API、高德静态地图 API |
| 架构 | Agent 层、Tools 层、Mock fallback |

## 技术亮点

- **规则型审查 Agent**：`ItineraryReviewAgent` 不依赖 LLM，基于预算、行程密度、餐饮、天气、门票、坐标和路线压力进行可解释评分。
- **后端 Key 隔离**：高德 Web 服务和静态地图 Key 只在后端读取，前端不会拼接或接触后端 API Key。
- **渐进增强**：地图、天气、静态地图、路线估算、审查结果都带有 fallback，外部服务异常时主流程仍可用。
- **天气影响联动**：真实天气数据会联动影响行程审查结果（恶劣天气预警）和出行建议（雨具、防晒、保暖提示），审查 Agent 和解释 Agent 自动根据天气生成针对性建议。
- **POI 分类搜索**：`ScenicSearchAgent`、`FoodSearchAgent`、`HotelRecommendAgent` 职责分离，景点和餐饮不再混淆。餐饮偏好自动交给 `FoodSearchAgent` 搜索真实餐饮 POI，`PlannerCoordinatorAgent` 合理编排每日上午景点→中午餐饮→下午景点→晚上夜景/自由活动的行程节奏。
- **编辑后重算**：前端本地编辑后自动重算 `map_points`、`budget_summary`，并触发路线摘要和审查结果刷新。
- **LLM-first / rule-fallback 混合修改**：`TripChatEditAgent` 在配置 `LLM_API_KEY` 时优先使用 LLM 理解用户自然语言指令；LLM 不可用或 `USE_MOCK_TOOLS=true` 时自动 fallback 到规则引擎，涵盖轻松行程、预算控制、美食、夜景、雨天、删除重复、按名称删除等常见需求。

## 系统架构

```mermaid
flowchart TD
    A["前端 Vue3 + TypeScript"] --> B["FastAPI API"]
    B --> C["TripService"]
    C --> D["PlannerCoordinatorAgent"]
    D --> E["ScenicSearchAgent"]
    D --> F["WeatherQueryAgent"]
    D --> G["HotelRecommendAgent"]
    D --> AC["FoodSearchAgent"]
    E --> H["AmapTool"]
    AC --> H
    G --> H
    F --> I["WeatherTool"]
    G --> H
    D --> J["BudgetService"]
    H --> K["高德地图 API / mock fallback"]
    I --> L["高德天气 API / mock fallback"]
    D --> M["LLMTool / UnsplashTool 预留"]
    M --> N["mock fallback"]
    A --> O["ExportMapPreview"]
    O --> P["POST /api/map/static-preview"]
    P --> Q["MapExportService"]
    Q --> R["高德静态地图 API"]
    Q --> S["fallback SVG 路线图"]
    A --> T["ItineraryReviewPanel"]
    T --> U["POST /api/trip/review"]
    U --> V["ItineraryReviewAgent"]
    V --> W["RouteService"]
    W --> X["高德路线 API / fallback distance"]
    A --> Y["TripChatEditPanel"]
    Y --> Z["POST /api/trip/chat-edit"]
    Z --> AA["TripChatEditAgent"]
    AA --> AB["LLMTool / rule fallback"]
```

## 数据流转

1. 用户填写旅行需求表单。
2. 前端调用 `POST /api/trip/generate`。
3. 后端使用 Pydantic 校验 `TripGenerateRequest`。
4. `TripService` 调用 `PlannerCoordinatorAgent`。
5. `PlannerCoordinatorAgent` 拆解任务并协调多个 Agent。
6. `ScenicSearchAgent` 通过 `AmapTool` 搜索 POI，失败时使用 mock fallback。
7. `WeatherQueryAgent` 生成日期范围内的天气信息。
8. `HotelRecommendAgent` 根据预算和人数推荐酒店。
9. `BudgetService` 计算预算摘要。
10. 后端返回统一的 `TripPlanResponse`。
11. 前端展示行程、地图点位和预算明细。
12. 用户本地编辑行程后，前端重算 `map_points` 和 `budget_summary`。
13. 前端调用 `POST /api/map/route-summary` 获取路线距离和交通时间摘要。
14. 前端调用 `POST /api/trip/review`，将当前编辑后的 `tripPlan` 发送给后端。
15. `ItineraryReviewAgent` 审查行程，返回评分、风险等级、问题列表和优化建议。
16. 前端展示审查结果，并将其放入 PDF / PNG 导出区域。
17. `ExportMapPreview` 将当前编辑后的 `map_points` 发送到 `POST /api/map/static-preview`。
18. 后端 `MapExportService` 调用高德静态地图 API 生成地图图片，失败时生成 fallback SVG 路线图。
19. 前端将后端返回的 `image_data_url` 放入导出区域。
20. 用户导出当前编辑后的 PDF / PNG 旅行计划，导出内容包含可视化路线地图、交通摘要和审查结果。

**对话式修改数据流：**

21. 用户在 `TripChatEditPanel` 输入自然语言修改指令，或选择快捷指令。
22. 前端调用 `POST /api/trip/chat-edit`，提交当前 `tripPlan` 和 `instruction`。
23. 后端 `TripChatEditAgent` 尝试 LLM 修改（需要 `LLM_API_KEY` 且 `USE_MOCK_TOOLS=false`）。
24. LLM 不可用、调用失败或返回不可解析 JSON 时，自动使用 `rule_fallback` 规则引擎。
25. 后端返回修改后的 `TripPlanResponse`、`change_summary`、`applied_actions` 和 `source`。
26. 前端接收新的 `tripPlan` 并更新当前行程显示。
27. 地图点位、预算摘要、路线摘要、行程审查、行程解释自动刷新。
28. 对话式修改后的行程可保存历史，也可导出 PDF / PNG（对话面板本身不进入导出区域）。

## 项目目录结构

```text
helloagents-trip-planner/
├── backend/
│   ├── .env.example
│   ├── .dockerignore
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py
│       ├── config.py
│       ├── api/
│       │   ├── map.py
│       │   └── trip.py
│       ├── agents/
│       │   ├── __init__.py
│       │   ├── scenic_agent.py
│       │   ├── food_agent.py
│       │   ├── weather_agent.py
│       │   ├── hotel_agent.py
│       │   ├── planner_agent.py
│       │   ├── review_agent.py
│       │   ├── chat_edit_agent.py
│       │   └── explanation_agent.py
│       ├── models/
│       │   ├── map.py
│       │   ├── review.py
│       │   ├── chat_edit.py
│       │   ├── explanation.py
│       │   └── trip.py
│       ├── services/
│       │   ├── map_export_service.py
│       │   ├── route_service.py
│       │   ├── trip_service.py
│       │   └── budget_service.py
│       └── tools/
│           ├── __init__.py
│           ├── amap_tool.py
│           ├── weather_tool.py
│           ├── unsplash_tool.py
│           └── llm_tool.py
│   ├── scripts/
│   │   └── smoke_test_trip_generation.py
├── frontend/
│   ├── .env.example
│   ├── .dockerignore
│   ├── Dockerfile
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── tsconfig.json
│   ├── tsconfig.node.json
│   ├── vite.config.ts
│   └── src/
│       ├── App.vue
│       ├── main.ts
│       ├── style.css
│       ├── components/
│       │   ├── BudgetPanel.vue
│       │   ├── ExportButton.vue
│       │   ├── ExportMapPreview.vue
│       │   ├── ItineraryCard.vue
│       │   ├── ItineraryReviewPanel.vue
│       │   ├── MapPanel.vue
│       │   ├── RouteSummaryPanel.vue
│       │   ├── SavedTripsPanel.vue
│       │   ├── TripChatEditPanel.vue
│       │   ├── TripForm.vue
│       │   └── ItineraryExplanationPanel.vue
│       ├── services/
│       │   ├── mapApi.ts
│       │   ├── reviewApi.ts
│       │   ├── routeApi.ts
│       │   ├── chatEditApi.ts
│       │   └── tripApi.ts
│       ├── types/
│       │   ├── review.ts
│       │   ├── route.ts
│       │   ├── chatEdit.ts
│       │   └── trip.ts
│       └── utils/
│           ├── budgetUtils.ts
│           ├── storageUtils.ts
│           └── tripUtils.ts
├── docs/
│   ├── architecture.md
│   ├── api.md
│   ├── development.md
│   └── images/
│       └── .gitkeep
├── scripts/
│   ├── start_backend.bat
│   └── start_frontend.bat
├── .github/
│   └── workflows/
│       └── ci.yml
├── docker-compose.yml
├── .gitignore
└── README.md
```

## 环境变量配置

### 后端

复制 `backend/.env.example` 为 `backend/.env`，并按需填写：

```env
AMAP_API_KEY=
UNSPLASH_ACCESS_KEY=
LLM_API_KEY=
LLM_BASE_URL=
LLM_MODEL=
USE_MOCK_TOOLS=true
```

说明：

- `backend/.env` 不要提交到 Git。
- 没有 API Key 时，将 `USE_MOCK_TOOLS=true` 即可使用 mock 模式。
- `USE_MOCK_TOOLS=false` 且存在 `AMAP_API_KEY` 时，后端会尝试调用真实高德 Web 服务 API（POI、路线、天气、静态地图）。
- 导出专用静态地图和天气查询也使用后端 `AMAP_API_KEY`，但 Key 不会返回给前端。
- 高德 API 请求失败时会自动 fallback，不影响 `POST /api/trip/generate`。

### 前端

复制 `frontend/.env.example` 为 `frontend/.env`，并按需填写：

```env
VITE_API_BASE_URL=http://127.0.0.1:8010/api
VITE_AMAP_JS_KEY=
VITE_AMAP_SECURITY_CODE=
```

说明：

- `frontend/.env` 不要提交到 Git。
- 没有 `VITE_AMAP_JS_KEY` 时，地图组件会 fallback 为点位列表。
- 如果后端使用备用端口，请同步修改 `VITE_API_BASE_URL`。

## 启动后端

Windows 下运行：

```bat
cd /d D:\helloagents-trip-planner\backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8010
```

健康检查：

[http://127.0.0.1:8010/api/health](http://127.0.0.1:8010/api/health)

## 启动前端

Windows 下运行：

```bat
cd /d D:\helloagents-trip-planner\frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5174 --strictPort
```

如果使用备用后端端口，可先设置：

```bat
set VITE_API_BASE_URL=http://127.0.0.1:8010/api
npm run dev -- --host 127.0.0.1 --port 5174 --strictPort
```

## API 接口说明

### GET `/api/health`

返回后端健康状态。

```json
{
  "status": "ok",
  "message": "backend is running"
}
```

### POST `/api/trip/generate`

生成旅行计划。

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

响应为 `TripPlanResponse`，核心字段包括：

- `trip_id`
- `destination`
- `start_date`
- `end_date`
- `people_count`
- `preferences`
- `days`
- `hotel`
- `budget_summary`
- `map_points`

更多接口和字段说明见 [docs/api.md](docs/api.md)。

### POST `/api/map/static-preview`

根据当前 `map_points` 生成导出专用静态地图预览。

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

响应示例：

```json
{
  "image_data_url": "data:image/png;base64,...",
  "source": "amap_static",
  "message": "ok"
}
```

如果高德静态地图不可用，后端会返回 `source=fallback_svg` 的 SVG data URL。前端可直接将 `image_data_url` 用于 `img` 标签展示，后端不会把 `AMAP_API_KEY` 返回给前端。

### POST `/api/trip/review`

审查当前编辑后的旅行计划，返回评分、风险等级、每日摘要、问题列表和优化建议。

请求示例：

```json
{
  "trip_plan": {
    "...": "TripPlanResponse"
  }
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
- 本阶段为规则型审查，不依赖 LLM。
- 审查结果会随前端编辑、删除、排序、历史加载和恢复原始行程自动刷新。

### POST `/api/trip/chat-edit`

使用自然语言对话式修改行程。

请求示例：

```json
{
  "trip_plan": {
    "...": "TripPlanResponse"
  },
  "instruction": "第二天太累了，帮我轻松一点"
}
```

响应示例：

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

说明：

- `source` 可取 `llm` 或 `rule_fallback`。
- 配置 `LLM_API_KEY` 且 `USE_MOCK_TOOLS=false` 时，后端优先尝试 LLM 修改。
- 没有 `LLM_API_KEY`、LLM 调用失败或返回不可解析 JSON 时，自动使用 `rule_fallback` 规则引擎。
- `rule_fallback` 支持轻松行程、预算控制、美食、夜景、雨天/室内、删除重复、按名称删除等常见指令。
- 后端不会返回任何 API Key。
- 修改后的 `trip_plan` 保持 `TripPlanResponse` 完整结构。

## Docker 启动

项目支持 Docker Compose 一键启动前后端服务。

```bat
cd /d D:\helloagents-trip-planner
docker compose up --build
```

启动后：
- 后端：`http://127.0.0.1:8010/api/health`
- 前端：`http://127.0.0.1:5174`

说明：
- `docker-compose.yml` 中默认设置 `USE_MOCK_TOOLS=true`，无需配置外部 API Key 即可运行。
- 如需使用真实高德 API 或 LLM，在 `backend/.env` 中配置对应 Key 后重启容器。
- `frontend/Dockerfile` 使用多阶段构建（node build + nginx serve），镜像体积小。
- `backend/Dockerfile` 基于 `python:3.11-slim`，不包含 `.env` 和 `.venv`。
- 前后端均已添加 `.dockerignore`，排除本地开发目录和缓存。

## GitHub Actions CI

项目配置了 `.github/workflows/ci.yml`，在 push 和 PR 时自动运行：

- **后端**：Python 3.11 语法检查（`python -m compileall app`）。
- **前端**：Node 18 TypeScript 编译 + Vite 构建（`npm run build`）。
- 使用 mock 模式，不需要任何 API Key。
- workflow 不包含任何密钥。

## Windows 启动脚本

项目根目录 `scripts/` 提供了两个一键启动脚本：

```bat
:: 启动后端（首次需创建 .venv 并 pip install）
scripts\start_backend.bat

:: 启动前端（首次需 npm install）
scripts\start_frontend.bat
```

脚本说明：
- `start_backend.bat`：自动激活 `.venv`，在 `127.0.0.1:8010` 启动后端。
- `start_frontend.bat`：自动设置 `VITE_API_BASE_URL=http://127.0.0.1:8010/api`，在 `127.0.0.1:5174` 启动前端。
- 首次使用前需先创建虚拟环境和安装依赖（参见上方"启动后端""启动前端"章节）。
- 脚本不含任何 API Key。

## 开发验收（Smoke Test）

```bat
:: 前提：后端已启动
cd /d D:\helloagents-trip-planner\backend
.venv\Scripts\activate
python scripts\smoke_test_trip_generation.py
```

该脚本批量测试重庆、成都、北京、上海、西安 5 个城市的行程生成质量，自动检查 spot/restaurant 分类、酒店、地图点位、每日餐饮等，输出 PASS/FAIL。不包含任何 API Key。

系统已通过上述 5 个城市的 smoke test，验证景点、餐饮、酒店分类生成正常，spot 均为景点/地标/博物馆/公园，restaurant 均为火锅/餐厅/本地小吃，每日均有餐饮安排。

## 功能截图

截图待补充。建议后续放入以下路径：

| 页面 | 路径 |
| --- | --- |
| 首页 / 表单 | `docs/images/home.png` |
| 行程结果 | `docs/images/result.png` |
| 地图可视化 | `docs/images/map.png` |
| PDF / PNG 导出 | `docs/images/export.png` |
| 导出静态地图 | `docs/images/static-map-export.png` |
| 对话式修改行程 | `docs/images/chat-edit.png` |
| 行程合理性审查 | `docs/images/review.png` |

当前已创建 `docs/images/.gitkeep` 用于保留图片目录。

## 后续优化方向

- 接入 LLM 生成更自然的行程说明。
- 接入 Unsplash 景点图片。
- 增加用户登录和云端历史行程同步。
- 增加数据库持久化。
- 增加移动端适配。
- 增加单元测试和接口测试。
- 扩展 CI：增加 Docker 镜像构建验证、端到端测试。
