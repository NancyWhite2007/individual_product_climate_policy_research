# 试点评估

这个应用用真实的城市月度空气质量，比较 12 座整市试点和同省非试点对照。首页是描述性比较：后期减前期。已经算好的合成控制和自身趋势放在「城市反事实」，不随首页筛选重算。

政策文本库仍从「数据与来源」进入。文件、版本和条款继续分开计数，缺失不记为 0。

## 启动

在本目录执行：

```
C:\Users\17064\.cursor\数据分析课程\.venv\Scripts\python.exe -m streamlit run app.py
```

应用入口仍是 `app.py`。

## 数据

部署端读取 `panel/` 里的月表和结果表，不直接读日度原文件。

已放入的真实数据：

- `panel/city_month_air.csv.gz`：由 quotsoft 日表汇总。非 2 月至少 27 个有效日、2 月至少 25 个有效日才保留月浓度，否则浓度为空并保留有效天数。污染物包括 PM2.5、PM10、NO2、SO2、O3、O3 日最大 8 小时、CO、AQI。
- `panel/roster.csv`：城市代码、省份、整市试点、同省对照资格。功能区试点所在母城不进入对照。
- `panel/city_month_weather.csv.gz`：城市月度气象。
- `panel/scm_fit.csv`、`scm_weights.csv`、`scm_path.csv`、`scm_gap.csv`：已估计的合成控制。
- `panel/its_city_estimates.csv`、`its_pooled_estimates.csv`、`its_counterfactual.csv`：自身趋势外推。

重新从研究目录的日表生成月表：

```
C:\Users\17064\.cursor\数据分析课程\.venv\Scripts\python.exe scripts\build_month_panel.py
```

## 尚未放置

这些文件缺了会在页面上说明，不会用模拟数据填上：

- `panel/air_policy_zones.csv`：字段 `标准城市名,分区规则,分区`。没有它时，「同省且治气暴露相近」不能计算。
- `panel/industry_dust_2017_2019.csv`：字段 `城市代码,标准城市名,年份,工业烟粉尘,单位,来源`。
- `panel/did.csv`、`panel/quarterly_event.csv`、`panel/placebo.csv`：论文里的双重差分、季度事件研究和安慰剂。

## 验证

```
C:\Users\17064\.cursor\数据分析课程\.venv\Scripts\python.exe scripts\check_eval.py
```

该检查确认 PM2.5 与 PM10 不是同一序列，保定的变化与按相同日历月手工计算一致，并且北京不在保定的对照名单里。
