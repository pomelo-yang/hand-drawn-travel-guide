# -*- coding: utf-8 -*-
"""查询目的地逐日天气，输出可直接并入 trip.json 的 weather 字段。

示例：
python fetch_weather.py --city 哈尔滨 --start 2026-12-21 --days 5 --out weather.json

数据源：Open-Meteo Geocoding API 与 Forecast API。
出图前需把输出中的 days、source 合并进 trip.json 的 weather 对象，
再由大模型结合行程内容生成 clothing、packing 与 weather_backups。
"""
import argparse
import json
import urllib.parse
import urllib.request

GEO = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST = "https://api.open-meteo.com/v1/forecast"

WMO = {
    0: "晴", 1: "晴间多云", 2: "多云", 3: "阴",
    45: "雾", 48: "雾凇",
    51: "轻毛毛雨", 53: "毛毛雨", 55: "强毛毛雨",
    56: "轻冻雨", 57: "冻雨",
    61: "小雨", 63: "中雨", 65: "大雨",
    66: "轻冻雨", 67: "强冻雨",
    71: "小雪", 73: "中雪", 75: "大雪", 77: "米雪",
    80: "小阵雨", 81: "阵雨", 82: "强阵雨",
    85: "小阵雪", 86: "强阵雪",
    95: "雷阵雨", 96: "雷阵雨伴冰雹", 99: "强雷暴伴冰雹",
}


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "workbuddy-travel-guide/1.0.2"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def geocode(city):
    url = GEO + "?" + urllib.parse.urlencode({
        "name": city, "count": 1, "language": "zh", "format": "json",
    })
    data = get_json(url)
    if not data.get("results"):
        raise RuntimeError("未找到城市：" + city)
    hit = data["results"][0]
    return hit["latitude"], hit["longitude"], hit.get("name", city)


def fetch(city, start, days):
    lat, lon, name = geocode(city)
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": ",".join([
            "weather_code", "temperature_2m_max", "temperature_2m_min",
            "apparent_temperature_min", "precipitation_sum",
            "precipitation_probability_max", "wind_speed_10m_max", "uv_index_max",
        ]),
        "timezone": "Asia/Shanghai",
        "start_date": start,
        "end_date": "",
    }
    import datetime as dt
    d0 = dt.date.fromisoformat(start)
    params["end_date"] = (d0 + dt.timedelta(days=days - 1)).isoformat()
    data = get_json(FORECAST + "?" + urllib.parse.urlencode(params))
    daily = data.get("daily", {})
    out = []
    for i, date in enumerate(daily.get("time", [])):
        def val(key, idx=i):
            arr = daily.get(key) or []
            return arr[idx] if idx < len(arr) else None
        code = val("weather_code")
        cond = WMO.get(int(code), "天气变化") if code is not None else "待更新"
        feels = val("apparent_temperature_min")
        wind = val("wind_speed_10m_max")
        rain = val("precipitation_probability_max")
        low, high = val("temperature_2m_min"), val("temperature_2m_max")
        out.append({
            "date": date[5:].replace("-", "."),
            "cond": cond,
            "low": int(round(low)) if low is not None else None,
            "high": int(round(high)) if high is not None else None,
            "feels": ("体感%s℃" % int(round(feels))) if feels is not None else "",
            "wind": ("%skm/h" % int(round(wind))) if wind is not None else "",
            "rain": ("降雨概率%s%%" % int(round(rain))) if rain is not None else "",
            "precip": val("precipitation_sum"),
            "uv": val("uv_index_max"),
        })
    return {
        "destination": name,
        "days": out,
        "source": "Open-Meteo 天气预报 API https://open-meteo.com/，查询日期 %s" % start,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", required=True)
    ap.add_argument("--start", required=True, help="YYYY-MM-DD")
    ap.add_argument("--days", type=int, default=5)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    result = fetch(a.city, a.start, a.days)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(a.out, len(result["days"]), "days")


if __name__ == "__main__":
    main()
