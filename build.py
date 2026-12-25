#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py - Jaipur PG & Hostel Finder static site generator.
Reads data.csv and writes a static site into dist/ (standard library only).

Expected data.csv columns (case-insensitive; aliases are accepted):
  slug, locality, locality_slug, pincode, service (or title/category/name),
  price_min, price_max, landmark, turnaround
Missing columns fall back to sensible defaults.

Usage:  python build.py
"""
import csv
import os
import json
import html
import datetime
import collections
import math

# ----------------------------------------------------------------------------
# LOCKED CONSTANTS
# ----------------------------------------------------------------------------
SITE_URL = "https://jaipur-pgfinder.cv"
SITE_NAME = "Jaipur PG & Hostel Finder – Verified Hostels, PG & Rooms Index"
CITY_NAME = "Jaipur"
STATE_NAME = "Rajasthan"
DEFAULT_PHONE = "919827060887"
DISPLAY_PHONE = "+91 9827060887"
VIP_COUPON = "VIP150JAIPUR"

DATA_FILE = "data.csv"
OUT_DIR = "dist"
URLS_PER_SITEMAP = 1000
RENT_RANGE_TEXT = "₹3,500 to ₹21,000 / month"

SISTER_PORTALS = [
    ("Kota PG Finder", "https://kota-pgfinder.pages.dev/"),
    ("Indore PG Finder", "https://indore-pgfinder.pages.dev/"),
    ("Lucknow PG Finder", "https://lucknow-pgfinder.pages.dev/"),
    ("Bhubaneswar PG Finder", "https://bbsr-pgfinder.netlify.app/"),
]

TODAY = datetime.date.today()
TODAY_ISO = TODAY.isoformat()
TODAY_HUMAN = TODAY.strftime("%d %B %Y")

e = html.escape


# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------
def slugify(s):
    out, prev = [], False
    for ch in str(s).lower():
        if ch.isalnum():
            out.append(ch)
            prev = False
        elif out and not prev:
            out.append("-")
            prev = True
    return "".join(out).strip("-")


def to_int(v, default=0):
    if v is None:
        return default
    digits = "".join(ch for ch in str(v).split(".")[0] if ch.isdigit())
    return int(digits) if digits else default


def pick(row, names, default=""):
    for n in names:
        v = row.get(n)
        if v is not None and str(v).strip() != "":
            return str(v).strip()
    return default


def inr(n):
    return "₹{:,}".format(int(n))


def jdump(obj):
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def write(path, content):
    full = os.path.join(OUT_DIR, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def wa(msg=""):
    base = "https://wa.me/" + DEFAULT_PHONE
    return base + ("?text=" + msg.replace(" ", "%20") if msg else "")


# ----------------------------------------------------------------------------
# LOAD DATA
# ----------------------------------------------------------------------------
def load_rows():
    if not os.path.exists(DATA_FILE):
        raise SystemExit("ERROR: %s not found next to build.py" % DATA_FILE)
    rows, used = [], set()
    with open(DATA_FILE, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for i, raw in enumerate(reader, 1):
            r = {(k or "").strip().lower().replace(" ", "_"): v for k, v in raw.items()}
            locality = pick(r, ["locality", "area", "neighbourhood", "neighborhood"], "Jaipur")
            service = pick(r, ["service", "category", "type", "title", "name"], "PG & Hostel")
            pin = pick(r, ["pincode", "pin", "pin_code", "zip"], "302001")
            pmin = to_int(pick(r, ["price_min", "min_price", "rent_min"]), 3500)
            pmax = to_int(pick(r, ["price_max", "max_price", "rent_max"]), 21000)
            if pmax < pmin:
                pmin, pmax = pmax, pmin
            if pmax == pmin:
                pmax = pmin + 1000
            slug = slugify(pick(r, ["slug", "url", "path"])) or slugify("%s-%s-%d" % (service, locality, i))
            base, n = slug, 2
            while slug in used:
                slug = "%s-%d" % (base, n)
                n += 1
            used.add(slug)
            rows.append({
                "slug": slug,
                "locality": locality,
                "lslug": slugify(pick(r, ["locality_slug", "area_slug"])) or slugify(locality),
                "pincode": pin,
                "service": service,
                "title": pick(r, ["h1", "page_title", "title"], "%s in %s, %s" % (service, locality, CITY_NAME)),
                "pmin": pmin,
                "pmax": pmax,
                "landmark": pick(r, ["landmark", "near", "nearby_landmark"], locality + " Main Road"),
                "turnaround": pick(r, ["turnaround", "response_time", "tat"], "Same day"),
            })
    return rows


# ----------------------------------------------------------------------------
# STATIC ASSETS (shared by all pages -> tiny HTML)
# ----------------------------------------------------------------------------
CSS = """
*{box-sizing:border-box}body{margin:0;font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1d2433;background:#f6f7fb}
a{color:#0b5fff;text-decoration:none}a:hover{text-decoration:underline}
.w{max-width:860px;margin:0 auto;padding:12px 14px 90px}
header.top{background:#0f1b3d;color:#fff;padding:10px 14px}header.top a{color:#fff;font-weight:700}
.bc{font-size:13px;color:#566;margin:8px 0}
h1{font-size:25px;line-height:1.25;margin:6px 0}h2{font-size:19px;margin:0 0 8px}
.card{background:#fff;border:1px solid #e3e6ee;border-radius:12px;padding:14px;margin:14px 0}
.badge{display:inline-block;background:#e6f7ec;color:#14683a;border-radius:20px;padding:3px 10px;font-size:13px;margin:2px 4px 2px 0}
.qa{border-left:4px solid #0b5fff;background:#eef4ff}
.btn{display:inline-block;border:0;border-radius:8px;padding:11px 16px;font-size:15px;font-weight:700;cursor:pointer;color:#fff;background:#0b5fff;text-align:center}
.btn.wa{background:#1fa855}.btn.call{background:#0f1b3d}.btn.alt{background:#fff;color:#0b5fff;border:1px solid #0b5fff}
.opt{display:inline-block;border:1px solid #c9d0e0;background:#fff;border-radius:20px;padding:7px 13px;margin:3px 4px 3px 0;cursor:pointer;font-size:14px}
.opt.on{background:#0b5fff;color:#fff;border-color:#0b5fff}
input[type=range]{width:100%}select,input[type=text]{width:100%;padding:10px;border:1px solid #c9d0e0;border-radius:8px;font-size:16px}
.tot{font-size:24px;font-weight:800;color:#14683a}
.sp{background:#fff4e5;border:2px dashed #ff8a00}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{border:1px solid #e3e6ee;padding:8px;text-align:left}th{background:#f0f2f8}
.coupon{display:none;background:#fffbe0;border:2px dashed #d4a300;padding:10px;border-radius:8px;margin-top:10px;font-weight:700}
ul.l{padding-left:18px;margin:6px 0}ul.g{list-style:none;padding:0;margin:0;columns:2;column-gap:14px}ul.g li{margin:4px 0;break-inside:avoid}
.sticky{position:fixed;left:0;right:0;bottom:0;display:flex;gap:8px;padding:8px;background:#fff;border-top:1px solid #dde;z-index:9}
.sticky a{flex:1;padding:12px;color:#fff;font-weight:700;text-align:center;border-radius:8px;text-decoration:none}
footer{font-size:13px;color:#667;text-align:center;padding:16px}
@media(min-width:700px){.sticky{display:none}.w{padding-bottom:30px}ul.g{columns:3}}
"""

SPONSORS_JS = """/* Area-exclusive sponsor overrides - no rebuild needed.
   Key = locality slug (the folder name of the locality hub), e.g. "malviya-nagar".
   Example:
   "malviya-nagar": {"name": "Sharma Boys PG", "phone": "919XXXXXXXXX", "note": "AC rooms, mess, WiFi"}
*/
window.SPONSORS = {
};
"""

APP_JS = """(function(){
var P=document.getElementById('pg');
var PHONE=(P&&P.dataset.phone)||'919827060887',COUPON='VIP150JAIPUR',LOC=P?P.dataset.locality:'Jaipur';
var unlocked=false;try{unlocked=localStorage.getItem('vip_jaipur')==='1'}catch(x){}
function $(i){return document.getElementById(i)}
function inr(n){return '\\u20B9'+Math.round(n).toLocaleString('en-IN')}
function link(msg,phone){
 if(unlocked)msg+='\\nCoupon: '+COUPON+' (Zero Brokerage + \\u20B9500 First-Month Discount)';
 return 'https://wa.me/'+(phone||PHONE)+'?text='+encodeURIComponent(msg)}
var d=$('upd');if(d){var n=new Date(),m=['January','February','March','April','May','June','July','August','September','October','November','December'];
 d.textContent='Updated: '+('0'+n.getDate()).slice(-2)+' '+m[n.getMonth()]+' '+n.getFullYear()}
/* home search */
var q=$('q');if(q){q.addEventListener('input',function(){var v=q.value.toLowerCase().trim();
 document.querySelectorAll('[data-s]').forEach(function(li){li.style.display=li.dataset.s.indexOf(v)>-1?'':'none'})})}
if(!P)return;
/* sponsor */
var S=(window.SPONSORS||{})[P.dataset.lslug],sp=$('sponsor'),spPhone=PHONE;
if(S&&sp){spPhone=S.phone||PHONE;sp.innerHTML='<h2>\\u2B50 Featured Owner in '+LOC+'</h2><p><b>'+S.name+'</b>'+(S.note?' \\u2013 '+S.note:'')+'</p><a class="btn wa" id="spbtn" href="#">WhatsApp '+S.name+'</a>';
 $('spbtn').onclick=function(e){e.preventDefault();location.href=link('Hi '+S.name+', I found you on Jaipur PG Finder ('+LOC+'). Please share room details & rent.',spPhone)}}
else if($('spclaim')){$('spclaim').onclick=function(e){e.preventDefault();location.href=link('Namaste! Mujhe '+LOC+' (Jaipur) ke liye Area-Exclusive Sponsor spot claim karna hai. 200 pages monopoly ki details bhejiye.')}}
/* calculator */
var mn=+P.dataset.min,mx=+P.dataset.max,rent=$('rent'),share=$('share'),food=$('food');
if(rent){var mult={Single:1,Double:.75,Triple:.6};
 function calc(){var base=+rent.value,sh=share.value,r=Math.round(base*mult[sh]/50)*50,f=food.checked?3000:0,dep=r;
  $('rv').textContent=inr(base);$('rr').textContent=inr(r);$('rf').textContent=inr(f);$('rd').textContent=inr(dep);
  var t=r+f+dep;$('tot').textContent=inr(t);
  var msg='Hi, I want a PG in '+LOC+', Jaipur.\\nSharing: '+sh+'\\nMonthly rent: '+inr(r)+'\\nFood/Mess: '+(food.checked?'Yes':'No')+'\\nSecurity deposit: '+inr(dep)+'\\nTotal first-month move-in: '+inr(t)+'\\nPlease confirm availability.';
  $('qbtn').href=link(msg)}
 rent.min=mn;rent.max=mx;rent.step=100;rent.value=Math.round((mn+mx)/2/100)*100;
 ['input','change'].forEach(function(ev){rent.addEventListener(ev,calc);share.addEventListener(ev,calc);food.addEventListener(ev,calc)});calc()}
/* lead builder */
var cat='',when='';
function lead(){var b=$('lbtn');if(!cat||!when){b.href='#';b.style.opacity='.5';return}
 b.style.opacity='1';b.href=link('Hi, I need a '+cat+' in '+LOC+', Jaipur. Move-in: '+when+'. Please share verified options & rent.')}
document.querySelectorAll('#cats .opt').forEach(function(o){o.onclick=function(){document.querySelectorAll('#cats .opt').forEach(function(x){x.classList.remove('on')});o.classList.add('on');cat=o.dataset.v;lead()}});
document.querySelectorAll('#whens .opt').forEach(function(o){o.onclick=function(){document.querySelectorAll('#whens .opt').forEach(function(x){x.classList.remove('on')});o.classList.add('on');when=o.dataset.v;lead()}});
if($('lbtn'))$('lbtn').onclick=function(e){if(!cat||!when){e.preventDefault();alert('Please select category and move-in time')}};
lead();
/* coupon */
var c=$('coupon');function showC(){c.style.display='block';c.innerHTML='\\uD83C\\uDF89 Unlocked: <span style="font-size:18px">'+COUPON+'</span><br><small>Zero Brokerage + \\u20B9500 First-Month Discount \\u2013 auto-attached to your WhatsApp enquiry.</small>';if($('qbtn'))calc&&calc();lead()}
if(unlocked&&c)showC();
if($('share')&&$('sharebtn')){}
var sb=$('shbtn');if(sb)sb.onclick=function(){
 var txt='Jaipur PG & Hostel rent guide for '+LOC+' (verified, zero brokerage): '+location.href;
 window.open('https://wa.me/?text='+encodeURIComponent(txt),'_blank');
 sb.disabled=true;sb.textContent='Unlocking...';
 setTimeout(function(){unlocked=true;try{localStorage.setItem('vip_jaipur','1')}catch(x){}sb.style.display='none';showC();
  if(typeof calc==='function')calc()},2500)};
})();
"""


# ----------------------------------------------------------------------------
# PAGE SHELL
# ----------------------------------------------------------------------------
def shell(title, desc, canonical, body, schema="", og_type="website", pg_attrs=""):
    return (
        '<!DOCTYPE html><html lang="en-IN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>%s</title>"
        '<meta name="description" content="%s">'
        '<meta name="robots" content="index,follow,max-snippet:-1">'
        '<link rel="canonical" href="%s" />'
        '<meta property="og:type" content="%s"><meta property="og:title" content="%s">'
        '<meta property="og:description" content="%s"><meta property="og:url" content="%s">'
        '<meta property="og:site_name" content="%s"><meta property="og:locale" content="en_IN">'
        '<meta name="twitter:card" content="summary">'
        '<link rel="stylesheet" href="/assets/style.css">%s</head><body>'
        '<header class="top"><a href="/">🏠 Jaipur PG Finder</a> &nbsp;|&nbsp; <a href="tel:+%s">📞 %s</a></header>'
        '<div class="w" %s>%s</div>'
        '<footer>© %d %s · %s, %s · Call <a href="tel:+%s">%s</a></footer>'
        '<div class="sticky"><a href="tel:+%s" style="background:#0f1b3d">📞 Call Now</a>'
        '<a href="https://wa.me/%s" style="background:#1fa855">💬 WhatsApp</a></div>'
        '<script src="/assets/sponsors.js"></script><script src="/assets/app.js" defer></script>'
        "</body></html>"
    ) % (
        e(title), e(desc), canonical, og_type, e(title), e(desc), canonical, e(SITE_NAME), schema,
        DEFAULT_PHONE, DISPLAY_PHONE, pg_attrs, body,
        TODAY.year, e(SITE_NAME), CITY_NAME, STATE_NAME, DEFAULT_PHONE, DISPLAY_PHONE,
        DEFAULT_PHONE, DEFAULT_PHONE,
    )


# ----------------------------------------------------------------------------
# LANDING PAGE
# ----------------------------------------------------------------------------
def landing_page(r, same_links, near_links):
    url = "%s/%s/" % (SITE_URL, r["slug"])
    price = "%s – %s / month" % (inr(r["pmin"]), inr(r["pmax"]))
    title = "%s | %s–%s | %s" % (r["title"], inr(r["pmin"]), inr(r["pmax"]), CITY_NAME)
    desc = ("%s near %s, %s %s. Rent %s. Zero brokerage direct owner contacts, verified listings. Call %s."
            % (r["service"], r["landmark"], CITY_NAME, r["pincode"], price, DISPLAY_PHONE))

    faqs = [
        ("What is the rent for %s in %s, Jaipur?" % (r["service"], r["locality"]),
         "Rent for %s in %s ranges from %s to %s per month depending on sharing type, AC and food." % (r["service"], r["locality"], inr(r["pmin"]), inr(r["pmax"]))),
        ("Is there any brokerage?", "No. We connect you directly with owners - zero brokerage."),
        ("What is the PIN code of %s?" % r["locality"], "The PIN code is %s, near %s, %s." % (r["pincode"], r["landmark"], CITY_NAME)),
        ("How fast will I get options?", "Typical turnaround: %s. Call or WhatsApp %s." % (r["turnaround"], DISPLAY_PHONE)),
    ]
    schema = '<script type="application/ld+json">%s</script><script type="application/ld+json">%s</script>' % (
        jdump({
            "@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs],
        }),
        jdump({
            "@context": "https://schema.org", "@type": "LocalBusiness",
            "name": "%s – %s" % (r["service"], r["locality"]), "url": url,
            "telephone": "+" + DEFAULT_PHONE, "priceRange": "%s-%s" % (inr(r["pmin"]), inr(r["pmax"])),
            "description": desc,
            "address": {"@type": "PostalAddress", "addressLocality": r["locality"], "addressRegion": STATE_NAME,
                        "postalCode": r["pincode"], "addressCountry": "IN"},
        }),
    )

    same = "".join('<li><a href="/%s/">%s</a></li>' % (s, e(t)) for s, t in same_links)
    near = "".join('<li><a href="/%s/">%s</a></li>' % (s, e(t)) for s, t in near_links)
    faq_html = "".join("<p><b>%s</b><br>%s</p>" % (e(q), e(a)) for q, a in faqs)

    body = f"""
<nav class="bc"><a href="/">Home</a> › <a href="/{r['lslug']}/">{e(r['locality'])}</a> › {e(r['service'])}</nav>
<h1>{e(r['title'])}</h1>
<span class="badge" id="upd">Updated: {TODAY_HUMAN}</span><span class="badge">✔ Verified Listings</span><span class="badge">Zero Brokerage</span>

<div class="card qa"><h2>Quick Answer</h2>
<p><b>{e(r['service'])} in {e(r['locality'])}, Jaipur</b> costs <b>{price}</b>. Landmark: <b>{e(r['landmark'])}</b> · PIN: <a href="/pincode-{e(r['pincode'])}/"><b>{e(r['pincode'])}</b></a> · Response: <b>{e(r['turnaround'])}</b>.
Direct owner contacts – <b>zero brokerage</b>.</p>
<a class="btn call" href="tel:+{DEFAULT_PHONE}">📞 Call {DISPLAY_PHONE}</a>
<a class="btn wa" href="https://wa.me/{DEFAULT_PHONE}">💬 WhatsApp</a></div>

<div class="card"><h2>Live PG Rent &amp; Deposit Calculator</h2>
<label>Monthly Rent (base): <b id="rv"></b></label>
<input type="range" id="rent" aria-label="Monthly rent">
<label>Sharing Type</label>
<select id="share"><option>Single</option><option selected>Double</option><option>Triple</option></select>
<p><label><input type="checkbox" id="food"> Include Food / Mess (+₹3,000)</label></p>
<table><tr><td>Rent</td><td id="rr"></td></tr><tr><td>Food / Mess</td><td id="rf"></td></tr><tr><td>Security Deposit (1 month)</td><td id="rd"></td></tr></table>
<p>Total first-month move-in cost: <span class="tot" id="tot"></span></p>
<a class="btn wa" id="qbtn" href="#">Send Calculated Rent Quote on WhatsApp</a></div>

<div class="card"><h2>Get Options in 2 Steps</h2>
<p><b>Step 1:</b> Category</p><div id="cats">
<span class="opt" data-v="Boys PG">Boys PG</span><span class="opt" data-v="Girls Hostel">Girls Hostel</span><span class="opt" data-v="Co-Living">Co-Living</span><span class="opt" data-v="1RK Flat">1RK Flat</span></div>
<p><b>Step 2:</b> Move-in Time</p><div id="whens">
<span class="opt" data-v="Immediate">Immediate</span><span class="opt" data-v="This Week">This Week</span><span class="opt" data-v="Next Month">Next Month</span></div>
<p><a class="btn wa" id="lbtn" href="#">Send on WhatsApp</a></p></div>

<div class="card sp" id="sponsor"><h2>⚠ Hostel / PG Owner?</h2>
<p><b>ONLY 1 EXCLUSIVE SPOT LEFT FOR {e(r['locality'])}</b> — 200 pages monopoly, direct student &amp; IT leads on WhatsApp, zero commission. Apni PG ko {e(r['locality'])} ke har page par top par dikhaiye.</p>
<a class="btn wa" id="spclaim" href="https://wa.me/{DEFAULT_PHONE}">Claim {e(r['locality'])} Spot</a></div>

<div class="card"><h2>Direct Owner vs. Broker</h2>
<table><tr><th></th><th>Direct Owner (Us)</th><th>Broker</th></tr>
<tr><td>Brokerage</td><td>₹0</td><td>Up to 1 month rent</td></tr>
<tr><td>Mess food hygiene</td><td>Check kitchen yourself</td><td>Rarely shown</td></tr>
<tr><td>Owner verification</td><td>Direct, ID checked</td><td>Unclear</td></tr></table>
<h2 style="margin-top:12px">3-Point Safety Checklist</h2>
<ul class="l"><li>Police Verification &amp; ID of owner/manager</li><li>Written Mess &amp; Refund Policy</li><li>Physical / Video Room Inspection before paying</li></ul></div>

<div class="card"><h2>🎁 Unlock {VIP_COUPON}</h2>
<p>Share this Jaipur PG rate guide in your WhatsApp groups to unlock <b>Zero Brokerage + ₹500 First-Month Discount</b>.</p>
<button class="btn" id="shbtn">Share on WhatsApp Groups &amp; Unlock</button>
<div class="coupon" id="coupon"></div></div>

<div class="card"><h2>FAQ</h2>{faq_html}</div>

<div class="card"><h2>More Hostels &amp; PGs in and around {e(r['locality'])}</h2>
<ul class="l">{same}</ul><ul class="l">{near}</ul>
<p><a href="/{r['lslug']}/">All {e(r['locality'])} listings</a> · <a href="/pincode-{e(r['pincode'])}/">PIN {e(r['pincode'])}</a> · <a href="/">Jaipur home</a></p></div>
"""
    attrs = ('id="pg" data-locality="%s" data-lslug="%s" data-slug="%s" data-min="%d" data-max="%d" data-phone="%s"'
             % (e(r["locality"]), r["lslug"], r["slug"], r["pmin"], r["pmax"], DEFAULT_PHONE))
    return shell(title, desc, url, body, schema, "article", attrs)


# ----------------------------------------------------------------------------
# HUB PAGES
# ----------------------------------------------------------------------------
def list_html(rows):
    return '<ul class="g">%s</ul>' % "".join(
        '<li><a href="/%s/">%s</a> <small>%s–%s</small></li>' % (r["slug"], e(r["title"]), inr(r["pmin"]), inr(r["pmax"]))
        for r in rows)


def hub_page(kind, name, slug_path, rows):
    url = "%s/%s/" % (SITE_URL, slug_path)
    lo, hi = min(r["pmin"] for r in rows), max(r["pmax"] for r in rows)
    if kind == "locality":
        h1 = "PG, Hostels & Rooms in %s, %s" % (name, CITY_NAME)
        crumb = '<a href="/">Home</a> › %s' % e(name)
        pins = sorted({r["pincode"] for r in rows})
        extra = "<p>PIN codes: %s</p>" % " ".join('<a href="/pincode-%s/">%s</a>' % (p, p) for p in pins)
    else:
        h1 = "PG & Hostels in PIN %s, %s" % (name, CITY_NAME)
        crumb = '<a href="/">Home</a> › PIN %s' % e(name)
        locs = sorted({(r["locality"], r["lslug"]) for r in rows})
        extra = "<p>Localities: %s</p>" % " ".join('<a href="/%s/">%s</a>' % (s, e(l)) for l, s in locs)
    desc = "%d verified PG, hostel & room listings in %s, %s. Rent %s–%s/month. Zero brokerage. Call %s." % (
        len(rows), name, CITY_NAME, inr(lo), inr(hi), DISPLAY_PHONE)
    schema = '<script type="application/ld+json">%s</script>' % jdump({
        "@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "url": url,
        "description": desc,
    })
    body = f"""
<nav class="bc">{crumb}</nav><h1>{e(h1)}</h1>
<span class="badge" id="upd">Updated: {TODAY_HUMAN}</span><span class="badge">{len(rows)} listings</span><span class="badge">{inr(lo)}–{inr(hi)}/mo</span>
<div class="card qa"><p>Browse {len(rows)} direct-owner PG, hostel &amp; room pages in <b>{e(name)}</b>. Zero brokerage.</p>{extra}
<a class="btn call" href="tel:+{DEFAULT_PHONE}">📞 Call</a> <a class="btn wa" href="https://wa.me/{DEFAULT_PHONE}">💬 WhatsApp</a></div>
<div class="card"><h2>All Listings</h2>{list_html(rows)}</div>"""
    return shell(h1 + " | " + CITY_NAME + " PG Finder", desc, url, body, schema)


def home_page(localities, pincodes, total):
    url = SITE_URL + "/"
    desc = "Find verified PG, hostels & rooms in Jaipur, Rajasthan. Rent %s. Zero brokerage, direct owners. Call %s." % (
        RENT_RANGE_TEXT, DISPLAY_PHONE)
    schema = '<script type="application/ld+json">%s</script>' % jdump({
        "@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": url,
        "potentialAction": {"@type": "SearchAction", "target": SITE_URL + "/?q={q}", "query-input": "required name=q"},
    })
    loc_li = "".join('<li data-s="%s"><a href="/%s/">%s</a> <small>(%d)</small></li>' % (
        e((n + " " + s).lower()), s, e(n), len(rs)) for s, n, rs in localities)
    pin_li = "".join('<li data-s="pincode %s"><a href="/pincode-%s/">PIN %s</a> <small>(%d)</small></li>' % (
        p, p, p, len(rs)) for p, rs in pincodes)
    cats = ["Boys PG", "Girls Hostel", "Co-Living", "1RK Flat", "Student Hostel", "Working Professional PG"]
    cat_html = "".join('<span class="badge">%s</span>' % c for c in cats)
    sis = "".join('<li><a href="%s" rel="noopener">%s</a></li>' % (u, n) for n, u in SISTER_PORTALS)
    body = f"""
<h1>{e(SITE_NAME)}</h1>
<span class="badge" id="upd">Updated: {TODAY_HUMAN}</span><span class="badge">✔ Verified</span><span class="badge">{total:,} listings</span>
<div class="card qa"><h2>Jaipur PG Rent: {RENT_RANGE_TEXT}</h2>
<p>Zero-brokerage PGs, hostels &amp; rooms across {len(localities)} Jaipur localities and {len(pincodes)} PIN codes.</p>
<input type="text" id="q" placeholder="Search locality, PIN or service (e.g. Malviya Nagar)" aria-label="Search">
<p><a class="btn call" href="tel:+{DEFAULT_PHONE}">📞 Call {DISPLAY_PHONE}</a> <a class="btn wa" href="https://wa.me/{DEFAULT_PHONE}">💬 WhatsApp</a></p></div>
<div class="card"><h2>Top PG Categories</h2>{cat_html}</div>
<div class="card"><h2>{len(localities)} Locality Hubs</h2><ul class="g" id="loc-list">{loc_li}</ul></div>
<div class="card"><h2>{len(pincodes)} PIN Code Hubs</h2><ul class="g">{pin_li}</ul></div>
<div class="card"><h2>Our Sister Portals</h2><ul class="l">{sis}</ul></div>"""
    return shell(SITE_NAME, desc, url, body, schema)


# ----------------------------------------------------------------------------
# SITEMAPS
# ----------------------------------------------------------------------------
def build_sitemaps(urls):
    chunks = [urls[i:i + URLS_PER_SITEMAP] for i in range(0, len(urls), URLS_PER_SITEMAP)]
    for i, chunk in enumerate(chunks, 1):
        items = "".join("<url><loc>%s</loc><lastmod>%s</lastmod></url>" % (u, TODAY_ISO) for u in chunk)
        write("sitemap-%d.xml" % i,
              '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % items)
    idx = "".join("<sitemap><loc>%s/sitemap-%d.xml</loc><lastmod>%s</lastmod></sitemap>" % (SITE_URL, i, TODAY_ISO)
                  for i in range(1, len(chunks) + 1))
    write("sitemap.xml",
          '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</sitemapindex>\n' % idx)
    write("robots.txt", "User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n" % SITE_URL)
    return len(chunks)


# ----------------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------------
def main():
    rows = load_rows()
    if not rows:
        raise SystemExit("ERROR: data.csv has no rows")

    by_loc = collections.OrderedDict()
    by_pin = collections.defaultdict(list)
    names = {}
    for r in rows:
        by_loc.setdefault(r["lslug"], []).append(r)
        names[r["lslug"]] = r["locality"]
        by_pin[r["pincode"]].append(r)
    loc_order = sorted(by_loc.keys())
    pin_order = sorted(by_pin.keys())

    # reserved path guard
    clash = set(loc_order) & {r["slug"] for r in rows}
    if clash:
        print("WARNING: slug collides with locality hub folder:", sorted(clash)[:5])

    # assets
    write("assets/style.css", CSS.strip())
    write("assets/app.js", APP_JS)
    write("assets/sponsors.js", SPONSORS_JS)

    # landing pages
    nl = len(loc_order)
    for li, ls in enumerate(loc_order):
        rs = by_loc[ls]
        n = len(rs)
        nearby_ls = []
        for off in (1, -1, 2, -2):
            cand = loc_order[(li + off) % nl]
            if cand != ls and cand not in nearby_ls:
                nearby_ls.append(cand)
        for i, r in enumerate(rs):
            same = [(rs[(i + k) % n]["slug"], rs[(i + k) % n]["title"]) for k in range(1, min(5, n))]
            near = []
            for cand in nearby_ls[:4]:
                cr = by_loc[cand][i % len(by_loc[cand])]
                near.append((cr["slug"], cr["title"]))
            write("%s/index.html" % r["slug"], landing_page(r, same, near))

    # locality hubs
    for ls in loc_order:
        write("%s/index.html" % ls, hub_page("locality", names[ls], ls, by_loc[ls]))
    # pincode hubs
    for p in pin_order:
        write("pincode-%s/index.html" % p, hub_page("pincode", p, "pincode-" + p, by_pin[p]))
    # home
    write("index.html", home_page([(s, names[s], by_loc[s]) for s in loc_order],
                                  [(p, by_pin[p]) for p in pin_order], len(rows)))
    write("404.html", shell("Page not found | " + SITE_NAME, "Page not found.", SITE_URL + "/",
                            '<h1>Page not found</h1><p><a href="/">Go to Jaipur PG Finder home</a></p>'))
    write("_headers", "/assets/*\n  Cache-Control: public, max-age=86400\n")

    # sitemaps
    urls = [SITE_URL + "/"]
    urls += ["%s/%s/" % (SITE_URL, s) for s in loc_order]
    urls += ["%s/pincode-%s/" % (SITE_URL, p) for p in pin_order]
    urls += ["%s/%s/" % (SITE_URL, r["slug"]) for r in rows]
    nmaps = build_sitemaps(urls)

    print("Built %d landing pages, %d locality hubs, %d pincode hubs." % (len(rows), len(loc_order), len(pin_order)))
    print("Sitemap URLs: %d across %d files (+ sitemap.xml, robots.txt)." % (len(urls), nmaps))
    if len(loc_order) != 50 or len(pin_order) != 25 or len(rows) != 10000:
        print("NOTE: expected 50 localities / 25 pincodes / 10,000 rows; check data.csv if this is unintended.")


if __name__ == "__main__":
    main()


# JAIPUR_CV_DOMAIN_AND_GSC_POSTBUILD_FIX
from pathlib import Path as _JPath
import re as _JRe

_jroot = _JPath("dist")
_jold = "https://jaipur-pgfinder.pages.dev"
_jnew = "https://jaipur-pgfinder.cv"
_jtoken = "4s3kMN41DOLYrZWj2sVyN6x-l1fv-3-c3dUeWv0AprI"
_jtag = f'<meta name="google-site-verification" content="{_jtoken}" />'
_jhtml = 0
_jxml = 0

if _jroot.exists():
    for _jf in _jroot.rglob("*"):
        if not _jf.is_file() or _jf.suffix.lower() not in (".html", ".xml", ".txt"):
            continue
        _js = _jf.read_text(encoding="utf-8", errors="replace")
        _js = _js.replace(_jold, _jnew)
        if _jf.suffix.lower() == ".html":
            if _JRe.search(r'<meta\\s+name=["\\']google-site-verification["\\']', _js, _JRe.I):
                _js = _JRe.sub(r'<meta\\s+name=["\\']google-site-verification["\\'][^>]*>', _jtag, _js, count=1, flags=_JRe.I)
            else:
                _js = _JRe.sub(r'(<head\\b[^>]*>)', lambda m: m.group(1)+_jtag, _js, count=1, flags=_JRe.I)
            _jhtml += 1
        elif _jf.suffix.lower() == ".xml":
            _jxml += 1
        _jf.write_text(_js, encoding="utf-8")

    print("Jaipur custom-domain/GSC post-build fix:", _jhtml, "HTML files;", _jxml, "XML files")
