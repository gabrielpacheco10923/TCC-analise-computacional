from CLP.database.database import init_db, add_inspection, set_status, publish_plc_snapshot as _publish_plc_snapshot
init_db()
def log_inspection(result,match_percent,color_name="vermelho",defect=None,details=None,timestamp=None,inspection_id=None):
    add_inspection(result,match_percent,color_name,defect,details,timestamp,inspection_id)
def set_component_status(component,status,detail=""):
    set_status(component,status,detail)
def publish_plc_snapshot(data):
    _publish_plc_snapshot(data)
