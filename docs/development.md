# 本地开发指南

## 本地环境

建议环境：

- Python 3.11 或更高版本
- Node.js 18 或更高版本
- npm 9 或更高版本

项目路径：

```text
D:\helloagents-trip-planner
```

## 后端启动

Windows 下运行：

```bat
cd /d D:\helloagents-trip-planner\backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8010
```

健康检查：

```text
http://127.0.0.1:8010/api/health
```

## 前端启动

Windows 下运行：

```bat
cd /d D:\helloagents-trip-planner\frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5174 --strictPort
```

如果后端运行在 `8010` 端口，可以设置：

```bat
set VITE_API_BASE_URL=http://127.0.0.1:8010/api
npm run dev -- --host 127.0.0.1 --port 5174 --strictPort
```

## 环境变量

### 后端 `backend/.env`

参考 `backend/.env.example`：

```env
AMAP_API_KEY=
UNSPLASH_ACCESS_KEY=
LLM_API_KEY=
LLM_BASE_URL=
LLM_MODEL=
USE_MOCK_TOOLS=true
```

说明：

- `backend/.env` 不要提交。
- 无高德 Key 时使用 `USE_MOCK_TOOLS=true`。
- `USE_MOCK_TOOLS=false` 且存在 `AMAP_API_KEY` 时，后端会尝试调用真实高德 Web 服务 API。
- `AMAP_API_KEY` 同时用于后端 POI 搜索、天气查询和导出专用高德静态地图预览。
- 高德 API 请求失败会自动 fallback 到 mock 数据。

### 前端 `frontend/.env`

参考 `frontend/.env.example`：

```env
VITE_API_BASE_URL=http://127.0.0.1:8010/api
VITE_AMAP_JS_KEY=
VITE_AMAP_SECURITY_CODE=
```

说明：

- `frontend/.env` 不要提交。
- 无 `VITE_AMAP_JS_KEY` 时，地图组件会显示点位列表和友好提示。
- 如果配置了高德 JS Key，前端会尝试加载真实地图。
- `VITE_AMAP_JS_KEY` 只用于浏览器里的交互地图，不用于导出专用静态地图。

## 常见问题

### 端口被占用

后端可使用备用端口：

```bat
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8010
```

前端可使用备用端口：

```bat
npm run dev -- --host 127.0.0.1 --port 5174 --strictPort
```

### 前端请求不到后端

检查 `VITE_API_BASE_URL` 是否与后端实际地址一致。

示例：

```bat
set VITE_API_BASE_URL=http://127.0.0.1:8010/api
```

### 无前端地图 Key

这是允许的。地图组件会 fallback 为点位列表，并显示未配置地图 Key 的提示。

### 无后端高德 Key

这是允许的。将后端设置为 mock 模式：

```env
USE_MOCK_TOOLS=true
```

### 高德 API 请求失败

后端会自动 fallback 到 mock 数据。常见原因包括：

- Key 未配置或无效
- 网络失败
- 高德接口返回非成功状态
- 请求超时
- 返回数据缺少经纬度

### PDF / PNG 导出不包含地图底图

交互式 JS 地图在浏览器截图时可能受跨域或 Canvas 限制。当前项目已增加导出专用静态地图预览：前端会将 `map_points` 发送给后端，由后端生成高德静态地图或 fallback SVG，再放入导出区域。

如果 PDF / PNG 中仍然没有地图图片，请检查：

- 后端是否已启动并能访问 `POST /api/map/static-preview`。
- 前端 `VITE_API_BASE_URL` 是否指向正确后端地址。
- 当前行程是否存在有效 `map_points`。
- 浏览器控制台是否有接口请求失败。
- 导出前静态地图图片是否已经加载完成。

### 高德静态地图不可用时为什么会出现简化路线图

这是预期行为。后端无法获取高德静态地图时，会自动返回 `source=fallback_svg` 的简化路线图。

常见原因：

- `USE_MOCK_TOOLS=true`
- 后端没有配置 `AMAP_API_KEY`
- 高德静态地图接口请求失败或超时
- 高德返回内容不是图片
- 点位坐标无效

简化路线图由后端本地生成，不依赖外部 API，目的是保证导出文件里始终有直观的路线可视化内容。

### backend/.env 中 AMAP_API_KEY 的作用

`backend/.env` 中的 `AMAP_API_KEY` 是后端使用的高德 Web 服务 Key。

当前用途：

- 后端 POI 搜索。
- 后端地理编码。
- 后端导出专用高德静态地图预览。

该 Key 不会返回给前端，也不要写入 README、源码或日志。

### VITE_AMAP_JS_KEY 和 AMAP_API_KEY 有什么区别

`frontend/.env` 中的 `VITE_AMAP_JS_KEY` 是前端浏览器加载高德 JS API 的 Key，用于页面里的交互式地图。

`backend/.env` 中的 `AMAP_API_KEY` 是后端调用高德 Web 服务 API 的 Key，用于 POI、地理编码和静态地图导出。

两者用途不同：

- `VITE_AMAP_JS_KEY` 会出现在浏览器环境中，只用于前端地图增强。
- `AMAP_API_KEY` 只应留在后端环境中，不暴露给浏览器。
- 导出专用静态地图使用后端 `AMAP_API_KEY`，前端只接收后端返回的 base64 data URL。

### 行程审查结果不刷新怎么办

行程审查由前端 `ItineraryReviewPanel` 自动调用 `POST /api/trip/review` 完成。若页面上的评分或问题列表没有刷新，可以检查：

- 后端是否已启动，并能访问 `POST /api/trip/review`。
- 前端 `VITE_API_BASE_URL` 是否指向当前后端地址。
- 浏览器控制台是否有接口请求失败。
- 当前页面是否已有 `tripPlan`，空行程不会触发有效审查。
- 编辑、删除、排序后稍等片刻，组件有短暂 debounce，避免每次输入都立即请求。

### 为什么评分会下降

评分从 100 分开始，根据问题级别扣分：

- `info`：轻微提示。
- `warning`：需要注意的问题。
- `danger`：高风险问题。

常见扣分原因包括预算超支、某天行程过密、重复景点、缺少餐饮安排、恶劣天气下户外行程过多、单日门票费用较高、景点缺少坐标、当天路线跨度或交通时间过长。

### 为什么某些景点提示缺少坐标

前端允许用户添加自定义行程项，新增项的 `latitude` 和 `longitude` 默认为 `null`。如果行程项是景点类型但没有经纬度，审查 Agent 会提示坐标缺失。

缺少坐标的点仍会展示在行程里，但不会进入：

- 地图 marker。
- `map_points`。
- 路线距离和交通时间估算。
- 导出专用静态地图路线。

### 为什么路线问题会影响审查结果

行程合理性不仅取决于景点数量，也取决于点位之间的移动成本。`ItineraryReviewAgent` 会复用 `RouteService`，根据当前 `map_points` 估算每日路线距离和交通时间。

如果某天交通时间过长或路线跨度过大，审查结果会生成 `route` 类问题，并降低评分。这样可以提示用户减少跨区域景点、调整住宿位置或重新排序点位。

### 未来如何接入 LLM 做自然语言审查

当前审查是规则型实现，不依赖 LLM。未来可以在不改变 `POST /api/trip/review` 响应结构的前提下扩展：

- 先运行规则型审查，得到结构化 `issues` 和 `day_summaries`。
- 将规则结果、用户偏好和行程摘要传给 `LLMTool`。
- 让 LLM 生成更自然的总结和优化建议。
- 如果 LLM API 失败，继续返回规则型审查结果，保证主流程可用。

### 对话式修改没有生效怎么办

对话式修改由前端 `TripChatEditPanel` 调用 `POST /api/trip/chat-edit` 完成。如果输入指令后行程没有变化，可以检查：

- 后端是否已启动，并能访问 `POST /api/trip/chat-edit`。
- 前端 `VITE_API_BASE_URL` 是否指向当前后端地址。
- 浏览器控制台是否有接口请求失败。
- 当前页面是否已有 `tripPlan`，空行程无法触发修改。
- 指令是否在 `rule_fallback` 支持的范围内（参见下方"rule_fallback 支持哪些指令"）。
- `warnings` 字段是否有提示信息（如"暂未理解该修改需求"）。

### 为什么没有 LLM Key 也能修改行程

`TripChatEditAgent` 采用 LLM-first / rule-fallback 混合策略：

- 如果配置了 `LLM_API_KEY` 且 `USE_MOCK_TOOLS=false`，后端优先尝试调用 LLM 理解自然语言指令并修改行程。
- 如果没有配置 `LLM_API_KEY`、`USE_MOCK_TOOLS=true`、LLM 调用失败或 LLM 返回不可解析 JSON，后端自动使用 `rule_fallback` 规则引擎。
- `rule_fallback` 基于内置关键词匹配规则，不依赖任何外部 API。
- 这是有意为之的设计：没有 LLM Key 时，用户仍可通过 `rule_fallback` 完成常见的行程修改操作。

### rule_fallback 支持哪些指令

`rule_fallback` 基于关键词匹配，当前支持以下指令类型：

| 指令类型 | 触发关键词 | 修改行为 |
| --- | --- | --- |
| 轻松行程 | 轻松、太累、减少景点、少一点、别太满、放松 | 每日删减 1 个非餐饮行程项 |
| 预算控制 | 预算、便宜、省钱、降低预算、少花 | 降低门票价格和酒店每晚价格 |
| 多安排美食 | 美食、多安排美食、加餐饮、加小吃、吃、餐厅 | 为缺餐饮的日期添加餐厅项 |
| 多安排夜景 | 夜景、夜游、晚上 | 在最后一天添加夜景观赏时间 |
| 删除重复景点 | 删除重复、去重、重复景点 | 删除同名的重复行程项 |
| 雨天/室内 | 雨天、下雨、室内、避雨 | 为缺少室内活动的日期添加室内备选 |
| 按名称删除 | 删除、去掉、移除、不要 + 行程项名称 | 按名称精确匹配删除对应行程项 |

### 为什么某些复杂指令无法理解

`rule_fallback` 使用简单的关键词匹配，不是真正的自然语言理解。以下情况规则引擎无法处理：

- 指令中包含多个意图的复杂组合。
- 指令中没有匹配到任何内置关键词。
- 指令依赖上下文信息（如"把刚才那个改回来"）。

解决方案：

- 使用前端提供的快捷指令，它们已经内置了匹配关键词。
- 尝试更具体的表达，例如"第二天减少一个景点"、"把预算降低一些"。
- 配置 `LLM_API_KEY` 并将 `USE_MOCK_TOOLS=false`，让 LLM 理解更复杂的自然语言指令。
- 对话式修改不会修改原始生成结果，如果修改不满意可刷新页面重新生成行程。

### 如何配置 LLM_API_KEY

在 `backend/.env` 中配置以下环境变量：

```env
LLM_API_KEY=你的API密钥
LLM_BASE_URL=你的API地址（可选）
LLM_MODEL=模型名称（可选）
USE_MOCK_TOOLS=false
```

说明：

- `LLM_API_KEY`：大模型 API 密钥。不配置时 `TripChatEditAgent` 自动使用 `rule_fallback`。
- `LLM_BASE_URL`：大模型 API 地址，如果使用兼容 OpenAI 接口的服务可填写。
- `LLM_MODEL`：指定使用的模型名称。
- `USE_MOCK_TOOLS=false`：必须设置为 `false`，否则即使有 `LLM_API_KEY` 也不会调用 LLM。
- 配置完成后重启后端即可生效。
- **不要将 `LLM_API_KEY` 写入任何文档、README、源码注释或 Git 提交中。**

### 为什么不要把 LLM_API_KEY 写到前端

- 前端代码运行在用户浏览器中，所有前端环境变量（`VITE_*`）都会被打包进 JavaScript bundle，任何人都可以通过浏览器开发者工具查看。
- 如果把 `LLM_API_KEY` 放在前端，等同于将密钥公开发布到互联网。
- 正确的做法是将 `LLM_API_KEY` 只放在 `backend/.env` 中，由后端调用 LLM API，前端通过 `/api/trip/chat-edit` 接口间接使用 LLM 能力。
- 同样，`AMAP_API_KEY` 只应放在后端，前端只用 `VITE_AMAP_JS_KEY` 做交互地图展示。
- 后端不会将任何 API Key 返回给前端。

### 天气数据是真实数据还是 mock 数据

取决于后端配置：

- 如果 `USE_MOCK_TOOLS=true` 或未配置 `AMAP_API_KEY`，天气数据来自 `WeatherTool._mock_weather`，为模拟数据。
- 如果 `USE_MOCK_TOOLS=false` 且配置了 `AMAP_API_KEY`，`WeatherTool` 会：
  1. 通过高德地理编码获取目的地 adcode（城市编码）。
  2. 调用高德天气查询接口（`extensions=all`），获取最多 4 天天气预报。
  3. 根据用户行程日期匹配预报，超出部分用最后一天天气补足。
  4. 如果 `extensions=all` 无数据，尝试 `extensions=base` 获取实时天气作为参考。
- 天气 API 失败时会自动 fallback 到 mock 天气，不会影响行程生成。
- 天气数据不影响 `TripPlanResponse` 字段结构。

### 天气会影响哪些功能

真实天气数据会联动影响以下模块：

- **行程审查（ItineraryReviewAgent）**：检测到雨、雷、暴雨、大风、雪、高温、低温、寒、沙尘等恶劣天气且户外点位较多时，生成 weather 类型 warning，并给出针对性建议（如替换为室内活动、注意防暑/保暖等）。
- **行程解释（ItineraryExplanationAgent）**：`weather_advice` 根据具体天气类型生成出行天气建议；`packing_tips` 根据天气自动补充雨具、防晒用品、保暖衣物、防风外套等携带建议。
- **每日行程展示**：前端 `ItineraryCard` 展示每日天气（condition、temperature、suggestion）。

### AMAP_API_KEY 支持哪些高德 API

`backend/.env` 中的 `AMAP_API_KEY` 是一个 Web 服务 Key，同时用于以下高德 API：

- **POI 搜索**（`AmapTool.search_pois`）：`/v3/place/text`
- **地理编码**（`AmapTool.geocode`）：`/v3/geocode/geo`
- **天气查询**（`WeatherTool._fetch_weather`）：`/v3/weather/weatherInfo`
- **静态地图**（`MapExportService`）：`/v3/staticmap`

所有这些调用都在后端完成，前端不会接触 `AMAP_API_KEY`。

### POI 搜索为什么景点和餐饮分开

`ScenicSearchAgent`、`FoodSearchAgent`、`HotelRecommendAgent` 各自负责不同类型的 POI 搜索：

- **ScenicSearchAgent**：只搜索景点类 POI（景点、公园、博物馆、历史建筑、地标、观景台、古镇等），使用对应的 POI 关键词。
- **FoodSearchAgent**：只搜索餐饮类 POI（美食、火锅、小吃、夜市、餐厅、本地菜等），所有结果 type 标记为 `restaurant`。
- **HotelRecommendAgent**：尝试通过 POI 搜索真实酒店，按人均预算判断档次。

分离原因：
- 之前 ScenicSearchAgent 会用"美食""火锅"等偏好关键词直接搜索景点，导致餐饮店混入景点列表。
- 分离后，用户偏好中的美食类关键词交给 FoodSearchAgent，夜景/文化类关键词交给 ScenicSearchAgent，各司其职。
- `PlannerCoordinatorAgent` 编排每日行程时，明确区分 `spot`（景点）和 `restaurant`（餐饮），不会混排。

### 如何验证 POI 分类是否正确

在 mock 模式下（`USE_MOCK_TOOLS=true`）：

1. 生成重庆行程 `POST /api/trip/generate`，preferences 包含"美食""夜景""历史文化"。
2. 检查返回 `days[].items`：
   - 多数 `type=spot` 的 item 应为景点、地标、夜景类地点。
   - `type=restaurant` 的 item 应为餐饮推荐（火锅、小面、好吃街等）。
   - 每天应至少有 1 个 `type=restaurant` 的 item。
3. 检查 `map_points`：应包含景点和带坐标的餐饮点位。
4. 检查行程审查：不应误报"缺少餐饮安排"（因为每天已有 restaurant item）。

在真实模式下（`USE_MOCK_TOOLS=false` 且配置了 `AMAP_API_KEY`）：

- ScenicSearchAgent 会用"景点""风景名胜""公园""地标"等关键词搜索真题 POI。
- FoodSearchAgent 会根据偏好用"火锅""小吃""特色餐厅"等搜索真实餐饮 POI。
- HotelRecommendAgent 会用"酒店""住宿"搜索真实酒店 POI。
- 各 Agent 分类搜索，结果不会混淆。

### 如何扩展 POI 分类关键词

如需增加新的搜索关键词，修改对应 Agent：

- **景点**：修改 `ScenicSearchAgent._scenic_keywords()`，添加新关键词到对应分类（夜景/文化/默认）。
- **餐饮**：修改 `FoodSearchAgent._food_keywords_from_preferences()`，添加新偏好关键词及其对应的 POI 搜索词。
- **酒店**：修改 `HotelRecommendAgent._search_real_hotel()` 中的搜索关键词。

例如，希望"咖啡"偏好触发咖啡馆搜索，在 `FoodSearchAgent` 中：

```python
if any(kw in pref_text for kw in ("咖啡", "茶馆")):
    keywords.append("咖啡馆")
```

### 为什么测试远期日期时天气不是精确预报

高德天气 API 的 `extensions=all` 预报接口仅提供未来 4 天的天气预报。如果用户设置的出行日期距当前超过 4 天（例如今天生成下个月的行程），`WeatherTool` 无法匹配到精确的每日预报数据。

此时系统的处理逻辑：
1. 如果 `extensions=all` 返回了部分预报，匹配到行程日期的使用对应预报，超出部分用最后一天预报补足。
2. 如果预报全部不匹配，尝试 `extensions=base` 获取当前实时天气作为参考。
3. 如果实时天气也不可用，`_generic_day()` 返回通用建议文本（如"暂无详细天气，建议出发前再次确认实时天气"）。

这不是 bug。出发前一周内再次生成行程，会获得更精确的天气预报。

### PowerShell / CMD 中文乱码怎么办

Windows 终端默认编码可能不是 UTF-8，导致后端输出或 smoke test 脚本中的中文显示为乱码。

**解决方法：**

在运行命令前先执行：
```bat
chcp 65001
```

这会将终端活动代码页切换为 UTF-8。对于 VS Code 内置终端，通常已默认使用 UTF-8，无需手动设置。

如果使用 `python scripts\smoke_test_trip_generation.py` 时中文仍显示异常，可尝试：
```bat
set PYTHONIOENCODING=utf-8
python scripts\smoke_test_trip_generation.py
```

注意：终端显示的乱码不影响 API 返回的 JSON 数据内容，也不影响浏览器中的前端展示。

### 成都等城市预算略超是否是 bug

不是 bug。系统会根据行程中的门票、酒店、餐饮等费用计算总预算。如果用户设置的预算偏低但行程覆盖了多个收费景点和品质住宿，总费用可能略超预算。

预算是系统给出的**提示**而非硬性限制：
- `BudgetPanel` 会清晰展示各项费用明细和是否超支。
- `ItineraryReviewAgent` 会在审查结果中标注预算压力，并给出降低费用的建议。
- 用户可以通过对话式修改（`TripChatEditPanel`）输入"控制预算"或"便宜一点"来降低门票和住宿费用。
- 也可以手动编辑行程，删除高票价景点或降低酒店档次。

### 端口被占用怎么办

后端默认使用 `8010` 端口，前端默认使用 `5174` 端口。如果端口被占用：

**后端：** 修改启动命令中的端口参数：
```bat
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8011
```
同时修改前端 `VITE_API_BASE_URL` 指向新端口：
```bat
set VITE_API_BASE_URL=http://127.0.0.1:8011/api
```

**前端：** 修改启动命令中的端口参数：
```bat
npx vite --host 127.0.0.1 --port 5176 --strictPort
```

**Docker 模式：** 修改 `docker-compose.yml` 中的 `ports` 映射，例如：
```yaml
ports:
  - "8011:8000"   # 后端映射到 8011
  - "5176:80"     # 前端映射到 5176
```

### Docker 模式下如何配置 .env

Docker 模式下后端通过 `docker-compose.yml` 中的 `env_file` 和 `environment` 注入环境变量：

1. 在 `backend/.env` 中配置所需变量（参考 `backend/.env.example`）：
   ```env
   AMAP_API_KEY=你的高德Key
   LLM_API_KEY=你的LLM Key
   USE_MOCK_TOOLS=false
   ```

2. 如果不需要外部 API，保持默认 mock 模式即可，无需创建 `.env` 文件：
   ```env
   USE_MOCK_TOOLS=true
   ```

3. 修改 `.env` 后重启容器：
   ```bat
   docker compose down
   docker compose up --build
   ```

4. **不要将 `backend/.env` 提交到 Git。** `.dockerignore` 和 `.gitignore` 已配置排除 `.env` 文件。

### 为什么不要提交 backend/.env 和 frontend/.env

- `.env` 文件包含敏感的 API Key（如 `AMAP_API_KEY`、`LLM_API_KEY`），一旦提交到 Git 便会永久留在提交历史中。
- 即使后续从仓库中删除，他人仍可通过 `git log` 查看到历史版本中的 Key。
- 如果 Key 已不慎提交，需要立即在对应平台（高德开放平台、LLM 平台）重置 Key，并使用 `git filter-branch` 或 `BFG Repo-Cleaner` 清理 Git 历史。
- 项目 `.gitignore` 已配置排除 `*.env` 和 `.env`，`.dockerignore` 也已做同样配置。
- `.env.example` 和 `.env.example` 只保留变量名和默认值（如 `USE_MOCK_TOOLS=true`），不包含真实 Key，可以安全提交。

### GitHub Actions CI 不通过怎么排查

CI 工作流位于 `.github/workflows/ci.yml`，检查以下两点：

**后端 compileall 失败：**
- 本地运行 `python -m compileall backend/app` 确认语法无误。
- 检查 `backend/requirements.txt` 是否包含所有依赖。
- CI 使用 Python 3.11，确认代码兼容该版本。

**前端 build 失败：**
- 本地运行 `npm run build` 确认 TypeScript 和 Vite 构建无误。
- CI 使用 Node 18 + `npm ci`（严格按 lock 文件安装），确认 `package-lock.json` 与 `package.json` 同步，如有差异可本地执行 `npm install` 更新 lock 文件。
- 检查 `vue-tsc` 是否有类型错误。

### Docker 构建失败怎么排查

**后端镜像：**
- 确认 `backend/requirements.txt` 中的依赖版本可用。
- 确认 `backend/Dockerfile` 中 `COPY app/ ./app/` 路径正确。
- `.dockerignore` 排除了 `.venv` 和 `.env`，这些不应被复制进镜像。

**前端镜像：**
- 确认 `frontend/package-lock.json` 存在且与 `package.json` 一致。
- 多阶段构建中，如果 `npm ci` 失败，检查 lock 文件是否已提交。
- `VITE_API_BASE_URL` 通过 Docker `--build-arg` 传入，默认指向 `http://backend:8000/api`。

**通用排查：**
```bat
docker compose config   :: 检查配置是否有效
docker compose build --no-cache   :: 无缓存重新构建
```

### Smoke Test 快速验收

项目提供了本地开发验收脚本，可批量测试多个城市的行程生成质量：

```bat
cd /d D:\helloagents-trip-planner\backend
.venv\Scripts\activate
python scripts/smoke_test_trip_generation.py
```

前提：后端已在 `http://127.0.0.1:8010` 运行。

该脚本会：
- 依次测试重庆、成都、北京、上海、西安 5 个城市。
- 检查每个城市的行程中 spot 数量、restaurant 数量、酒店名称、地图点位、每日是否有餐饮、预算是否超支。
- 输出 PASS/FAIL 结果。

脚本不包含任何 API Key，不依赖外部服务，仅调用本地后端接口。

## 验证命令

前端构建：

```bat
cd /d D:\helloagents-trip-planner\frontend
npm run build
```

后端语法检查：

```bat
cd /d D:\helloagents-trip-planner\backend
.venv\Scripts\activate
python -m compileall app
```
