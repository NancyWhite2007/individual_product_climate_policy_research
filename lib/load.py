import sqlite3
from datetime import datetime

from lib.source import local_connect, rows


def blank(value):
    if value is None or str(value).strip() == "":
        return "未记载"
    return value


def review_bucket(status, missing):
    text = status or ""
    if "争议" in text:
        return "存在争议"
    if missing in {"原文不完整或无法核验", "原文缺失"}:
        return "待补录"
    if "人工复核通过" in text:
        return "已复核"
    return "未审核"


def overview(con):
    documents = rows(con, "SELECT COUNT(*) AS n FROM documents")[0]["n"]
    regions = rows(
        con,
        """
        SELECT COUNT(DISTINCT region) AS n FROM documents
        WHERE IFNULL(region, '') != ''
          AND region NOT LIKE '%上级适用%'
          AND region != '全国'
        """,
    )[0]["n"]
    upper = rows(
        con,
        """
        SELECT COUNT(*) AS n FROM documents
        WHERE region LIKE '%上级适用%' OR region = '全国'
        """,
    )[0]["n"]
    years = rows(
        con,
        """
        SELECT SUBSTR(COALESCE(NULLIF(signed_date, ''), NULLIF(publication_date, '')), 1, 4) AS year,
               COUNT(*) AS n
        FROM documents
        GROUP BY 1
        ORDER BY 1
        """,
    )
    empty = rows(
        con,
        """
        SELECT COUNT(*) AS n FROM documents
        WHERE text IS NULL OR TRIM(text) = '' OR text = '0'
        """,
    )[0]["n"]
    versions = rows(con, "SELECT COUNT(*) AS n FROM text_versions")[0]["n"]
    current_versions = rows(
        con, "SELECT COUNT(*) AS n FROM text_versions WHERE is_current = 1"
    )[0]["n"]
    clauses = rows(con, "SELECT COUNT(*) AS n FROM policy_clauses")[0]["n"]
    codings = rows(con, "SELECT COUNT(*) AS n FROM feature_codings")[0]["n"]
    human = rows(
        con,
        "SELECT COUNT(*) AS n FROM feature_codings WHERE review_status LIKE '%人工复核通过%'",
    )[0]["n"]
    pending = rows(
        con,
        "SELECT COUNT(*) AS n FROM feature_codings WHERE review_status = '待审核'",
    )[0]["n"]
    scope = rows(con, "SELECT COUNT(*) AS n FROM document_coding_scope")[0]["n"]
    full = rows(
        con,
        "SELECT COALESCE(SUM(full_text_coded), 0) AS n FROM document_coding_scope",
    )[0]["n"]
    return {
        "documents": documents,
        "regions": regions,
        "upper": upper,
        "years": years,
        "empty": empty,
        "versions": versions,
        "current_versions": current_versions,
        "clauses": clauses,
        "codings": codings,
        "human": human,
        "pending": pending,
        "scope": scope,
        "full": full,
    }


def documents(con):
    return rows(
        con,
        """
        SELECT id, title, region, issuer_names, doc_number,
               signed_date, publication_date, effective_date, expiry_date,
               material_type, text_quality, source_current_label
        FROM documents
        ORDER BY id
        """,
    )


def document_one(con, document_id):
    found = rows(con, "SELECT * FROM documents WHERE id = ?", (document_id,))
    return found[0] if found else None


def sources_for(con, document_id):
    return rows(
        con,
        """
        SELECT source_id, url, fetch_status, source_publication_date, retrieved, extraction
        FROM sources
        WHERE document_id = ?
        ORDER BY source_id
        """,
        (document_id,),
    )


def assets_for(con, document_id):
    return rows(
        con,
        """
        SELECT asset_id, filename, mime_type, sha256, LENGTH(content) AS bytes
        FROM evidence_assets
        WHERE document_id = ?
        ORDER BY asset_id
        """,
        (document_id,),
    )


def asset_bytes(con, asset_id):
    con.row_factory = sqlite3.Row
    row = con.execute(
        "SELECT filename, mime_type, content FROM evidence_assets WHERE asset_id = ?",
        (asset_id,),
    ).fetchone()
    return dict(row) if row else None


def versions(con, document_id=None):
    sql = """
        SELECT version_id, document_id, is_current, extraction, created_at, source_note,
               LENGTH(text) AS chars
        FROM text_versions
    """
    params = ()
    if document_id:
        sql += " WHERE document_id = ?"
        params = (document_id,)
    sql += " ORDER BY document_id, version_id"
    return rows(con, sql, params)


def version_text(con, version_id):
    found = rows(
        con,
        "SELECT version_id, document_id, text, is_current, source_note FROM text_versions WHERE version_id = ?",
        (version_id,),
    )
    return found[0] if found else None


def relations_for(con, document_id):
    return rows(
        con,
        """
        SELECT from_id, to_id, relation, evidence, verified
        FROM relations
        WHERE from_id = ? OR to_id = ?
        ORDER BY from_id, to_id
        """,
        (document_id, document_id),
    )


def clause_rows(con):
    data = rows(
        con,
        """
        SELECT c.clause_id, c.document_id, c.canonical_id, c.version_id, c.clause_no,
               c.location, c.quote, c.material_layer, c.tool_family,
               c.source_evidence_id, c.extract_method,
               d.title, d.region, d.issuer_names,
               cl.direct_targets_coded, cl.instruments
        FROM policy_clauses c
        JOIN documents d ON d.id = c.document_id
        LEFT JOIN classifications cl ON cl.document_id = c.document_id
        ORDER BY c.document_id, c.clause_id
        """,
    )
    return data


def codings_for(con, clause_id):
    data = rows(
        con,
        """
        SELECT f.coding_id, f.indicator_id, b.group_name, b.indicator_name,
               f.coding_value, f.unit, f.calc_base, f.apply_condition,
               f.wording_type, f.specificity, f.missing_status, f.review_status,
               f.extract_method, f.evidence_quote, f.codebook_version
        FROM feature_codings f
        LEFT JOIN codebook b ON b.indicator_id = f.indicator_id
        WHERE f.clause_id = ?
        ORDER BY f.indicator_id
        """,
        (clause_id,),
    )
    for item in data:
        item["审核分档"] = review_bucket(item["review_status"], item["missing_status"])
        item["针对的障碍"] = "待补充"
    return data


def rq1(con):
    return rows(
        con,
        """
        SELECT d.region, c.tool_family, c.material_layer,
               SUBSTR(COALESCE(NULLIF(d.signed_date, ''), NULLIF(d.publication_date, '')), 1, 4) AS year,
               COUNT(DISTINCT c.clause_id) AS clauses,
               COUNT(DISTINCT c.document_id) AS documents
        FROM policy_clauses c
        JOIN documents d ON d.id = c.document_id
        GROUP BY 1, 2, 3, 4
        ORDER BY 1, 2
        """,
    )


def execution(con):
    return rows(
        con,
        """
        SELECT record_id, document_id, clause_id, stage, actor, event_time,
               amount, unit, source_note, match_basis, observed, review_status
        FROM execution_records
        ORDER BY document_id, record_id
        """,
    )


def verification_events(con):
    return rows(
        con,
        """
        SELECT event_id, region, project_or_item, stage, reported_date,
               value_text, unit, value_semantics, entity_name, source_id, limitations
        FROM verification_events
        ORDER BY region, event_id
        """,
    )


def conditions():
    con = local_connect()
    try:
        return rows(con, "SELECT * FROM condition_rows ORDER BY row_id")
    finally:
        con.close()


def add_conditions(records):
    con = local_connect()
    try:
        con.executemany(
            """
            INSERT INTO condition_rows
            (indicator_name, unit, region, year, source, definition, value_text, imported_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            records,
        )
        con.commit()
    finally:
        con.close()


def checks(con):
    items = []

    def add(name, ok, detail):
        items.append({"检查": name, "通过": "是" if ok else "否", "说明": detail})

    dup_docs = rows(
        con, "SELECT COUNT(*) AS n FROM (SELECT id FROM documents GROUP BY id HAVING COUNT(*) > 1)"
    )[0]["n"]
    add("文件编号不重复", dup_docs == 0, f"重复编号 {dup_docs} 个")
    orphan_versions = rows(
        con,
        """
        SELECT COUNT(*) AS n FROM text_versions v
        LEFT JOIN documents d ON d.id = v.document_id
        WHERE d.id IS NULL
        """,
    )[0]["n"]
    add("版本都能对上文件", orphan_versions == 0, f"找不到文件的版本 {orphan_versions} 条")
    orphan_clauses = rows(
        con,
        """
        SELECT COUNT(*) AS n FROM policy_clauses c
        LEFT JOIN documents d ON d.id = c.document_id
        WHERE d.id IS NULL
        """,
    )[0]["n"]
    add("条款都能对上文件", orphan_clauses == 0, f"找不到文件的条款 {orphan_clauses} 条")
    orphan_codings = rows(
        con,
        """
        SELECT COUNT(*) AS n FROM feature_codings f
        LEFT JOIN policy_clauses c ON c.clause_id = f.clause_id
        WHERE c.clause_id IS NULL
        """,
    )[0]["n"]
    add("编码都能对上条款", orphan_codings == 0, f"找不到条款的编码 {orphan_codings} 条")
    broken_links = rows(
        con,
        """
        SELECT COUNT(*) AS n FROM relations r
        LEFT JOIN documents a ON a.id = r.from_id
        LEFT JOIN documents b ON b.id = r.to_id
        WHERE a.id IS NULL OR b.id IS NULL
        """,
    )[0]["n"]
    add("版本关系两端都有文件", broken_links == 0, f"断裂关系 {broken_links} 条")
    missing_title = rows(
        con, "SELECT COUNT(*) AS n FROM documents WHERE TRIM(IFNULL(title, '')) = ''"
    )[0]["n"]
    add("文件都有标题", missing_title == 0, f"标题为空 {missing_title} 条")
    zero_text = rows(
        con, "SELECT COUNT(*) AS n FROM documents WHERE text = '0'"
    )[0]["n"]
    add("缺失正文没有写成字符 0", zero_text == 0, f"正文为字符 0 的记录 {zero_text} 条")
    zero_code = rows(
        con,
        "SELECT COUNT(*) AS n FROM feature_codings WHERE coding_value IN ('0', '0.0')",
    )[0]["n"]
    add("编码值没有写成 0", zero_code == 0, f"编码值为 0 的记录 {zero_code} 条")
    return items


def edit_log(con, limit=30):
    return rows(
        con,
        """
        SELECT edit_id, record_id, field_name, old_value, new_value, edited_at, reason, actor
        FROM edit_log
        ORDER BY edit_id DESC
        LIMIT ?
        """,
        (limit,),
    )


def now_stamp():
    return datetime.now().strftime("%Y%m%d-%H%M%S")
