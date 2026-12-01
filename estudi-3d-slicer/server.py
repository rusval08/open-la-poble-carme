import http.server, json, os, re, struct, tempfile, pathlib, subprocess, threading, zipfile, time, math, sys
from urllib.parse import urlparse
ROOT=pathlib.Path('/opt/creality/squashfs-root')
ORIGIN='https://estudi-3d-pro-neo.onrender.com'
MACHINE='Creality K2 SE 0.4 nozzle'
PROCESS='0.20mm Standard @Creality K2 SE 0.4 nozzle'
MATERIALS={'PLA':'Generic PLA','PETG':'Generic PETG'}
LOCK=threading.Lock()
STATUS={'ready':False,'state':'Iniciant prova del laminador','materials':[]}
last_jobs=[]
MAX=20_000_000

def profile_root():
    for p in ROOT.rglob(MACHINE+'.json'):
        if p.parent.name=='machine' and p.parent.parent.name=='Creality': return p.parent.parent
    raise RuntimeError('No hi ha perfil oficial K2 SE al paquet')

def profile(base,kind,name,seen=()):
    if name in seen: raise RuntimeError('Herència circular')
    p=base/kind/(name+'.json')
    if not p.exists():
        p=next((x for x in base.parent.rglob(name+'.json') if x.parent.name==kind),None)
    if p is None or not p.exists(): raise RuntimeError('Perfil base absent: '+name)
    o=json.loads(p.read_text())
    parent=o.get('inherits')
    d=profile(base,kind,parent,seen+(name,)) if parent else {}
    d.update(o)
    d.pop('inherits',None)
    return d

def check_stl(b):
    if len(b)<84 or len(b)>MAX: raise ValueError('STL buit o massa gran')
    n=struct.unpack_from('<I',b,80)[0]
    if n<4 or n>350000 or len(b)!=84+50*n: raise ValueError('STL binari no vàlid')
    lo=[float('inf')]*3; hi=[-float('inf')]*3
    for i in range(n):
        for p in range(3):
            vals=struct.unpack_from('<fff',b,84+50*i+12+12*p)
            for k,v in enumerate(vals):
                if not math.isfinite(v): raise ValueError('Coordenades no vàlides')
                lo[k]=min(lo[k],v);hi[k]=max(hi[k],v)
    d=[hi[k]-lo[k] for k in range(3)]
    if any(v<=0 or v>lim for v,lim in zip(d,[220,215,245])): raise ValueError('Peça fora del volum K2 SE')
    return d

def get_gcode(out):
    candidates=list(out.rglob('*.gcode'))
    if len(candidates)==1: b=candidates[0].read_bytes()
    elif not candidates:
        files=list(out.rglob('*.3mf'))
        if len(files)!=1: raise RuntimeError('No s’ha generat una única placa')
        with zipfile.ZipFile(files[0]) as z:
            names=[x for x in z.namelist() if x.lower().endswith('.gcode')]
            if len(names)!=1 or z.getinfo(names[0]).file_size>100_000_000: raise RuntimeError('Sortida laminada no vàlida')
            b=z.read(names[0])
    else: raise RuntimeError('Múltiples fitxers de sortida')
    if len(b)>100_000_000 or len(b)<1000 or b'\x00' in b or not re.search(rb'(?m)^\s*G[01]\s+[^;\r\n]*\bE-?\d',b) or not re.search(rb'(?m)^\s*START_PRINT\b',b) or not re.search(rb'(?m)^\s*END_PRINT\b',b): raise RuntimeError('G-code incomplet o incompatible amb les macros oficials')
    return b

def slice_file(data,material,support):
    check_stl(data)
    base=profile_root()
    with tempfile.TemporaryDirectory(prefix='job-',dir='/tmp/slicer') as t:
        p=pathlib.Path(t);out=p/'out';out.mkdir()
        (p/'part.stl').write_bytes(data)
        machine=profile(base,'machine',MACHINE)
        process=profile(base,'process',PROCESS)
        filament=profile(base,'filament',MATERIALS[material]+' @'+MACHINE)
        if machine.get('printer_model')!='Creality K2 SE' or str(machine.get('printable_height'))!='245': raise RuntimeError('Perfil inesperat')
        process['enable_support']='1' if support else '0'
        for name,obj in [('machine',machine),('process',process),('filament',filament)]:
            (p/(name+'.json')).write_text(json.dumps(obj))
        settings=str(p/'machine.json')+';'+str(p/'process.json')
        args=['xvfb-run','-a',str(ROOT/'AppRun'),'--slice','0','--outputdir',str(out),'--load-settings',settings,'--load-filaments',str(p/'filament.json'),'--arrange','1',str(p/'part.stl')]
        try:
            r=subprocess.run(args,cwd=p,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=100)
        except subprocess.TimeoutExpired: raise RuntimeError('Temps límit del laminador')
        if r.returncode: print('Slicer exit',r.returncode,r.stdout[-1800:].decode(errors='replace'),flush=True);raise RuntimeError('El laminador ha rebutjat la peça')
        return get_gcode(out)

def cube():
    v=[(x,y,z) for z in [0,10] for x,y in [(-5,-5),(5,-5),(5,5),(-5,5)]]
    f=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    return bytes(80)+struct.pack('<I',len(f))+b''.join(struct.pack('<12fH',0,0,0,*v[a],*v[b],*v[c],0) for a,b,c in f)

def selftest():
    try:
        for m in MATERIALS:
            try: 
                b=slice_file(cube(),m,False)
                STATUS['materials'].append(m)
                print('Selftest',m,len(b),flush=True)
            except Exception as e: print('Selftest failed',m,str(e),flush=True)
        STATUS['ready']=bool(STATUS['materials'])
        STATUS['state']='Prova de laminació superada' if STATUS['ready'] else 'Prova del laminador no superada; exportació directa desactivada'
    except Exception as e:
        print(str(e),flush=True);STATUS['state']='Error de configuració del laminador'

class Handler(http.server.BaseHTTPRequestHandler):
    def headers_common(self):
        self.send_header('Access-Control-Allow-Origin',ORIGIN)
        self.send_header('Access-Control-Allow-Methods','GET,POST,OPTIONS')
        self.send_header('Access-Control-Allow-Headers','Content-Type')
        self.send_header('Cache-Control','no-store')
    def send_json(self,code,body):
        b=json.dumps(body).encode()
        self.send_response(code);self.headers_common();self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def do_OPTIONS(self):
        self.send_response(204);self.headers_common();self.end_headers()
    def do_GET(self):
        if self.path=='/health': self.send_json(200,STATUS)
        else: self.send_json(404,{'error':'No disponible'})
    def do_POST(self):
        if urlparse(self.path).path!='/slice': return self.send_json(404,{'error':'No disponible'})
        if self.headers.get('Origin')!=ORIGIN: return self.send_json(403,{'error':'Origen no permès'})
        if not STATUS['ready']: return self.send_json(503,{'error':STATUS['state']})
        from urllib.parse import parse_qs
        q=parse_qs(urlparse(self.path).query);m=q.get('material',[''])[0];support=q.get('support',['0'])[0]=='1'
        if m not in STATUS['materials']: return self.send_json(400,{'error':'Material no disponible'})
        try: n=int(self.headers.get('Content-Length','0'))
        except ValueError: n=0
        if n<84 or n>MAX: return self.send_json(413,{'error':'Mida STL no admesa'})
        if not LOCK.acquire(False): return self.send_json(429,{'error':'Laminador ocupat'})
        try:
            now=time.time();last_jobs[:]=[x for x in last_jobs if now-x<3600]
            if len(last_jobs)>=8: return self.send_json(429,{'error':'Límit temporal de laminacions'})
            self.connection.settimeout(20);data=self.rfile.read(n);last_jobs.append(now)
            b=slice_file(data,m,support)
            self.send_response(200);self.headers_common();self.send_header('Content-Type','application/octet-stream');self.send_header('Content-Disposition','attachment; filename="peca-k2-se.gcode"');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
        except ValueError as e: self.send_json(400,{'error':str(e)})
        except Exception as e:
            print('Slice failed',str(e),flush=True)
            try: self.send_json(422,{'error':'No s’ha pogut laminar amb el perfil oficial. No s’ha generat cap fitxer.'})
            except Exception: pass
        finally: LOCK.release()

if __name__=='__main__':
    threading.Thread(target=selftest,daemon=True).start()
    http.server.ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','10000'))),Handler).serve_forever()
