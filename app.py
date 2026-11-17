import csv
import io
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from lib.load import (
    add_conditions,
    assets_for,
    blank,
    checks,
    clause_rows,
    codings_for,
    conditions,
    document_one,
    documents,
    edit_log,
    execution,
    now_stamp,
    overview,
    relations_for,
    rq1,
    sources_for,
    verification_events,
    version_text,
    versions,
    asset_bytes,
)
from lib.source import BACKUPS, DB_PATH, connect

STAGES = ["申报", "项目入库", "审核", "授信", "实际到账", "贴息/担保支付"]

st.set_page_config(page_title="气候金融政策设计分析工具", layout="wide")


def open_db():
    try:
        return connect()
    except FileNotFoundError:
        st.error(f"没有找到政策文本库：{DB_PATH}")
        st.stop()


def csv_bytes(data):
    if not data:
        return "\ufeff".encode("utf-8")
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(data[0].keys()))
    writer.writeheader()
    writer.writerows(data)
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")


def page_overview():
    st.subheader("研究总览")
    st.caption("数量来自政策文本库的实时读取。文件、版本、条款和编码是四种记录，不能相加。缺失不记为 0。")
    con = open_db()
    try:
        stats = overview(con)
    finally:
        con.close()
    columns = st.columns(4)
    columns[0].metric("政策文件", stats["documents"])
    columns[1].metric("本级地区", stats["regions"])
    columns[2].metric("正文版本", stats["versions"])
    columns[3].metric("已抽取条款", stats["clauses"])
    columns = st.columns(4)
    columns[0].metric("条款编码", stats["codings"])
    columns[1].metric("进入编码范围的文件", stats["scope"])
    columns[2].metric("全文编码完成的文件", stats["full"])
    columns[3].metric("人工复核通过的编码", stats["human"])
    st.caption(
        f"全国或标成「上级适用」的文件有 {stats['upper']} 份，不计入本级地区。"
        f"空正文 {stats['empty']} 份，显示为尚未取得，不是 0。"
        f"当前版本 {stats['current_versions']} 条，其余版本是历史保存。"
    )
    st.subheader("年份覆盖")
    st.dataframe(
        [
            {"年份": item["year"] or "日期未记载", "文件数": item["n"]}
            for item in stats["years"]
        ],
        hide_index=True,
        width="stretch",
    )
    st.subheader("目前可以做到哪一步")
    st.dataframe(
        [
            {
                "事项": "政策文件、来源、版本和分类维护",
                "状态": "已完成",
                "说明": "库内已有文件、来源和版本。页面只读取，不改原字段。",
            },
            {
                "事项": "条款编码",
                "状态": "待补充",
                "说明": f"已有 {stats['clauses']} 条条款、{stats['codings']} 条编码。待审核 {stats['pending']} 条。内部重复检查不是人工复核。",
            },
            {
                "事项": "资金配置障碍",
                "状态": "待补充",
                "说明": "库内没有「针对的障碍」字段，不能从工具类型反推。",
            },
            {
                "事项": "RQ1 地区与工具比较",
                "状态": "待补充",
                "说明": "只能比较已经抽取条款的文件。没有编码的地区不是数量为 0。",
            },
            {
                "事项": "RQ2 地方产业和金融条件",
                "状态": "暂不可分析",
                "说明": "还没有地区—年份条件数据。没有数据时不生成对应关系结论。",
            },
            {
                "事项": "RQ3 真实资金配置",
                "状态": "暂不可分析",
                "说明": "执行记录和报道不能代替到账。政策文本里的规定不是执行结果。",
            },
        ],
        hide_index=True,
        width="stretch",
    )


def page_files():
    st.subheader("政策文件与版本")
    st.caption("文件、版本和条款分开。这一页只看文件和版本，条款在「条款编码与审核」。")
    con = open_db()
    try:
        catalog = documents(con)
        labels = [f"{row['id']} {row['title']}" for row in catalog]
        picked = st.selectbox("政策文件", labels)
        document_id = picked.split(" ", 1)[0]
        item = document_one(con, document_id)
        source_rows = sources_for(con, document_id)
        asset_rows = assets_for(con, document_id)
        version_rows = versions(con, document_id)
        relation_rows = relations_for(con, document_id)
    finally:
        con.close()
    st.markdown(f"### {item['title']}")
    left, right = st.columns(2)
    with left:
        st.write(f"文件编号：{item['id']}")
        st.write(f"适用地区：{blank(item['region'])}")
        st.write(f"发布主体：{blank(item['issuer_names'])}")
        st.write(f"文号：{blank(item['doc_number'])}")
        st.write(f"材料类型：{blank(item['material_type'])}")
    with right:
        st.write(f"签发日期：{blank(item['signed_date'])}")
        st.write(f"发布日期：{blank(item['publication_date'])}")
        st.write(f"生效日期：{blank(item['effective_date'])}")
        st.write(f"修订或到期记载：{blank(item['expiry_date'])}")
        st.write(f"来源页面标签：{blank(item['source_current_label'])}")
    st.caption("来源页面上的有效或失效标签不覆盖已经记载的日期，也不单独证明现行有效。")
    st.subheader("来源链接")
    if source_rows:
        st.dataframe(source_rows, hide_index=True, width="stretch")
    else:
        st.write("这份文件没有来源行。")
    st.subheader("文件原件")
    if asset_rows:
        st.dataframe(asset_rows, hide_index=True, width="stretch")
        choice = st.selectbox("读取一份原件", [row["asset_id"] for row in asset_rows])
        con = open_db()
        try:
            payload = asset_bytes(con, choice)
        finally:
            con.close()
        if payload and payload["content"] is not None:
            st.download_button(
                "下载原件",
                data=payload["content"],
                file_name=payload["filename"] or f"{choice}.bin",
                mime=payload["mime_type"] or "application/octet-stream",
            )
        else:
            st.write("证据表里没有这个原件的字节。")
    else:
        st.write("证据表里没有可下载的原件。")
    st.subheader("版本沿革")
    st.caption("下面是这份文件保存过的正文版本，不是另一份政策文件，也不是条款。")
    st.dataframe(version_rows, hide_index=True, width="stretch")
    if version_rows:
        version_id = st.selectbox(
            "打开一个版本",
            [row["version_id"] for row in version_rows],
        )
        con = open_db()
        try:
            version = version_text(con, version_id)
        finally:
            con.close()
        if version and (version["text"] or "").strip():
            state = "当前版本" if version["is_current"] else "历史版本"
            st.caption(f"{state}。{version['source_note'] or ''}")
            st.text_area("该版本正文", version["text"], height=240, disabled=True)
        else:
            st.warning("这一版本的正文尚未取得。")
    st.subheader("与其他文件的关系")
    if relation_rows:
        st.dataframe(relation_rows, hide_index=True, width="stretch")
    else:
        st.write("没有关联记录。")


def page_coding():
    st.subheader("条款编码与审核")
    st.caption(
        "基本单位是「政策条款—版本」。关键词或全文提取只是辅助编码。"
        "内部重复检查不能标成人工复核通过。针对的障碍在库里还没有字段。"
    )
    con = open_db()
    try:
        clauses = clause_rows(con)
        coded = []
        for clause in clauses:
            items = codings_for(con, clause["clause_id"])
            if not items:
                coded.append({**clause, "审核分档": "待补录", "review_status": "", "missing_status": ""})
            else:
                for item in items:
                    coded.append({**clause, **item})
    finally:
        con.close()
    bucket = st.radio(
        "审核状态",
        ["全部", "未审核", "待补录", "已复核", "存在争议"],
        horizontal=True,
    )
    shown = coded if bucket == "全部" else [row for row in coded if row["审核分档"] == bucket]
    st.write(f"当前筛选 {len(shown)} 行。一行是一条条款上的一个指标，不是一份政策文件。")
    if not shown:
        st.info("这个状态下没有记录。已复核为空时，表示还没有人工复核通过的编码。")
        return
    labels = []
    seen = []
    for row in shown:
        label = f"{row['clause_id']} {row['document_id']} {row['location']}"
        if label not in labels:
            labels.append(label)
            seen.append(row)
    choice = st.selectbox("条款", labels)
    selected = seen[labels.index(choice)]
    left, right = st.columns(2)
    with left:
        st.write(f"所属文件：{selected['document_id']} {selected['title']}")
        st.write(f"版本：{blank(selected['version_id'])}")
        st.write(f"条款位置：{blank(selected['location'])}")
        st.write(f"证据编号：{blank(selected['source_evidence_id'])}")
        st.write(f"地区：{blank(selected['region'])}")
        st.text_area("条款原文", selected["quote"] or "", height=220, disabled=True)
    with right:
        st.write(f"政策工具：{blank(selected['tool_family'])}")
        st.write("针对的障碍：待补充")
        st.write(f"适用对象：{blank(selected['direct_targets_coded'])}")
        st.caption("适用对象来自文件级分类。库内没有单独的条款级对象，这里不从标题拆分。")
        st.write(f"提取方式：{blank(selected['extract_method'])}")
    matched = [
        row for row in shown
        if row["clause_id"] == selected["clause_id"] and row.get("coding_id")
    ]
    st.subheader("这条条款上的编码")
    if not matched:
        st.info("这条条款还没有写入指标。这是待补录，不是该安排不存在，也不是 0。")
        return
    st.dataframe(
        [
            {
                "资金配置环节": row.get("group_name") or "尚未归入环节",
                "指标": row.get("indicator_name") or row.get("indicator_id"),
                "针对的障碍": "待补充",
                "政策工具": row["tool_family"],
                "资格条件": blank(row.get("apply_condition")),
                "规则属性": blank(row.get("wording_type")),
                "数值": blank(row.get("coding_value")),
                "单位": blank(row.get("unit")),
                "计算基础": blank(row.get("calc_base")),
                "缺失状态": blank(row.get("missing_status")),
                "库内审核记录": blank(row.get("review_status")),
                "审核分档": row["审核分档"],
            }
            for row in matched
        ],
        hide_index=True,
        width="stretch",
    )
    st.caption(
        "规则属性沿用库里的措辞：倡议、可选择安排、有条件要求、明确要求。"
        "没有把这些词改写成强制要求。数值为空时保持未记载。"
    )
    st.download_button(
        "导出当前条款列表",
        data=csv_bytes(
            [
                {key: row.get(key, "") for key in (
                    "clause_id", "document_id", "version_id", "location", "tool_family", "审核分档"
                )}
                for row in shown
            ]
        ),
        file_name="clause-coding.csv",
        mime="text/csv",
    )


def _aggregate(data):
    grouped = {}
    for row in data:
        key = (row["region"], row["tool_family"])
        cell = grouped.setdefault(key, {"clauses": 0, "documents": 0})
        cell["clauses"] += row["clauses"]
        cell["documents"] += row["documents"]
    return grouped


def page_analysis():
    st.subheader("研究分析")
    st.caption("三个页签对应三个研究问题。图和表只统计已经保存的记录，缺失不补成 0。")
    rq1_tab, rq2_tab, rq3_tab = st.tabs(["RQ1 政策设计", "RQ2 地方条件", "RQ3 执行证据"])
    con = open_db()
    try:
        design = rq1(con)
        records = execution(con)
        events = verification_events(con)
        clause_n = overview(con)["clauses"]
        document_n = overview(con)["documents"]
    finally:
        con.close()
    with rq1_tab:
        st.write("地方政策针对资金配置链条中的哪些障碍进行设计？")
        st.caption(
            f"分母：政策文件 {document_n} 份，已抽取条款 {clause_n} 条。"
            "下面只统计抽到条款的文件。没有出现的地区或工具是尚未编码，不是 0。"
            "「针对的障碍」还没有编码字段，所以这里不能回答障碍本身。"
        )
        regions = ["全部"] + sorted({row["region"] or "地区未记载" for row in design})
        tools = ["全部"] + sorted({row["tool_family"] or "工具未记载" for row in design})
        years = ["全部"] + sorted({row["year"] or "日期未记载" for row in design})
        columns = st.columns(3)
        region = columns[0].selectbox("地区", regions)
        tool = columns[1].selectbox("工具类型", tools)
        year = columns[2].selectbox("年份", years)
        filtered = []
        for row in design:
            if region != "全部" and (row["region"] or "地区未记载") != region:
                continue
            if tool != "全部" and (row["tool_family"] or "工具未记载") != tool:
                continue
            if year != "全部" and (row["year"] or "日期未记载") != year:
                continue
            filtered.append(row)
        st.write(f"筛选后 {len(filtered)} 个地区—工具—年份格子，涉及条款记录见单元格。")
        st.dataframe(filtered, hide_index=True, width="stretch")
        grouped = _aggregate(filtered)
        if grouped:
            chart = {}
            for (region_name, tool_name), cell in grouped.items():
                chart.setdefault(tool_name, 0)
                chart[tool_name] += cell["clauses"]
            st.bar_chart({"已抽取条款": chart})
            st.caption("柱高是已抽取条款数。它不是政策强度，也不能把不同工具合成一个分数。")
        st.download_button(
            "导出 RQ1 筛选结果",
            data=csv_bytes(filtered),
            file_name="rq1-filter.csv",
            mime="text/csv",
        )
        st.caption(f"导出同时保留这次筛选：地区={region}，工具={tool}，年份={year}。")
    with rq2_tab:
        st.write("这些政策设计如何对应地方产业和金融条件？")
        saved = conditions()
        if not saved:
            st.info("数据不足。还没有地区—年份的产业或金融条件数据，因此不生成对应关系结论。")
        else:
            st.caption("下面是另行导入的条件记录，只作连接底稿。这里不由此写出政策与地方条件已经对应的结论。")
            st.dataframe(saved, hide_index=True, width="stretch")
        st.caption("预留字段：指标名称、单位、地区、年份、来源、口径、数值。数值可以空着，空着不是 0。")
    with rq3_tab:
        st.write("具体政策支持能否沿执行流程转化为真实资金配置？")
        st.caption(
            "执行阶段分开记录：申报、项目入库、审核、授信、实际到账、贴息或担保支付。"
            "政策文本里的规定不算这些阶段已经发生。授信额度、报道金额和采购成交都不是已经核对的到账。"
        )
        st.subheader("库内执行记录")
        if records:
            st.dataframe(records, hide_index=True, width="stretch")
        else:
            st.write("没有执行记录。这不是执行数量为 0。")
        st.subheader("补充核验中的执行报道")
        if events:
            shown = []
            for row in events:
                item = dict(row)
                item["value_text"] = blank(item["value_text"])
                shown.append(item)
            st.dataframe(shown, hide_index=True, width="stretch")
        else:
            st.write("没有补充执行报道。")
        present = {row["stage"] or "阶段未记载" for row in records}
        present.update(row["stage"] or "阶段未记载" for row in events)
        st.dataframe(
            [
                {
                    "阶段": stage,
                    "库内是否有记录": "有记录" if stage in present else "没有对上的记录",
                }
                for stage in STAGES
            ],
            hide_index=True,
            width="stretch",
        )
        st.caption("「没有对上的记录」只表示现有字段没有用这个阶段名称。它不证明该阶段没有发生。")


def page_maintain():
    st.subheader("数据维护与质检")
    st.caption("这一页检查并导出。它不改政策文本库里的原始字段，也不把缺失填成 0。")
    con = open_db()
    try:
        report = checks(con)
        history = edit_log(con)
        design = rq1(con)
    finally:
        con.close()
    st.dataframe(report, hide_index=True, width="stretch")
    st.download_button(
        "导出质检结果",
        data=csv_bytes(report),
        file_name="quality-checks.csv",
        mime="text/csv",
    )
    if st.button("复制一份数据库备份"):
        BACKUPS.mkdir(parents=True, exist_ok=True)
        target = BACKUPS / f"library-{now_stamp()}.sqlite"
        shutil.copy2(DB_PATH, target)
        st.success(f"已复制到 {target}")
    st.subheader("导出 RQ1 明细")
    st.caption("筛选条件见研究分析页。这里导出的是当前库中已抽取条款的汇总，并带有来源：政策文本库文件编号。")
    export_rows = []
    for row in design:
        item = dict(row)
        item["来源"] = "政策文本库 policy_clauses / documents"
        item["筛选条件"] = "未筛选，全部已抽取条款"
        export_rows.append(item)
    st.download_button(
        "导出分析明细",
        data=csv_bytes(export_rows),
        file_name="analysis-export.csv",
        mime="text/csv",
    )
    st.subheader("导入地方条件底稿")
    st.caption("只写入本目录 data/local_notes.sqlite，不写入政策文本库。数值留空会保持空白。")
    upload = st.file_uploader("CSV", type="csv")
    if upload is not None and st.button("导入条件底稿"):
        text = upload.getvalue().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        stamp = now_stamp()
        payload = []
        for row in reader:
            payload.append(
                (
                    row.get("指标名称") or row.get("indicator_name") or "",
                    row.get("单位") or row.get("unit") or "",
                    row.get("地区") or row.get("region") or "",
                    row.get("年份") or row.get("year") or "",
                    row.get("来源") or row.get("source") or "",
                    row.get("口径") or row.get("definition") or "",
                    row.get("数值") or row.get("value") or "",
                    stamp,
                )
            )
        add_conditions(payload)
        st.success(f"已写入 {len(payload)} 行条件底稿。这仍然不是 RQ2 的分析结论。")
    st.subheader("操作日志")
    st.caption("日志来自政策文本库已有的修改记录，按时间倒序显示最近 30 条。")
    st.dataframe(history, hide_index=True, width="stretch")


pages = {
    "研究总览": page_overview,
    "政策文件与版本": page_files,
    "条款编码与审核": page_coding,
    "研究分析": page_analysis,
    "数据维护与质检": page_maintain,
}
choice = st.sidebar.radio("模块", list(pages))
st.sidebar.caption("读取气候金融项目中的政策文本库。文件、版本和条款分开计数。缺失不记为 0。")
pages[choice]()
