from storage import connect
from presentation import results_table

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
    if filters.get("source", "All") != "All":
        parts.append("source = ?")
        args.append(filters["source"]) 
    return " WHERE " + " AND ".join(parts), args

# turning large lists to pages with 20 
def count(filters):  #
    clause, args = conditions(filters) 
    with connect() as db: 
        return db.execute("SELECT COUNT(*) FROM checks" + clause, args).fetchone()[0]

# get 20 strings for page(pagination)
def read(filters, page=1, oldest=False):
    clause, args = conditions(filters) 
    order = "ASC" if oldest else "DESC" 
    query = "SELECT * FROM checks" + clause + f" ORDER BY stamp {order}, id {order}" 
    if page is not None:
        query += " LIMIT 20 OFFSET ?"
        args.append((page - 1) * 20) 
    with connect() as db: 
        return [dict(row) for row in db.execute(query, args)]
def export(filters, oldest=False):
    data = results_table(read(filters, None, oldest))
    for column in ["API Name", "URL"]:
        for index, value in data[column].items():
            if value.lstrip().startswith(("=", "+", "-", "@")):
                data.at[index, column] = "'" + value
    return data.to_csv(index=False).encode("utf-8-sig") 

# collect points for graph
def points(filters, total):
    clause, args = conditions(filters)
    clause += " AND code IS NOT NULL" 
    if total > 200:
        query = "SELECT substr(stamp,1,10) AS moment, AVG(ms) AS latency FROM checks"
        query += clause + " GROUP BY moment ORDER BY moment"
    else:
        query = "SELECT stamp AS moment, ms AS latency FROM checks" + clause + " ORDER BY stamp,id"
    with connect() as db: 
        return [dict(row) for row in db.execute(query, args)]