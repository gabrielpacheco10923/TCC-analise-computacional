import sqlite3, json
from pathlib import Path
from datetime import datetime
DB_PATH = Path(__file__).with_name("inspecoes.db")
def connect():
    c=sqlite3.connect(DB_PATH,timeout=10); c.row_factory=sqlite3.Row; return c
def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS inspections (id INTEGER PRIMARY KEY AUTOINCREMENT, inspection_id TEXT UNIQUE, timestamp TEXT NOT NULL, result TEXT NOT NULL, match_percent REAL, color_name TEXT, defect TEXT, details_json TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS component_status (component TEXT PRIMARY KEY,status TEXT NOT NULL,detail TEXT,updated_at TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS plc_snapshots (id INTEGER PRIMARY KEY AUTOINCREMENT,timestamp TEXT NOT NULL,data_json TEXT NOT NULL)""")
        for name in ("opencv","opta","arduino"):
            c.execute("INSERT OR IGNORE INTO component_status VALUES (?,?,?,?)",(name,"desconhecido","Aguardando atualização.",datetime.now().isoformat(timespec="seconds")))
def add_inspection(result,match_percent,color_name="não informado",defect=None,details=None,timestamp=None,inspection_id=None):
    result=str(result).upper()
    if result not in ("APROVADA","REPROVADA"): raise ValueError("resultado deve ser APROVADA ou REPROVADA")
    score=float(match_percent) if match_percent is not None else None
    if score is not None and not 0<=score<=100: raise ValueError("match_percent deve estar entre 0 e 100")
    ts=timestamp or datetime.now().isoformat(timespec="seconds")
    iid=inspection_id or f"INS-{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
    with connect() as c: c.execute("INSERT OR REPLACE INTO inspections (inspection_id,timestamp,result,match_percent,color_name,defect,details_json) VALUES (?,?,?,?,?,?,?)",(iid,ts,result,score,color_name,defect,json.dumps(details or {},ensure_ascii=False)))
def set_status(component,status,detail=""):
    if component.lower() not in ("opencv","opta","arduino"): raise ValueError("componente inválido")
    with connect() as c: c.execute("""INSERT INTO component_status VALUES (?,?,?,?) ON CONFLICT(component) DO UPDATE SET status=excluded.status,detail=excluded.detail,updated_at=excluded.updated_at""",(component.lower(),str(status),str(detail),datetime.now().isoformat(timespec="seconds")))
def publish_plc_snapshot(data):
    with connect() as c: c.execute("INSERT INTO plc_snapshots (timestamp,data_json) VALUES (?,?)",(datetime.now().isoformat(timespec="seconds"),json.dumps(data,ensure_ascii=False)))
def get_latest_plc_snapshot():
    with connect() as c: r=c.execute("SELECT timestamp,data_json FROM plc_snapshots ORDER BY id DESC LIMIT 1").fetchone()
    return {"timestamp":r["timestamp"],**json.loads(r["data_json"])} if r else {}
def get_summary():
    with connect() as c: r=c.execute("""SELECT COUNT(*) total,SUM(CASE WHEN result='APROVADA' THEN 1 ELSE 0 END) approved,SUM(CASE WHEN result='REPROVADA' THEN 1 ELSE 0 END) rejected,AVG(match_percent) avg_match FROM inspections""").fetchone()
    return {"total":r["total"] or 0,"approved":r["approved"] or 0,"rejected":r["rejected"] or 0,"avg_match":r["avg_match"] or 0.0}
def get_inspections(limit=500):
    with connect() as c: rows=c.execute("SELECT inspection_id,timestamp,result,match_percent,color_name,defect,details_json FROM inspections ORDER BY timestamp DESC LIMIT ?",(int(limit),)).fetchall()
    out=[]
    for row in rows:
        item=dict(row); item["details"]=json.loads(item.pop("details_json") or "{}"); out.append(item)
    return out
def get_status():
    with connect() as c: rows=c.execute("SELECT component,status,detail,updated_at FROM component_status").fetchall()
    out={}
    for r in rows:
        out[r["component"]]=r["status"]; out[r["component"]+"_detail"]=r["detail"]; out[r["component"]+"_updated_at"]=r["updated_at"]
    return out
