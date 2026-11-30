"""PharmaLead AI local demo API. Uses only the Python standard library."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, uuid, csv, io, os, base64, hmac
from datetime import datetime, timezone

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "leads.json"
if os.getenv("DATA_DIR"):
    DATA = Path(os.environ["DATA_DIR"]) / "leads.json"
DATA.parent.mkdir(exist_ok=True)
REPRESENTATIVES = [
 {"name":"Ananya Rao","territory":"Bengaluru","specialties":["Oncology","Diagnostics"],"workload":8,"capacity":16,"availability":"Available","segment":"Hospital"},
 {"name":"Rohan Mehta","territory":"Mysuru","specialties":["Cardiology","Vaccines"],"workload":6,"capacity":14,"availability":"Available","segment":"Clinic"},
 {"name":"Kavya Iyer","territory":"Bengaluru","specialties":["Cardiology","Diagnostics"],"workload":12,"capacity":16,"availability":"Limited","segment":"Laboratory"},
 {"name":"Arjun Nair","territory":"Mangaluru","specialties":["Oncology","Vaccines"],"workload":5,"capacity":14,"availability":"Available","segment":"Distributor"},
 {"name":"Meera Shah","territory":"Hubballi","specialties":["Diagnostics","Vaccines"],"workload":7,"capacity":14,"availability":"Available","segment":"Hospital"},
]
SEED = [
 {"name":"ABC Multispecialty Hospital","contact":"Dr. Nisha Menon","email":"nisha.menon@abchospital.example","phone":"+91 98765 40122","type":"Hospital","specialty":"Oncology","city":"Bengaluru","product":"Oncology diagnostics","source":"Website inquiry","intent":"Demo request","engagement":"Webinar attended","value":1850000,"stage":"Qualified","consent":True,"notes":"Requested a product discussion for the oncology diagnostics portfolio.","created":"2026-11-28","owner":"Ananya Rao"},
 {"name":"Aarogya Diagnostics","contact":"Vikram Shetty","email":"vikram@aarogyadiagnostics.example","phone":"+91 98450 11224","type":"Laboratory","specialty":"Diagnostics","city":"Mysuru","product":"Molecular diagnostics","source":"Healthcare conference","intent":"Quotation request","engagement":"Booth scan + brochure","value":920000,"stage":"New","consent":True,"notes":"Expanding molecular testing capacity in Q1.","created":"2026-11-28","owner":None},
 {"name":"Sanjeevani Care Network","contact":"Dr. Priya Kulkarni","email":"priya.k@scn.example","phone":"+91 99001 22119","type":"Hospital","specialty":"Cardiology","city":"Bengaluru","product":"Cardiology portfolio","source":"Field representative","intent":"Product inquiry","engagement":"Repeat website visits","value":1320000,"stage":"Contacted","consent":True,"notes":"Asked for clinical evidence and a meeting with the cardiology team.","created":"2026-11-25","owner":"Kavya Iyer"},
 {"name":"MedAxis Distribution","contact":"Suresh Patil","email":"suresh@medaxis.example","phone":"+91 98440 77812","type":"Distributor","specialty":"Vaccines","city":"Hubballi","product":"Vaccines","source":"Partner registration","intent":"Partnership inquiry","engagement":"Registration completed","value":2400000,"stage":"Qualified","consent":True,"notes":"Interested in regional distribution rights.","created":"2026-11-23","owner":None},
 {"name":"Nandi Community Clinic","contact":"Dr. Kiran Rao","email":"kiran.rao@nandi.example","phone":"+91 98860 31711","type":"Clinic","specialty":"Cardiology","city":"Mysuru","product":"Cardiology portfolio","source":"Digital campaign","intent":"Product inquiry","engagement":"Email click","value":280000,"stage":"New","consent":False,"notes":"Campaign lead. Marketing consent not yet recorded.","created":"2026-11-22","owner":None},
 {"name":"Kaveri Research Institute","contact":"Dr. Farah Khan","email":"farah@kaveriresearch.example","phone":"+91 97410 88102","type":"Research institution","specialty":"Oncology","city":"Mangaluru","product":"Oncology therapeutics","source":"Scientific webinar","intent":"Meeting request","engagement":"Webinar attended + follow-up","value":1680000,"stage":"Meeting booked","consent":True,"notes":"Requested a scientific exchange with the oncology team.","created":"2026-11-20","owner":"Arjun Nair"},
 {"name":"Veda Specialty Hospital","contact":"Dr. Ajay Hegde","email":"ajay@vedahospital.example","phone":"+91 99009 42440","type":"Hospital","specialty":"Diagnostics","city":"Hubballi","product":"Molecular diagnostics","source":"Medical exhibition","intent":"Demo request","engagement":"Demo attended","value":1450000,"stage":"Proposal","consent":True,"notes":"Proposal sent 18 Nov; no response since.","created":"2026-11-10","owner":"Meera Shah"},
 {"name":"Sparsh Health Labs","contact":"Anita Rao","email":"anita@sparshlabs.example","phone":"+91 98451 67220","type":"Laboratory","specialty":"Diagnostics","city":"Bengaluru","product":"Oncology diagnostics","source":"Website inquiry","intent":"Quotation request","engagement":"Multiple product page visits","value":780000,"stage":"New","consent":True,"notes":"Potential duplicate of lead from 19 Nov. Verify before outreach.","created":"2026-11-19","owner":None},
]
STAGES=["New","Qualified","Contacted","Meeting booked","Proposal","Won","Lost"]

def load():
    if DATA.exists(): return json.loads(DATA.read_text(encoding="utf-8"))
    leads=[]
    for i,x in enumerate(SEED):
        lead={"id":str(uuid.uuid4())[:8],**x,"activity":[]}
        lead["score"],lead["reasons"],lead["priority"]=score(lead)
        leads.append(lead)
    save(leads); return leads
def save(rows): DATA.write_text(json.dumps(rows,indent=2),encoding="utf-8")
def score(x):
    # Transparent heuristic, deliberately not represented as a trained clinical model.
    s=0; why=[]
    org={"Hospital":20,"Laboratory":19,"Distributor":18,"Research institution":17,"Clinic":15,"Pharmacy":13}.get(x.get("type"),10); s+=org; why.append((f"{x.get('type','Organization')} fit",org,"/20"))
    val=int(x.get("value") or 0); vp=20 if val>=1500000 else 16 if val>=900000 else 12 if val>=500000 else 7 if val>=250000 else 3; s+=vp; why.append(("Estimated opportunity",vp,"/20"))
    intent={"Demo request":25,"Quotation request":25,"Meeting request":22,"Partnership inquiry":21,"Product inquiry":15}.get(x.get("intent"),9); s+=intent; why.append(("Purchase intent",intent,"/25"))
    eng={"Demo attended":20,"Webinar attended + follow-up":19,"Webinar attended":16,"Repeat website visits":15,"Multiple product page visits":15,"Booth scan + brochure":14,"Email click":8}.get(x.get("engagement"),9); s+=eng; why.append(("Engagement",eng,"/20"))
    s+=15; why.append(("Territory coverage",15,"/15"))
    if not x.get("consent"): s-=10; why.append(("Consent missing",-10,"compliance hold"))
    s=max(0,min(100,s)); return s,why,("High" if s>=75 else "Medium" if s>=50 else "Low")
def recommend(x, leads):
    candidates=[]
    for r in REPRESENTATIVES:
        territory=15 if r["territory"].lower()==str(x.get("city","")).lower() else 2
        specialty=12 if x.get("specialty") in r["specialties"] else 0
        segment=7 if x.get("type")==r["segment"] else 2
        load=max(0,10-round(r["workload"]/r["capacity"]*10))
        score0=territory+specialty+segment+load+(5 if r["availability"]=="Available" else 1)
        candidates.append((score0,r))
    candidates.sort(key=lambda z:z[0],reverse=True); n,r=candidates[0]
    reasons=[f"{r['territory']} territory" if r['territory'].lower()==str(x.get('city','')).lower() else "regional coverage", f"{x.get('specialty','')} expertise" if x.get('specialty') in r['specialties'] else "available product coverage",f"{r['workload']}/{r['capacity']} active leads",r['availability'].lower()+" availability"]
    return {"name":r["name"],"score":n,"reasons":reasons,"alternatives":[a[1]["name"] for a in candidates[1:3]]}
def action(x):
    if not x.get("consent"): return {"action":"Confirm consent before promotional outreach","channel":"Consent-safe service contact","due":"Today","reason":"Consent is missing; promotional communication is on hold."}
    intent=x.get("intent","")
    a="Schedule a product discussion" if "Demo" in intent or "Meeting" in intent else "Send a tailored product overview" if "Quotation" not in intent else "Prepare a tailored quotation"
    return {"action":a,"channel":"Email or representative call","due":"Within 1 business day" if x.get("priority")=="High" else "Within 3 business days","reason":f"{x.get('engagement','Recent engagement')} indicates {x.get('intent','interest').lower()}."}
def audit(rows, lead, msg):
    lead.setdefault("activity",[]).insert(0,{"at":datetime.now(timezone.utc).isoformat(timespec="minutes"),"event":msg})
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send(self,status,obj,content="application/json"):
        b=obj if isinstance(obj,bytes) else json.dumps(obj).encode(); self.send_response(status); self.send_header("Content-Type",content); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def body(self): return json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
    def parse_request(self):
        if not super().parse_request(): return False
        if self.path.split("?")[0] == "/healthz": return True
        password=os.environ.get("APP_PASSWORD")
        if not password: return True
        expected="Basic "+base64.b64encode((os.getenv("APP_USERNAME","sales")+":"+password).encode()).decode()
        if hmac.compare_digest(self.headers.get("Authorization",""),expected): return True
        self.send_response(401); self.send_header("WWW-Authenticate",'Basic realm="PharmaLead AI", charset="UTF-8"'); self.send_header("Content-Length","0"); self.end_headers(); return False
    def do_OPTIONS(self): self.send(204,{})
    def do_GET(self):
        path=self.path.split("?")[0]; rows=load()
        if path=="/healthz": return self.send(200,{"status":"ok"})
        if path=="/" or path in ("/index.html","/app.js","/styles.css"):
            file=ROOT / ("index.html" if path=="/" else path[1:]); types={".html":"text/html; charset=utf-8",".js":"text/javascript; charset=utf-8",".css":"text/css; charset=utf-8"}; return self.send(200,file.read_bytes(),types.get(file.suffix,"text/plain"))
        if path=="/api/leads": self.send(200,rows)
        elif path=="/api/reps": self.send(200,REPRESENTATIVES)
        elif path=="/api/meta": self.send(200,{"stages":STAGES,"disclaimer":"Qualification score is a transparent demo heuristic, not a validated predictive model. Verify recommendations before acting."})
        elif path=="/api/analytics":
            total=len(rows); won=sum(x["stage"]=="Won" for x in rows); vals=[x for x in rows if x["stage"] not in ("Won","Lost")]
            stalled=[x for x in vals if x["stage"] in ("Proposal","Qualified") and (datetime.now().date()-datetime.fromisoformat(x["created"]).date()).days>=7]
            self.send(200,{"total":total,"qualified":sum(x["score"]>=50 for x in rows),"high":sum(x["priority"]=="High" for x in rows),"unassigned":sum(not x.get("owner") for x in vals),"pipeline":sum(int(x.get("value",0)) for x in vals),"won":won,"conversion":round(won/total*100) if total else 0,"stalled":[{"id":x["id"],"name":x["name"],"stage":x["stage"],"days":(datetime.now().date()-datetime.fromisoformat(x["created"]).date()).days} for x in stalled],"sources":{s:sum(x["source"]==s for x in rows) for s in sorted(set(x["source"] for x in rows))},"stages":{s:sum(x["stage"]==s for x in rows) for s in STAGES}})
        elif path=="/api/audit": self.send(200,[{"id":x["id"],"name":x["name"],"activity":x.get("activity",[])} for x in rows if x.get("activity")])
        else: self.send(404,{"error":"Not found"})
    def do_POST(self):
        rows=load(); path=self.path.split("?")[0]; data=self.body()
        if path=="/api/leads":
            if not data.get("name") or not data.get("email"): return self.send(400,{"error":"Organization and email are required."})
            key=data.get("email","").lower(); duplicate=next((x for x in rows if x.get("email","").lower()==key or (x["name"].lower()==data["name"].lower() and x["city"].lower()==data.get("city","").lower())),None)
            if duplicate: return self.send(409,{"error":"Possible duplicate found. Review the existing record before creating another.","duplicate":duplicate})
            x={"id":str(uuid.uuid4())[:8],"created":datetime.now().date().isoformat(),"stage":"New","owner":None,"activity":[],**data}; x["score"],x["reasons"],x["priority"]=score(x); audit(rows,x,"Lead captured from "+x.get("source","manual entry")); rows.insert(0,x); save(rows); return self.send(201,x)
        if path=="/api/import":
            reader=csv.DictReader(io.StringIO(data.get("csv",""))); added=skipped=invalid=0
            for raw in reader:
                x={"id":str(uuid.uuid4())[:8],"created":datetime.now().date().isoformat(),"stage":"New","owner":None,"activity":[],"type":"Hospital","specialty":"Diagnostics","city":"Bengaluru","product":"Diagnostics","source":"CSV import","intent":"Product inquiry","engagement":"New inquiry","value":0,"consent":False,**raw}
                if not x.get("name","").strip() or not x.get("email","").strip(): invalid+=1; continue
                if any(y.get("email","").lower()==x.get("email","").lower() for y in rows): skipped+=1; continue
                x["consent"]=str(x.get("consent",False)).lower() in ("true","yes","1"); x["value"]=int(float(x.get("value",0) or 0)); x["score"],x["reasons"],x["priority"]=score(x); audit(rows,x,"Lead imported from CSV"); rows.insert(0,x); added+=1
            save(rows); return self.send(200,{"added":added,"skipped":skipped,"invalid":invalid})
        if path.endswith("/assign"):
            lid=path.split("/")[3]; x=next((a for a in rows if a["id"]==lid),None)
            if not x:return self.send(404,{"error":"Lead not found"})
            target=data.get("owner") or recommend(x,rows)["name"]
            if not any(r["name"]==target for r in REPRESENTATIVES):return self.send(400,{"error":"Unknown representative"})
            x["owner"]=target; audit(rows,x,"Assigned to "+target); save(rows); return self.send(200,x)
        self.send(404,{"error":"Not found"})
    def do_PATCH(self):
        lid=self.path.strip("/").split("/")[-1]; rows=load(); x=next((a for a in rows if a["id"]==lid),None)
        if not x:return self.send(404,{"error":"Lead not found"})
        data=self.body(); old=dict(x); x.update({k:v for k,v in data.items() if k in ("stage","consent","owner","notes")}); x["score"],x["reasons"],x["priority"]=score(x)
        for k in data:
            if old.get(k)!=x.get(k): audit(rows,x,f"{k.title()} updated: {old.get(k)} → {x.get(k)}")
        save(rows); self.send(200,x)
    def do_PUT(self):
        self.do_PATCH()

    def do_GET_UNUSED(self): pass

    def handle_one_request(self):
        return super().handle_one_request()

    def _dispatch_wrapped(self, method): pass

# Enrichment endpoints are attached explicitly to keep the handler compact.
original_get=Handler.do_GET
def enriched_get(self):
    if self.path.startswith("/api/lead/"):
        rows=load(); x=next((a for a in rows if a["id"]==self.path.split("/")[-1]),None)
        if not x:return self.send(404,{"error":"Lead not found"})
        x["assignmentRecommendation"]=recommend(x,rows); x["nextAction"]=action(x); return self.send(200,x)
    return original_get(self)
Handler.do_GET=enriched_get

if __name__=="__main__":
    if os.getenv("REQUIRE_AUTH","false").lower()=="true" and not os.getenv("APP_PASSWORD"):
        raise SystemExit("APP_PASSWORD must be set when REQUIRE_AUTH=true")
    host=os.getenv("HOST","127.0.0.1"); port=int(os.getenv("PORT","8000"))
    print(f"PharmaLead AI running at http://{host}:{port}")
    ThreadingHTTPServer((host,port),Handler).serve_forever()
