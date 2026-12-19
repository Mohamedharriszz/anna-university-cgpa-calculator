import json
from pathlib import Path
DATA_PATH=Path(__file__).resolve().parents[1]/'data'/'ai_ds_r2021_extracted.json'
def load_ai_ds_r2021_catalogue(): return json.loads(DATA_PATH.read_text(encoding='utf-8'))
def lookup_course(course_code:str,*,include_unverified:bool=True):
 data=load_ai_ds_r2021_catalogue()
 if not data.get('enabled_for_calculation') and not include_unverified: return None
 key=course_code.strip().upper(); row=next((item for item in data['courses'] if item['course_code'].upper()==key),None)
 if row is None: return None
 return {**row,'ruleset_id':data['ruleset_id'],'source_url':data['source_url'],'verified':bool(data.get('enabled_for_calculation')),'usable_for_calculation':bool(data.get('enabled_for_calculation'))}
