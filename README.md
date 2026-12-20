# PolicyLens

**比较不同地区如何用不同的政策工具实现同一个目标。**

[打开 PolicyLens](https://nancy-individual-project-climate-policy-research.streamlit.app/)

## 产品定位

PolicyLens 是一个基于 Streamlit 的交互式政策数据分析产品，将分散在政府公报、部门网站和公开资料中的政策文件整理为可检索、可比较的数据，并把政策文本与执行证据分开呈现。

首期覆盖国家级、省级和地级政策，主题包括气候投融资、大气污染防治、碳达峰与绿色转型，以及相关城市治理、资源循环和气候适应。主要用户是公共政策、环境治理和绿色金融领域的研究者、学生及区域政策分析人员。

## 核心分析场景

1. **区域分布与下钻：** 按年份、主题和地区层级查看收录结构，区分已收录、未收录、筛选下无记录和不适用。
2. **地区与政策工具比较：** 在相同年份和主题口径下比较省域或地级地区的政策构成，并按财政奖补、信贷、排放标准、技术改造等标题线索展开文件核对。
3. **政策响应链：** 展示已经整理且有证据支持的国家、省、市政策响应路径；主题相近不自动视为政策承接。
4. **政策检索与导出：** 在区域图谱页面按层级、年份、地区、主题、题名和文号筛选国家级、省级文件，并导出当前筛选结果；地级记录通过地级下钻查看。
5. **执行与环境观察：** 分开呈现申请、审批、授信、签约、实放、实施等执行阶段，以及有公开出处的环境指标变化。描述性变化不等同于因果政策效果。

## 数据与质量边界

应用读取 `data/` 下六份 UTF-8-SIG CSV：

- `policylens_national_provincial.csv`
- `policylens_prefecture.csv`
- `policylens_execution.csv`
- `policylens_regions.csv`
- `policylens_taxonomy.csv`
- `policylens_response_chains.csv`

行政区代码按字符串读取。政策文件与执行记录分表统计；局部适用政策单独标记。应用展示数据快照日期及结构校验提示，但结构校验通过不代表政策库已完成全国全量验收。

地级数据仍为阶段性底稿，不代表全国全量。未收录不等于当地没有政策；标题工具识别仅作为检索线索，不能替代原文核读；获得授信不等于实际放款；执行证据不能单独证明政策产生了多少环境改善。区域图使用课程分析示意底图，不作为行政边界依据。

## 技术栈与本地运行

- Python、Streamlit、Pandas
- JavaScript、HTML、CSS
- Altair（经典版分析视图）

```bash
pip install -r requirements.txt
streamlit run app.py
```

运行口径测试：

```bash
python -m unittest tests.test_policylens
```

## 仓库与应用

- GitHub：https://github.com/NancyWhite2007/individual_product_climate_policy_research
- Streamlit：https://nancy-individual-project-climate-policy-research.streamlit.app/

新版公开应用包含区域图谱、地级下钻、地区与工具对比、政策响应链、执行与环境观察五个主视图。旧版原生 Streamlit 分析界面可通过 `?view=classic` 打开。

## 页面使用说明与数据质量展示

新版各分析视图提供可展开的“如何使用”和“如何解读”提示，解释筛选步骤、统计分母、图表含义和不能据此推断的结论。数据质量区域展示快照日期、六类数据规模和结构校验提示。结构校验通过不等于政策原文逐条核验，也不等于全国收录完整。

现有数据支持政策年度分布、主分类结构、区域政策比较、执行阶段记录分布和有证据的政策响应链分析。标题与适用范围中的工具关键词只作为初筛线索；当前数据不支持全国财政资金实放规模、净减排量或政策因果效果排名。
