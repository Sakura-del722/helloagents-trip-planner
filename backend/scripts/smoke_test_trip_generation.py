"""本地开发验收脚本：批量调用 POST /api/trip/generate，检查各城市行程质量。

用法：
    cd backend
    .venv\Scripts\activate
    python scripts/smoke_test_trip_generation.py

前提：后端已在 http://127.0.0.1:8010 运行。

不包含任何 API Key，不依赖外部服务。
"""

import json
import urllib.error
import urllib.request

API_BASE = "http://127.0.0.1:8010/api"

TEST_CASES = [
    {
        "label": "重庆 (美食/夜景/历史文化)",
        "payload": {
            "destination": "重庆",
            "start_date": "2026-06-10",
            "end_date": "2026-06-12",
            "budget": 2000,
            "people_count": 2,
            "preferences": ["美食", "夜景", "历史文化"],
        },
    },
    {
        "label": "成都 (美食/休闲/文化)",
        "payload": {
            "destination": "成都",
            "start_date": "2026-06-10",
            "end_date": "2026-06-12",
            "budget": 1800,
            "people_count": 2,
            "preferences": ["美食", "休闲", "文化"],
        },
    },
    {
        "label": "北京 (历史文化/博物馆/亲子)",
        "payload": {
            "destination": "北京",
            "start_date": "2026-06-10",
            "end_date": "2026-06-12",
            "budget": 3000,
            "people_count": 2,
            "preferences": ["历史文化", "博物馆", "亲子"],
        },
    },
    {
        "label": "上海 (城市观光/夜景/购物)",
        "payload": {
            "destination": "上海",
            "start_date": "2026-06-10",
            "end_date": "2026-06-12",
            "budget": 2500,
            "people_count": 2,
            "preferences": ["城市观光", "夜景", "购物"],
        },
    },
    {
        "label": "西安 (历史文化/美食/古城)",
        "payload": {
            "destination": "西安",
            "start_date": "2026-06-10",
            "end_date": "2026-06-12",
            "budget": 2200,
            "people_count": 2,
            "preferences": ["历史文化", "美食", "古城"],
        },
    },
]


def call_api(payload: dict) -> dict:
    url = f"{API_BASE}/trip/generate"
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def check_trip(data: dict) -> dict:
    days = data.get("days", [])
    all_items = [item for day in days for item in day.get("items", [])]
    spots = [i for i in all_items if i.get("type") == "spot"]
    restaurants = [i for i in all_items if i.get("type") == "restaurant"]
    hotel = data.get("hotel", {})
    map_points = data.get("map_points", [])

    daily_has_restaurant = all(
        any(i.get("type") == "restaurant" for i in day.get("items", [])) for day in days
    )

    return {
        "destination": data.get("destination", "?"),
        "days": len(days),
        "spot_count": len(spots),
        "spot_names": [s.get("name", "?") for s in spots],
        "restaurant_count": len(restaurants),
        "restaurant_names": [r.get("name", "?") for r in restaurants],
        "hotel_name": hotel.get("name", "?"),
        "hotel_address": hotel.get("address", "?")[:50],
        "map_points": len(map_points),
        "daily_has_restaurant": daily_has_restaurant,
        "budget_over": data.get("budget_summary", {}).get("is_over_budget", False),
        "total_cost": data.get("budget_summary", {}).get("total_cost", 0),
    }


def main() -> None:
    passed = 0
    failed = 0

    for case in TEST_CASES:
        label = case["label"]
        print(f"\n{'=' * 60}")
        print(f"测试: {label}")
        print(f"{'=' * 60}")

        try:
            data = call_api(case["payload"])
        except urllib.error.URLError as exc:
            print(f"  FAIL - 后端连接失败: {exc}")
            failed += 1
            continue
        except Exception as exc:
            print(f"  FAIL - 请求异常: {exc}")
            failed += 1
            continue

        result = check_trip(data)
        issues: list[str] = []

        if result["days"] == 0:
            issues.append("行程天数为 0")
        if result["spot_count"] == 0:
            issues.append("没有任何景点 (spot)")
        if result["restaurant_count"] == 0:
            issues.append("没有任何餐饮 (restaurant)")
        if not result["daily_has_restaurant"]:
            issues.append("存在某天没有餐饮安排")
        if not result["hotel_name"]:
            issues.append("酒店名称为空")

        print(f"  目的地:      {result['destination']}")
        print(f"  天数:        {result['days']}")
        print(f"  景点数:      {result['spot_count']}")
        for name in result["spot_names"]:
            print(f"    [spot] {name}")
        print(f"  餐饮数:      {result['restaurant_count']}")
        for name in result["restaurant_names"]:
            print(f"    [restaurant] {name}")
        print(f"  酒店:        {result['hotel_name']}")
        print(f"  酒店地址:    {result['hotel_address']}")
        print(f"  地图点位:    {result['map_points']}")
        print(f"  每天有餐饮:  {'是' if result['daily_has_restaurant'] else '否'}")
        print(f"  预算超支:    {'是' if result['budget_over'] else '否'}")

        if issues:
            print(f"  ISSUES: {', '.join(issues)}")
            failed += 1
        else:
            print(f"  PASS")
            passed += 1

    print(f"\n{'=' * 60}")
    print(f"结果: {passed} 通过, {failed} 失败 (共 {len(TEST_CASES)} 个城市)")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
