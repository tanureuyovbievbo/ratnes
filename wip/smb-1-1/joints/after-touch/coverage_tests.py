import sys,ast,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import checkspeed as c
import baseline as b
for p in pathlib.Path(__file__).parent.glob('*.py'): ast.parse(p.read_text(encoding='utf8'))
f=b.load(b.F4);k=b.load(b.K4);M=b.mask;a=b.synthetic_c004(1)
bad=[];total=0
def case(name,lines,mode='K',want=False,pin=True):
 global total
 total+=1
 try: ok=c.check(c.analyze(lines),mode,pin)[0]
 except Exception as e:bad.append(name+':'+type(e).__name__);return
 if ok is not want:bad.append(name)
def change(lines,start,fn):
 v=lines.copy();i=next(i for i,l in enumerate(v) if l.startswith(start));v[i]=fn(v[i]);return v
def top(lines,vals):return change(lines,'top 159 ',lambda l:'top 159 '+M(vals))
def pair(lines,q,v,mask):
 def edit(l):
  w=l.split();i=next(i for i in range(3,len(w),2) if w[i]==str(v))
  w[i:i+2]=[str(v),mask] if mask else []
  return ' '.join(w)
 return change(lines,'canon 159 '+str(q)+' ',edit)
F=pair(pair(pair(top(f,range(6)),1075,4,M(range(128))),1075,5,M(range(16))),1802,5,M([144]))
K=pair(top(k,[0,1,2,3,4,252,253,254,255]),1075,4,M(range(128)))
case('F-boundary',F,'F',True,False);case('K-boundary',K,'K',True,False)
case('F-speed-06',top(F,range(7)),'F',False,False)
for v in [5,251]:case('K-speed-'+str(v),top(K,[0,1,2,3,4,252,253,254,255,v]),'K',False,False)
for label,q,v,mask in [('fraction04',1075,4,M([127,128])),('fraction05',1075,5,M([15,16])),('mixed-force',1802,5,M([143,144])),('missing-force',1802,5,None),('empty-fraction',1075,5,M([]))]:
 case(label,pair(F,q,v,mask),'F',False,False)
for label,prefix,fn in [('nonhex','top 159 ',lambda l:'top 159 '+'g'*64),('dangling','canon 159 1075 ',lambda l:l+' 6'),('dup-key','canon 159 1075 ',lambda l:l.replace(' 4 ',' 4 '+b.FULL+' 4 ',1))]:
 case(label,change(F,prefix,fn),'F',False,False)
case('dup-top',['top 159 '+M([6])]+F,'F',False,False)
def swap(i,s):return a[:i]+[s]+a[i+1:]
case('valid',a,want=True)
for name,token in [('short','10'),('high-bit','1'+M([4]))]:case(name,swap(3,a[3].replace(M([4]),token)))
case('dup-only',a[:4]+['only 1 2049 '+M([1])]+a[4:])
case('invalid-variant',a+['variant 49156 999999'])
def span(s):return swap(3,a[3].replace('49156 49173',s))
for name,r in [('gap','49150 49155 49157 49173'),('odd-range','49156 49173 49174'),('wrong-range','1 2'),('missing-range',''),('overwide','49155 49174')]:case(name,span(r))
# Strict audit requires the complete intended interval. Endpoint-only coverage is not proof.
for r in ['49156 49156','49155 49156']:case('partial-range-'+r,span(r))
case('split-binding',swap(5,'variant 49156 2')+[a[3].replace('49156','49157')])
case('later-valid',span('49157 49173')[:5]+[a[3],'only 2 2049 '+M([0]),'variant 49156 2'],want=True)
case('mixed-X',swap(4,'only 1 2049 '+M([0,1])))
case('fake-K5',swap(2,'class 159 0 3 '+' '.join([M([4])]*3)))
case('truncated',swap(2,'class 159 0 3'))
case('malformed',swap(2,'class bad 0 3'))
case('wrong-X',swap(4,'only 1 2049 '+M([1])))
case('missing-X',a[:4]+a[5:])
case('empty-op',swap(3,a[3].replace(M([4]),M([]))))
print(total,'cases;',len(bad),'discrepancies:',','.join(bad))
if bad:sys.exit(1)
print('Independent structural checks passed. No proof verdict.')

