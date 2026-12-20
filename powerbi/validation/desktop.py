"""Compare local Analysis Services exports with the independent SQL audit."""
import json,math
from powerbi.build import PRIVATE,DAX,write
from powerbi.validation.targets import targets

def read(file):
    raw=file.read_bytes()
    return json.loads(raw.decode("utf16" if raw.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8-sig"))

def compare():
    dest=PRIVATE/'final'
    targets()
    expected=read(PRIVATE/'measure_targets.json')
    measured=read(dest/'bulk.json')
    counts=read(dest/'counts.json')
    assert set(measured)==set(DAX)
    accepted={}
    contextual={}
    mismatches={}
    for name,actual in measured.items():
        target=expected[name]
        if target is None or isinstance(target,str):
            contextual[name]=actual
        elif isinstance(actual,(int,float)) and math.isclose(actual,target,rel_tol=0,abs_tol=0.00011):
            accepted[name]=actual
        else:mismatches[name]=dict(actual=actual,expected=target)
    report=dict(counts=counts,matched=accepted,contextual=contextual,mismatches=mismatches)
    write(dest/'dax_reconciliation.json',report)
    print('Matched',len(accepted),'context checks',len(contextual),'mismatches',len(mismatches))
    if mismatches or not all(counts.values()):raise SystemExit('Incomplete model or numeric mismatch')
if __name__=='__main__':compare()
