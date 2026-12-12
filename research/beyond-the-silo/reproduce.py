"""Run from this directory with Python 3.10+ and SQLite 3.39+."""
import csv, hashlib, json, platform, sqlite3, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from decimal import Decimal
from copy import deepcopy
from collections import Counter
root=Path(__file__).resolve().parent
lab=root/'lab'
out=root/'results'
out.mkdir(exist_ok=True)
for item in csv.DictReader((root/'sources.tsv').open(),delimiter='\t'):
    raw=(root/item['file']).read_bytes()
    if hashlib.sha1(b'blob %d\0'%len(raw)+raw).hexdigest()!=item['blob']:
        raise ValueError(item['file'])
if sqlite3.sqlite_version_info<(3,39,0): raise RuntimeError('SQLite 3.39+ required')
if not __debug__: raise RuntimeError('Use Python without -O')
sys.path.insert(0,str(lab))
from src.validate_migration import validate_migration
r=subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','tests','-v'],cwd=lab,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
(out/'original_tests.txt').write_text(r.stdout)
print(r.stdout)
r.check_returncode()
src=lab/'data/hana_orders.csv'
tgt=lab/'data/fabric_orders.csv'
assert src.read_bytes()==tgt.read_bytes()
base=list(csv.DictReader(src.open()))
fields=list(base[0])
sql=(lab/'sql/reconciliation_checks.sql').read_text()
def checks(a,b):
    db=sqlite3.connect(':memory:')
    for name,rows in [('staging.hana_orders',a),('curated.fabric_orders',b)]:
        db.execute("attach ':memory:' as "+name.split('.')[0])
        db.execute('create table '+name+'(order_id text,customer_id text,product text,quantity integer,unit_price numeric,order_date text,status text)')
        db.executemany('insert into '+name+' values (?,?,?,?,?,?,?)',[tuple(x[k] for k in fields) for x in rows])
    res=[db.execute(s).fetchall() for s in sql.split(';') if s.strip()]
    db.close()
    assert len(res)==7
    return dict(zip(['counts','duplicates_source','duplicates_target','nulls_source','nulls_target','daily_differences','status_counts'],res))
cases={}
with TemporaryDirectory() as tmp:
    def save(rows,name):
        p=Path(tmp)/name
        with p.open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        return p
    def case(name,a,b,expected):
        v=validate_migration(save(a,'a.csv'),save(b,'b.csv'))
        assert v['passed']==expected,name
        q=checks(a,b)
        status=[Counter(x['status'] for x in rows) for rows in (a,b)]
        flags=[len(a)!=len(b),bool(q['duplicates_source'] or q['duplicates_target']),bool(q['nulls_source'] or q['nulls_target']),bool(q['daily_differences']),status[0]!=status[1]]
        cases[name]=dict(expected_pass=expected,actual=v,sql=q,sql_flags=flags)
        print(name,len(b),v['passed'],len(v['field_level_mismatches']),''.join('1' if x else '-' for x in flags))
        return v
    case('B0',base,base,True)
    x=base[2]
    assert case('D1',base,base+[x],False)['duplicate_business_keys']['target']==['ORD-1003']
    assert case('D2',base,base[:2]+base[3:],False)['records_missing_from_target']==['ORD-1003']
    assert case('D3',base,base+[dict(x,order_id='ORD-9001')],False)['unexpected_extra_target_records']==['ORD-9001']
    for id_,k,val in [('D4','customer_id',''),('D5','quantity','999'),('D6','unit_price','0.33'),('D7','status','SHIPPED'),('P1','unit_price','0.320')]:
        b=deepcopy(base)
        b[2][k]=val
        v=case(id_,base,b,False)
        assert v['field_level_mismatches']==[dict(order_id=x['order_id'],field=k,source_value=x[k],target_value=val)]
        if id_=='D4': assert v['missing_required_fields']['target'][0]['fields']==[k]
    b=deepcopy(base)
    b[2]['status'],b[3]['status']=b[3]['status'],b[2]['status']
    assert len(case('D8',base,b,False)['field_level_mismatches'])==2
    case('P2',base,base[::-1],True)
    b=deepcopy(base)
    b[2]['quantity']='-1'
    case('P3',b,b,True)
    assert not any(cases['D8']['sql_flags'])
print('Units',sum(int(x['quantity']) for x in base),'Value',sum(int(x['quantity'])*Decimal(x['unit_price']) for x in base))
(out/'cases.json').write_text(json.dumps(cases,indent=2)+'\n')
(out/'environment.txt').write_text(platform.python_implementation()+' '+platform.python_version()+' '+platform.system()+' '+platform.machine()+' SQLite '+sqlite3.sqlite_version+'\n')
