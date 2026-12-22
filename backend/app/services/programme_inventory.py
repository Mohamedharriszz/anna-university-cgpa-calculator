"""Fail-closed validation for official programme inventory snapshots."""
from collections import Counter
from urllib.parse import urlparse

class ProgrammeInventoryError(ValueError):
    pass

def validate_programme_inventory(data):
    def require(ok, message):
        if not ok:
            raise ProgrammeInventoryError(message)
    require(isinstance(data, dict), "inventory must be an object")
    scope=data.get("scope", {})
    require(scope.get("institution_scope")=="affiliated_non_autonomous", "unsupported institution scope")
    require(scope.get("degrees")==["B.E.","B.Tech."] and scope.get("study_mode")=="full_time", "inventory degree/study mode scope invalid")
    require(scope.get("calculation_enabled") is False, "inventory cannot enable calculation")
    require({"autonomous_colleges","anna_university_university_departments"}.issubset(set(scope.get("excludes",[]))), "unsupported scopes must be explicit")
    snapshots=data.get("snapshots")
    require(isinstance(snapshots,list) and len(snapshots)==5, "exactly five official snapshots required")
    ids=set(); total=0
    for s in snapshots:
        sid=s.get("snapshot_id")
        require(isinstance(sid,str) and sid and sid not in ids, "snapshot IDs must be unique")
        ids.add(sid)
        require(s.get("institution_scope")=="affiliated_non_autonomous" and s.get("study_mode")=="full_time", f"{sid}: unsupported scope or mode")
        require(s.get("source_authority")=="Anna University Centre for Academic Courses", f"{sid}: invalid source authority")
        u=urlparse(s.get("source_url",""))
        require(u.scheme=="https" and u.netloc=="cac.annauniv.edu", f"{sid}: official CAC HTTPS source required")
        groups=s.get("faculty_groups",[])
        require(isinstance(groups,list) and groups, f"{sid}: faculty groups required")
        faculty=set(); names=[]
        for g in groups:
            f=g.get("faculty")
            require(isinstance(f,str) and f and f not in faculty, f"{sid}: duplicate faculty group")
            faculty.add(f)
            p=g.get("programmes")
            require(isinstance(p,list) and p, f"{sid}/{f}: programme list required")
            names.extend(p)
        normalized=[n.strip().casefold() for n in names if isinstance(n,str)]
        dup=[n for n,c in Counter(normalized).items() if c>1]
        require(not dup, f"{sid}: duplicate programme listing {dup}")
        require(len(normalized)==len(names) and all(n.strip() for n in names), f"{sid}: invalid programme name")
        require(s.get("inventory_status")=="official_programme_list_captured_course_rows_not_yet_ingested", f"{sid}: must not imply course verification")
        total+=len(names)
    summary=data.get("validation_summary",{})
    require(summary.get("snapshot_count")==5, "snapshot count mismatch")
    require(summary.get("all_calculation_disabled") is True and scope.get("calculation_enabled") is False, "calculation lock missing")
    require(summary.get("course_rows_ingested") is False, "inventory must not claim course rows ingested")
    return {"snapshots":len(snapshots),"programme_listings":total}
