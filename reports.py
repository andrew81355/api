from storage import connect


def conditions(filters):  # string conditions for sql from entered filters
    parts = ["1"]
    args = []
    text = filters.get("search", "").strip()
    if text:
        parts.append("(instr(lower(name), lower(?)) OR instr(lower(url), lower(?)))")  # check if string is a part of full string (name or url)
        args.extend([text, text])
    if filters.get("start"):
        parts.append("stamp >= ?")
        args.append(filters["start"])
    if filters.get("end"):
        parts.append("stamp < ?")
        args.append(filters["end"])
    status = filters.get("status", "All")
    if status == "No HTTP Response":
        parts.append("code IS NULL")
    elif str(status).endswith("xx"):
        lower = int(status[0]) * 100
        parts.append("code BETWEEN ? AND ?")
        args.extend([lower, lower + 99])
    elif status != "All":
        parts.append("code = ?")
        args.append(int(status))
    if filters.get("issue", "All") != "All":
        parts.append("EXISTS (SELECT 1 FROM json_each(issues) WHERE value = ?)")
        args.append(filters["issue"])
    if filters.get("over") is not None:
        parts.append("ms > ?")
        args.append(filters["over"])
    return " WHERE " + " AND ".join(parts), args


def read(filters):
    clause, args = conditions(filters)
    with connect() as db:
        rows = db.execute("SELECT * FROM checks" + clause + " ORDER BY stamp DESC,id DESC LIMIT 20", args)  
        return [dict(row) for row in rows]