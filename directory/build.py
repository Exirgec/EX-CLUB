"""Build the bilingual public directory with python3 directory/build.py OUTPUT.
The output contains only skill directories. It does not replace the domain root.
"""
from pathlib import Path
from html import escape
import json
import sys

base='https://github.com/Exirgec/EX-CLUB/blob/'
date='2026-12-18'
# product | purpose | purpose FA | reproducible source | run context | run context FA
rows="""Fish|Read approved web pages|خواندن صفحات مجاز وب|fish/test_service.py|Render staging deployment; local HTTP test with mock reader|استقرار آزمایشی روی Render و آزمون محلی HTTP با خوانشگر شبیه‌سازی‌شده
Mentor|Guide teams through digital adoption|مشاوره و آموزش تیم‌ها زیر نظر گک پانی|mentor/test_ui.cjs|EX CLUB sandbox, bilingual logic test|محیط آزمایشی اکس‌کلاب، آزمون منطق دوزبانه
CRM|Track follow-ups|پیگیری مشتریان|mentor/demo.py|EX Mentor local demo, synthetic customer|تمرین محلی EX Mentor با مشتری ساختگی
ERP|Check journal balance|کنترل تراز سند|mentor/demo.py|EX Mentor local demo, in-memory ledger|تمرین محلی EX Mentor با دفتر آزمایشی
Skills|Validate skill inputs|اعتبارسنجی ورودی مهارت‌ها|skills/test_catalog.py|EX Mentor and Phoenix local tests|آزمون محلی در EX Mentor و Phoenix
Health|Check worker readiness|بررسی آمادگی پردازشگر|skills/test_catalog.py|Phoenix local worker|پردازشگر محلی Phoenix
SHA256|Calculate a content digest|محاسبهٔ اثر انگشت محتوا|phoenix/worker.py|EX Mentor and Phoenix local worker|تمرین محلی EX Mentor و پردازشگر Phoenix
POS|Record sales and returns|ثبت فروش و مرجوعی|pos/test_store.py|Local retail sandbox|آزمون فروشگاهی محلی
Commerce|Calculate cross-border quotes|محاسبهٔ پیش‌فاکتور بین‌المللی|commerce/test_quote.py|Local sandbox with POS and ERP|آزمون محلی با POS و ERP
HRM|Manage staff records|مدیریت سوابق کارکنان|hrm/test_store.py|Local HR sandbox|محیط محلی منابع انسانی
RFP|Draft proposal responses|تهیهٔ پیش‌نویس پاسخ به درخواست پیشنهاد|ex_rfp/test_ex_rfp.py|Local draft only, no submission|آزمون محلی پیش‌نویس، بدون ارسال
Auto|Match and reserve vehicles|تطبیق و رزرو خودرو|modules/ex_auto/ex_auto.py|In-memory dealership test|آزمون محلی نمایندگی با دادهٔ ساختگی
Supply|Track stock movements|کنترل ورود و خروج موجودی|supply/test_store.py|Local inventory tests|آزمون محلی انبار
Operations|Record products and sales|ثبت کالا و فروش|business/test_operations.py|Local operations tests|آزمون محلی عملیات
M2M|Track tasks and dependencies|مدیریت وظایف و وابستگی‌ها|m2m/test_board.py|Local task board|تابلوی آزمایشی محلی
Box|Version records|نگهداری نسخه‌های سوابق|box/test_store.py|Local version store|مخزن محلی نسخه‌ها
Guard|Check permissions|کنترل مجوزها|guard/test_policy.py|Local policy tests|آزمون محلی دسترسی
Pilot|Check approvals before execution|کنترل تأییدها پیش از اجرا|pilot/test_gate.py|Local Phoenix and Box tests|آزمون محلی با Phoenix و Box
Phoenix|Queue and claim tasks|صف‌بندی و دریافت کارها|phoenix/test_engine.py|Local test queue|صف آزمایشی محلی
Flow|Sequence approved tasks|اجرای مرحله‌ای وظایف|flow/test_flow.py|Local Phoenix queue|صف محلی Phoenix
Recovery|Recover interrupted jobs|بازیابی کارهای نیمه‌تمام|runtime/test_recovery.py|Local worker restart tests|آزمون محلی شروع دوبارهٔ پردازشگر
Code|Apply a bounded file edit|ویرایش کنترل‌شدهٔ فایل|runtime/test_excode.py|Temporary local folder|پوشهٔ موقت محلی
Runtime|Supervise a worker|نظارت بر پردازشگر|runtime/test_service.py|Local simulated failure|شبیه‌سازی محلی خطا
Relay|Verify handoff records|اعتبارسنجی رسید تحویل کار|runtime/test_relay_verify.py|Local structural verification only|فقط آزمون محلی ساختار رسید
API|Check app access to a repository|بررسی دسترسی برنامه به مخزن|exapi/test_gec_gateway.py|Local mock GitHub API only|فقط شبیه‌سازی محلی رابط گیت‌هاب"""
refs={'pos':'feature/ex-pos-mvp','commerce':'feature/ex-commerce-mvp','hrm':'feature/ex-hrm-mvp','ex_rfp':'feature/ex-rfp-mvp','modules':'main','mentor':'candidate/ex-mentor','exapi':'candidate/gec-gateway-readiness'}
cards=[]
for row in rows.splitlines():
    key,en,fa,path,where,place=row.split('|')
    ref=refs.get(path.split('/')[0],'ex-phoenix')
    slug='ex'+key.lower()
    cards.append(dict(name='EX '+key,slug=slug,url='https://exir.fun/'+slug,en=en,fa=fa,where=where,place=place,source=base+ref+'/'+path,verified_uses=[],checked=date))
assert len({c['slug'] for c in cards})==len(cards)

def page(c):
    site=c['url'].replace('exir.fun','Exir.fun')
    uses=c['verified_uses']
    cases=''.join('<a href="'+escape(u['evidence'])+'">'+escape(u['project'])+'</a>' for u in uses) or 'هنوز تأیید نشده · Unverified'
    return f"""<article id="{c['slug']}"><header><b>{c['name']}</b><a dir="ltr" href="{c['url']}">{site[8:]}</a></header>
<h2>{c['fa']}</h2><div dir="ltr">{c['en']}</div>
<h3>محل اجرای آزمایشی · Test environment</h3>{c['place']}<div dir="ltr">{c['where']}</div>
<h3>استفاده در پروژهٔ واقعی · Verified project use</h3>{cases}
<footer><a href="{c['source']}">کد و آزمون در GitHub</a> · جهت منتورینگ با <a dir="ltr" href="https://exir.fun/exmentor">Exir.fun/exmentor</a> مرتبط شوید.</footer></article>"""

def html(content):
    return """<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EX CLUB | Skill directory</title>
<style>*{box-sizing:border-box}body{font:16px/1.8 system-ui;color:#231740;background:#f5f2fb;max-width:940px;margin:auto;padding:18px}b{font-size:23px}a{color:#5d299a;text-underline-offset:4px}header{direction:ltr;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px}article{border-radius:22px;background:white;padding:24px;margin-block:18px;border-top:4px solid #6838ab;break-inside:avoid}h2{font-size:19px;margin-bottom:0}h3{font-size:14px;color:#704398;margin-bottom:4px}div{color:#575069;font-size:14px;text-align:right}footer{border-top:1px solid #ddd;margin-top:18px;padding-top:14px;font-size:14px}nav a{display:inline-block;padding:5px 10px;background:white;margin:3px;border-radius:9px}article:target{border-color:#de7025}p{max-width:72ch}</style>
<header><b>EX CLUB</b>18 DEC 2026</header><h1>راهنمای مهارت‌ها و ابزارها</h1>
<p>نشانی‌ها برای انتشار در Exir.fun تعیین شده‌اند. فعال بودن مسیرهای دامنه تأیید نشده است. استفاده در امسیر، پانی کلاب یا EX Book فقط با سند اجرای همان پروژه درج می‌شود.</p>
<div dir="ltr">Planned addresses. Domain activation unverified. Test results do not establish production use.</div>"""+content+'</html>'

def build(root):
    listing=root/'exskills'
    listing.mkdir(exist_ok=True,parents=True)
    nav='<nav dir="ltr">'+''.join(f'<a href="#{c["slug"]}">{c["name"]}</a>' for c in cards)+'</nav>'
    for c in cards:
        if c['slug']=='exskills':
            continue
        route=root/c['slug']
        route.mkdir(exist_ok=True)
        back='<a href="../exskills/">فهرست مهارت‌ها</a>'
        if c['slug']=='exmentor':
            original=(Path(__file__).resolve().parents[1]/'mentor/index.html').read_text(encoding='utf8')
            summary=page(c).split(' · جهت منتورینگ')[0]+'</footer></article>'
            body=original.replace('</html>',summary+back+'</html>')
        else:
            body=html(page(c)+back)
        (route/'index.html').write_text(body,encoding='utf8')
    (listing/'index.html').write_text(html(nav+''.join(map(page,cards))),encoding='utf8')
    (listing/'catalog.json').write_text(json.dumps(cards,ensure_ascii=False,indent=2),encoding='utf8')
    lines=['# EX CLUB | Skill directory · راهنمای مهارت‌ها','',date+' · Proposed domain paths. Project use requires a public execution record. Local tests use synthetic data.','',
    'آدرس‌ها برای انتشار تعیین شده‌اند. اجرای عملیاتی در امسیر، پانی کلاب و EX Book هنوز تأیید نشده است.','',
    '| Skill · source | Address | Test environment · محل اجرا | Verified project · پروژه |','|---|---|---|---|']
    for c in cards:
        uses=', '.join(f"[{u['project']}]({u['evidence']})" for u in c['verified_uses']) or 'تأیید نشده'
        lines.append(f"| [{c['name']}]({c['source']}) | [{c['url'][8:]}]({c['url']}) | {c['place']} · {c['where']} | {uses} |")
    lines+=['','جهت منتورینگ با [Exir.fun/exmentor](https://exir.fun/exmentor) مرتبط شوید.','','Build locally with `python3 directory/build.py OUTPUT`. The EX Skills route doubles as the directory. Add a verified project with its public evidence URL only after review.']
    (Path(__file__).parent/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf8')

if __name__=='__main__':
    build(Path(sys.argv[1]))
