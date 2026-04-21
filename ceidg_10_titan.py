import os
import requests,time,re
BASE_URL="https://dane.biznes.gov.pl/api/ceidg/v3/firmy"
API_TOKEN= os getenv("eyJraWQiOiJjZWlkZyIsImFsZyI6IkhTNTEyIn0.eyJnaXZlbl9uYW1lIjoiV29qY2llY2giLCJwZXNlbCI6IjkwMDYyMTEzNTEwIiwiaWF0IjoxNzc2MDAwOTk4LCJmYW1pbHlfbmFtZSI6IkRlcmVuZGEiLCJjbGllbnRfaWQiOiJVU0VSLTkwMDYyMTEzNTEwLVdPSkNJRUNILURFUkVOREEifQ.1n23YSNHp7hJXbtIrwqK_lBo_heT8zYCjeezg5awoaGWFCFO9F9xFrYT3_JYvEkhQnT9-0ePrIbiw-HwscQe2w")
MAKE_WEBHOOK= os getenv("https://hook.eu1.make.com/oqx9qurrd2wgu3kx8f5rixg001du0c59")
HEADERS={"Authorization":f"Bearer {API_TOKEN}","Accept":"application/json","User-Agent":"CEIDG-10-TITAN"}
PAGE_SIZE=25
TIMEOUT=20
DELAY=0.5
MAX_PAGES=20
USED=set()
BRANZE=["hydraulik","elektryk","mechanik","warsztat","fryzjer","kosmet","sprząt","restaur","hotel","dentyst","weterynarz","dekarz","brukarz","stolarz","edukacyjne","transport","budowlane"]
WOJ=["dolnośląskie","kujawsko-pomorskie","lubelskie","lubuskie","łódzkie","małopolskie","mazowieckie","opolskie","podkarpackie","podlaskie","pomorskie","śląskie","świętokrzyskie","warmińsko-mazurskie","wielkopolskie","zachodniopomorskie"]
EMAIL_RE=r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
PHONE_RE=r"(?:\+48)?\s?\d{3}[ -]?\d{3}[ -]?\d{3}"

def get(url,params=None):
    try:return requests.get(url,headers=HEADERS,params=params,timeout=TIMEOUT)
    except:return None

def post(payload):
    try: requests.post(MAKE_WEBHOOK,json=payload,timeout=10)
    except: pass

def rows(data):
    if isinstance(data,dict) and isinstance(data.get("firmy"),list): return data["firmy"]
    return []

def search(woj,branza,page):
    variants=[
      {"wojewodztwo":woj.upper(),"query":branza,"page":page,"limit":PAGE_SIZE},
      {"wojewodztwo":woj.upper(),"fraza":branza,"page":page,"limit":PAGE_SIZE},
      {"page":page,"limit":PAGE_SIZE}
    ]
    for p in variants:
        r=get(BASE_URL,p)
        if not r or r.status_code!=200: continue
        try:j=r.json()
        except: continue
        rr=rows(j)
        if rr:return rr
    return []

def detail(url):
    r=get(url)
    if not r or r.status_code!=200:return {}
    try:return r.json()
    except:return {}

def contact(obj):
    txt=str(obj)
    em=re.findall(EMAIL_RE,txt)
    ph=re.findall(PHONE_RE,txt)
    return (em[0] if em else "", ph[0] if ph else "")

def score(status,email,phone):
    s=50
    if str(status).upper()=="AKTYWNY": s+=25
    if email: s+=15
    if phone: s+=10
    return min(s,100)

def run():
    total=0
    print("START CEIDG 10 TITAN")
    for woj in WOJ:
        woj_total=0
        print("\n====================")
        print("WOJEWODZTWO:",woj)
        print("====================")
        for branza in BRANZE:
            bran_total=0
            print("BRANZA:",branza)
            for page in range(1,MAX_PAGES+1):
                data=search(woj,branza,page)
                print("page",page,"rows",len(data))
                if not data:
                    if page>2: break
                    continue
                for row in data:
                    owner=row.get("wlasciciel",{})
                    addr=row.get("adresDzialalnosci",{})
                    nip=owner.get("nip","")
                    if not nip or nip in USED: continue
                    name=row.get("nazwa","")
                    status=row.get("status","")
                    row_woj=addr.get("wojewodztwo","").lower()
                    if woj not in row_woj:
                        continue
                    USED.add(nip)
                    det=detail(row.get("link","")) if row.get("link","") else {}
                    email,phone=contact(det)
                    payload={
                      "nip":nip,
                      "regon":owner.get("regon",""),
                      "name":name,
                      "industry":branza,
                      "voivodeship":woj,
                      "city":addr.get("miasto",""),
                      "street":addr.get("ulica",""),
                      "building":addr.get("budynek",""),
                      "postcode":addr.get("kod",""),
                      "status":status,
                      "score":score(status,email,phone),
                      "email":email,
                      "phone":phone,
                      "start_date":row.get("dataRozpoczecia",""),
                      "sheet_name":woj,
                      "source":"CEIDG"
                    }
                    post(payload)
                    total+=1
                    woj_total+=1
                    bran_total+=1
                time.sleep(DELAY)
            print("LEADS BRANZA:",bran_total)
        print("LEADS WOJEWODZTWO:",woj_total)
    print("\nTOTAL LEADS:",total)

if __name__=="__main__": run()
