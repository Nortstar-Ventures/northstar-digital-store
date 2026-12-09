#!/usr/bin/env python3
"""Northstar Digital Store: static storefront generator (separate project, deploys to Vercel with no build step).

  python3 build_site.py                  -> dist/     (clean URLs, for Vercel)
  python3 build_site.py --preview        -> preview/  (relative file links, for local / artifact preview)

All product data comes from ../catalogue/catalogue.json. Purchase buttons appear ONLY for verified marketplace URLs.
"""
import html
import json
import os
import shutil
import sys
import tempfile
from urllib.parse import urlencode, urlsplit, urlunsplit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE_URL = os.environ.get('STORE_BASE_URL', 'https://www.northsr.com')  # set to your real domain
MAIN_SITE = 'https://northstar-ventures-six.vercel.app/'
ETSY_SHOP = 'https://www.etsy.com/shop/WrappedWithLoveBG'
# Legal operator shown on the privacy notice. Confirmed facts only: no company is registered (see platform docs/PROJECT_STATUS.md).
# Founder to confirm the exact legal form (private individual / sole trader) before merging.
OPERATOR_NAME = 'Daniel Parushev'
OPERATOR_PLACE = 'Sofia, Bulgaria'
PREVIEW = '--preview' in sys.argv
OUT = os.path.join(HERE, 'preview' if PREVIEW else 'dist')
e = html.escape

cat = json.load(open(os.path.join(ROOT, 'catalogue', 'catalogue.json')))
PRODUCTS = cat['products']
COLL = cat['collections']
S1 = cat['extraProducts'][0]
BYID = {p['id']: p for p in PRODUCTS}


def link(path, depth):
    """path like '/', '/christmas', '/product/x', '/styles.css'."""
    if not PREVIEW:
        return path
    rel = '../' * depth
    if path == '/':
        return rel + 'index.html'
    p = path.lstrip('/')
    if '.' in os.path.basename(p):
        return rel + p
    return rel + p + '/index.html'


def img_path(p):
    if p['id'] == 'S1':
        return '/images/S1-christmas-gift-sticker-pack/01-cover.jpg'
    if p['status'] == 'coming-soon':
        return f'/images/covers/{p["id"]}.jpg'
    return f'/images/{p["id"]}-{p["slug"]}/01-cover.jpg'


def gallery(p):
    if p['id'] == 'S1':
        return [f'/images/S1-christmas-gift-sticker-pack/{n}' for n in ('02-whats-inside.jpg', '03-gift-tags.jpg', '04-how-to-use.jpg')]
    if p['status'] == 'coming-soon':
        return []
    return [f'/images/{p["id"]}-{p["slug"]}/{n}' for n in ('02-inside.jpg', '03-detail.jpg', '00-square-thumbnail.jpg')]


# Display only. Checkout prices are set on Etsy/Gumroad and are not changed here.
# S1 is priced in EUR on the marketplaces; the store shows a rounded USD estimate.
EUR_TO_USD_APPROX = 1.10  # rounded estimate for display, review periodically


def price(p):
    if p.get('priceUSD'):
        return f'${p["priceUSD"]:.2f}'
    return f'about ${round(p["priceEUR"] * EUR_TO_USD_APPROX):d}'


def price_note(p):
    if p.get('priceUSD'):
        return 'USD. The marketplace may convert currency and add tax at checkout.'
    return f'Charged as €{p["priceEUR"]:.2f}; the marketplace shows your local price at checkout.'


def is_live(p):
    return bool(p.get('etsyUrl') or p.get('gumroadUrl'))


def tracked(url, p, mk):
    """Add UTM parameters to marketplace links so Gumroad/Etsy referral stats show the store as the source.
    No cookies, no personal data: the parameters only name the store, the product and the button."""
    parts = urlsplit(url)
    q = urlencode({'utm_source': 'northsr.com', 'utm_medium': 'store', 'utm_campaign': 'storefront',
                   'utm_content': f'{p["id"]}-{mk}'})
    return urlunsplit((parts.scheme, parts.netloc, parts.path, (parts.query + '&' if parts.query else '') + q, parts.fragment))


def badge(p):
    return {'live': ('Available now', 'b-live'), 'ready': ('Launching soon', 'b-ready'),
            'coming-soon': ('Coming soon', 'b-soon')}[p['status']]


NAV = [('/', 'Shop all'), ('/christmas', 'Christmas'), ('/new-year', 'New Year'), ('/business', 'Business & AI'),
       ('/bundles', 'Bundles'), ('/faq', 'FAQ')]


def page(path, title, desc, body, depth, og_image=None, jsonld=None, active=None, noindex=False):
    canon = BASE_URL + (path if path != '/' else '/')
    og = BASE_URL + (og_image or '/images/og-store.jpg')
    nav = ''.join(f'<a href="{link(h, depth)}"{" aria-current=page" if active == h else ""}>{e(t)}</a>' for h, t in NAV)
    ld = f'<script type="application/ld+json">{json.dumps(jsonld)}</script>' if jsonld else ''
    analytics = '' if PREVIEW else ('<script>window.va=window.va||function(){(window.vaq=window.vaq||[]).push(arguments)};</script>'
                                     '<script defer src="/_vercel/insights/script.js"></script>')
    robots = '<meta name="robots" content="noindex,follow">' if noindex else ''
    return f'''<!DOCTYPE html>
<html lang="en-US">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">{robots}
<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}"><meta property="og:image" content="{og}">
<meta property="og:url" content="{canon}"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#080B12">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{link('/styles.css', depth)}">
{ld}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <div class="wrap bar">
    <a class="brand" href="{link('/', depth)}"><span class="star" aria-hidden="true">✦</span> Northstar <em>Digital Store</em></a>
    <button class="menu" aria-expanded="false" aria-controls="nav">Menu</button>
    <nav id="nav" class="nav" aria-label="Store">{nav}</nav>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="foot">
  <div class="wrap cols">
    <div><a class="brand" href="{link('/', depth)}"><span class="star" aria-hidden="true">✦</span> Northstar <em>Digital Store</em></a>
      <p>Original printables, planners and templates. Instant digital delivery through Etsy and Gumroad.</p>
      <p class="small">A Northstar Ventures business · Sofia, Bulgaria · <a href="{MAIN_SITE}">northstar-ventures</a></p></div>
    <div><h3>Shop</h3>{''.join(f'<a href="{link(h, depth)}">{e(t)}</a>' for h, t in NAV[:5])}</div>
    <div><h3>Help</h3><a href="{link('/faq', depth)}">FAQ</a><a href="{link('/license', depth)}">License</a>
      <a href="{link('/refund-policy', depth)}">Refund policy</a><a href="{link('/privacy', depth)}">Privacy</a><a href="{link('/contact', depth)}">Contact</a><a href="{link('/about', depth)}">About</a></div>
  </div>
  <div class="wrap small legal">© 2026 Northstar Digital Store. Payments are processed by Etsy and Gumroad; we never see your card details.</div>
</footer>
<script src="{link('/store.js', depth)}" defer></script>
{analytics}
</body>
</html>'''


def card(p, depth):
    lab, cls = badge(p)
    return (f'<article class="card" data-code="NS-{p["id"]}" data-cat="{p["category"]}" data-price="{p.get("priceUSD") or 9.0}" '
            f'data-title="{e(p["title"].lower())}" data-status="{p["status"]}">'
            f'<a href="{link("/product/" + p["slug"], depth)}"><img src="{link(img_path(p), depth)}" alt="{e(p["title"])} cover" loading="lazy" width="800" height="640">'
            f'<div class="cbody"><span class="badge {cls}">{lab}</span><h3>{e(p["title"])}</h3>'
            f'<p>{e(p["shortDescription"])}</p><div class="cfoot"><strong>{price(p)}</strong>'
            f'<span>{e(" · ".join(p["fileFormats"]))}</span></div>'
            + ('<span class="cta">View & buy →</span>' if is_live(p) else '') + '</div></a></article>')


def all_products():
    return [S1 | {'category': 'christmas'}] + PRODUCTS


def grid(items, depth):
    return '<div class="grid">' + ''.join(card(p, depth) for p in items) + '</div>'


def home():
    d = 0
    order = {'01': 0, '04': 1, 'S1': 2, '11': 3}  # Christmas planner first, then games, stickers, 2027 planner
    live = sorted((p for p in all_products() if is_live(p)), key=lambda p: order.get(p['id'], 9))
    soon = [p for p in all_products() if not is_live(p)]
    planner = BYID['01']
    body = f'''
<section class="hero"><div class="wrap hgrid">
  <div><p class="eyebrow">Christmas 2026 · New Year 2027 · instant download</p>
  <h1>Christmas printables and planners, ready to download tonight.</h1>
  <p class="lead">{len(live)} finished products, each checked page by page. Pay securely on Etsy or Gumroad and download right away. Nothing is shipped.</p>
  <a class="btn" href="#available">Shop {len(live)} products</a> <a class="btn ghost" href="{link('/product/' + planner['slug'], d)}">See the Christmas Planner</a></div>
  <div class="hstack" aria-hidden="true">{''.join(f'<img src="{link(img_path(p), d)}" alt="" width="800" height="640">' for p in live[:3])}</div>
</div>
<div class="wrap" style="position:relative"><div class="stats"><div><b>{len(live)}</b><span>Ready to download</span></div><div><b>485</b><span>Pages in the 2027 planner</span></div><div><b>0 s</b><span>Shipping time</span></div><div><b>2</b><span>Secure checkouts: Etsy, Gumroad</span></div></div></div>
</section>
<section class="wrap" id="available"><h2><span class="idx">[01]</span>Available now</h2>{grid(live, d)}</section>
<section class="wrap how"><h2><span class="idx">[02]</span>How buying works</h2><ol><li><strong>Choose a product</strong> and tap Buy on Etsy or Buy on Gumroad.</li>
<li><strong>Pay securely</strong> on the marketplace. Card, PayPal and more.</li><li><strong>Download instantly.</strong> Files arrive by email and in your account.</li></ol></section>
<section class="wrap soon" id="coming-soon"><h2><span class="idx">[03]</span>Coming soon</h2>
<p class="small">In production. These are not for sale yet; the pages show what is planned.</p>{grid(soon, d)}</section>'''
    ld = {'@context': 'https://schema.org', '@type': 'Store', 'name': 'Northstar Digital Store', 'url': BASE_URL}
    return page('/', 'Northstar Digital Store: Christmas Printables & 2027 Planners, Instant Download',
                'Christmas planner, party games, gift stickers and a 485-page 2027 digital planner. Instant download via Etsy and Gumroad.',
                body, d, jsonld=ld, active='/')


def collection(key):
    d = 1
    v = COLL[key]
    items = [p for p in all_products() if p['category'] == key]
    live = [p for p in items if is_live(p)]
    soon = [p for p in items if not is_live(p)]
    body = (f'<section class="phead c-{key}"><div class="wrap"><p class="eyebrow">Collection</p><h1>{e(v["name"])}</h1><p class="lead">{e(v["blurb"])}</p></div></section>'
            + (f'<section class="wrap"><h2>Available now</h2>{grid(live, d)}</section>' if live else '')
            + (f'<section class="wrap soon"><h2>Coming soon</h2>{grid(soon, d)}</section>' if soon else ''))
    return page('/' + key, f'{v["name"]} | Northstar Digital Store', v['blurb'], body, d, active='/' + key)


def bundles():
    d = 1
    items = [BYID[b] for b in ('10', '20', '30')]
    body = ('<section class="phead"><div class="wrap"><p class="eyebrow">Best value</p><h1>Bundles</h1>'
            '<p class="lead">Each bundle includes every product in its collection. Bundles go on sale only once every included product is finished.</p></div></section>'
            f'<section class="wrap">{grid(items, d)}</section>')
    return page('/bundles', 'Bundles | Northstar Digital Store', 'Christmas, New Year and Entrepreneur mega bundles.', body, d,
                active='/bundles')


def buy_buttons(p):
    out = []
    for key, lab in (('gumroadUrl', 'Buy on Gumroad'), ('etsyUrl', 'Buy on Etsy')):
        url = p.get(key)
        if url:
            mk = 'etsy' if 'etsy' in key else 'gumroad'
            out.append(f'<a class="btn buy{" ghost" if mk == "etsy" else ""}" href="{e(tracked(url, p, mk))}" rel="noopener" target="_blank" '
                       f'data-out="{mk}" data-pid="{p["id"]}">{lab}</a>')
    if not out:
        lab = 'Launching soon' if p['status'] == 'ready' else 'Coming soon'
        out.append(f'<button class="btn" disabled aria-disabled="true">{lab}</button>')
    return ''.join(out)


def product(p):
    d = 2
    gal = gallery(p)
    imgs = [img_path(p)] + gal
    feats = ''.join(f'<li>{e(f)}</li>' for f in p['features'])
    compat = ''.join(f'<li>{e(c)}</li>' for c in p.get('compatibility', []))
    instr = ''.join(f'<li>{e(s)}</li>' for s in p.get('instructions', [])) or '<li>Download, unzip and open the files.</li>'
    rel = [BYID[r] for r in p.get('relatedProducts', []) if r in BYID][:3]
    bundle = BYID.get(p.get('bundle') or '')
    included = ''
    if p.get('bundleItems'):
        included = '<h2>Included products</h2><ul class="ticks">' + ''.join(
            f'<li><a href="{link("/product/" + BYID[i]["slug"], d)}">{e(BYID[i]["title"])}</a></li>' for i in p['bundleItems']) + '</ul>'
    faq = [('How do I get my files?', 'After you pay on Etsy or Gumroad you can download immediately. You also get an email with the download link.'),
           ('Is anything shipped?', 'No. This is a digital product. Nothing physical is mailed.'),
           ('Can I print it more than once?', 'Yes, as many times as you like for personal use.'),
           ('Can I get a refund?', 'If a file is faulty or not as described, contact us and we will fix it or refund you. See the refund policy.')]
    faqh = ''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in faq)
    lab, cls = badge(p)
    offers = None
    url = p.get('gumroadUrl') or p.get('etsyUrl')
    if url:
        offers = {'@type': 'Offer', 'url': url, 'priceCurrency': p.get('currency', 'USD'),
                  'price': f'{(p.get("priceUSD") or p.get("priceEUR")):.2f}', 'availability': 'https://schema.org/InStock'}
    ld = {'@context': 'https://schema.org', '@type': 'Product', 'name': p['title'], 'sku': p['id'],
          'description': p['shortDescription'], 'image': BASE_URL + img_path(p),
          'brand': {'@type': 'Brand', 'name': 'Northstar Digital Store'}}
    if offers:
        ld['offers'] = offers
    body = f'''
<nav class="wrap crumbs small" aria-label="Breadcrumb"><a href="{link('/', d)}">Store</a> / <a href="{link('/' + p['category'], d)}">{e(COLL[p['category']]['name'])}</a> / {e(p['title'])}</nav>
<section class="wrap pgrid">
  <div class="gallery">
    <img id="main-img" src="{link(imgs[0], d)}" alt="{e(p['title'])} cover" width="1000" height="800">
    <div class="thumbs">{''.join(f'<button data-src="{link(i, d)}" aria-label="Show image {n + 1}"><img src="{link(i, d)}" alt="" loading="lazy"></button>' for n, i in enumerate(imgs)) if len(imgs) > 1 else ''}</div>
  </div>
  <div class="info">
    <span class="badge {cls}">{lab}</span>
    <h1>{e(p['title'])}</h1>
    <p class="lead">{e(p['shortDescription'])}</p>
    <p class="price">{price(p)} <span class="small">· instant download</span></p>
    <div class="buys">{buy_buttons(p)}</div>
    {f'<p class="small trust">{e(price_note(p))} Secure checkout · download right after payment · fixed or refunded if a file is faulty.</p>' if is_live(p) else ''}
    <dl class="facts"><dt>Product ID</dt><dd>{e(p['id'])}</dd><dt>Formats</dt><dd>{e(', '.join(p['fileFormats']))}</dd>
    {f"<dt>Length</dt><dd>{e(p['pages'])}</dd>" if p.get('pages') else ''}<dt>Delivery</dt><dd>Instant digital download</dd>
    <dt>License</dt><dd><a href="{link('/license', d)}">Personal use</a></dd></dl>
  </div>
</section>
<section class="wrap twocol">
  <div><h2>What's inside</h2><ul class="ticks">{feats}</ul>{included}
  <h2>How to use it</h2><ol>{instr}</ol></div>
  <div><h2>Compatibility</h2><ul>{compat}</ul>
  <h2>Questions</h2>{faqh}
  {f'<div class="note">Save more with the <a href="{link("/product/" + bundle["slug"], d)}">{e(bundle["title"])}</a>.</div>' if bundle else ''}
  <p class="small">Designed by Northstar Digital Store with the help of AI tools.</p></div>
</section>
{f'<section class="wrap"><h2>You may also like</h2>{grid(rel, d)}</section>' if rel else ''}
{f'<div class="buybar" aria-label="Buy {e(p["title"])}"><span><strong>{price(p)}</strong> · instant download</span>{buy_buttons(p)}</div>' if is_live(p) else ''}'''
    return page('/product/' + p['slug'], p.get('seoTitle') or p['title'], p.get('seoDescription') or p['shortDescription'],
                body, d, og_image=img_path(p), jsonld=ld, noindex=not is_live(p))


def text_page(path, title, desc, sections):
    d = 1
    body = f'<section class="phead"><div class="wrap"><h1>{e(title)}</h1></div></section><section class="wrap prose">' + ''.join(
        f'<h2>{e(h)}</h2>' + ''.join(f'<p>{x}</p>' for x in ps) for h, ps in sections) + '</section>'
    return page(path, f'{title} | Northstar Digital Store', desc, body, d, active=path)


ABOUT = [('Who we are', ['Northstar Digital Store is the digital products business of Northstar Ventures, a small venture studio based in Sofia, Bulgaria.',
                         'We design original printables, planners and templates for busy people, families and small businesses.']),
         ('How we make products', ['Every product is designed by us with the help of AI tools, then checked page by page: dates, formulas, links and print layout.',
                                   'We never use other creators\' designs, and we never publish fake reviews or fake sales numbers.']),
         ('Where to buy', [f'Our products are sold on <a href="{ETSY_SHOP}">Etsy</a> and Gumroad. They handle secure checkout, instant delivery and receipts.'])]
FAQ = [('Ordering', ['<strong>Where do I pay?</strong> On Etsy or Gumroad. Tap the Buy button on a product page. We never handle your card details.',
                     '<strong>When do I get the files?</strong> Instantly after payment, from your Etsy Purchases page or the Gumroad email.']),
       ('Downloading', ['<strong>Etsy app users:</strong> the Etsy app cannot download files. Open etsy.com in a web browser, go to You → Purchases and reviews, and tap Download files.',
                        '<strong>ZIP files:</strong> double-click on a computer to unzip. On iPhone or iPad, tap the ZIP in the Files app.']),
       ('Printing', ['Print at 100% / "Actual size". Most printables include both US Letter and A4 versions.']),
       ('Digital planners', ['Import the PDF into GoodNotes, Notability, Noteshelf or Xodo as a single notebook so the links keep working.']),
       ('Licensing', ['Products are for personal use. You may not resell or share the files. See the license page.'])]
LICENSE = [('Personal use license', ['When you buy a Northstar Digital Store product you may print and use it for yourself, your family and your household, as many times as you need.']),
           ('Not allowed', ['Reselling, sharing, giving away or uploading the files anywhere; using the designs in products you sell; claiming the designs as your own.']),
           ('Commercial use', ['Want to use a product in a business or paid event? Contact us first for written permission.']),
           ('Credits', ['Original designs by Northstar Digital Store, created with the help of AI tools. Fonts licensed under the SIL Open Font License.'])]
REFUND = [('Digital products', ['Because our products are digital files delivered instantly, they cannot be returned once downloaded.']),
          ('If something is wrong', ['If a file is faulty, won\'t open, or is not as described, contact us through the marketplace where you bought it. We will fix it, send a replacement, or refund you.']),
          ('Marketplace protections', ['Purchases are also covered by Etsy\'s and Gumroad\'s own buyer policies. This policy does not affect your statutory consumer rights.'])]
PRIVACY = [
    ('Who is responsible', [f'{OPERATOR_NAME}, {OPERATOR_PLACE}, operates Northstar Digital Store and is the seller of its products. '
                            'Northstar Digital Store and Northstar Ventures are trading names; they are not separately registered companies.',
                            'On Etsy the shop is <a href="' + ETSY_SHOP + '">WrappedWithLoveBG</a>; on Gumroad the seller profile is parushev5.',
                            f'Questions about this notice or your data: use the <a href="{MAIN_SITE}contact">contact form on the Northstar Ventures website</a> '
                            'or message the Etsy shop.']),
    ('What this website collects', ['<strong>No account, no cookies, no forms.</strong> This store does not ask for your name, email or payment details.',
        '<strong>Hosting logs.</strong> The site is hosted by Vercel Inc. Like any web server, it processes technical request data (IP address, browser, '
        'requested page, time) to deliver pages and protect against abuse. Vercel keeps these logs for a short period.',
        '<strong>Visitor statistics.</strong> We use Vercel Web Analytics, which does not use cookies. It counts page views and which pages, countries, '
        'devices and referrers are popular, without identifying individual visitors. When you tap a Buy button we count the click (product and marketplace only).',
        '<strong>Fonts.</strong> Text fonts are loaded from Google Fonts, so your browser connects to Google servers, which receive your IP address.']),
    ('Buying on Etsy and Gumroad', ['Purchases happen on Etsy or Gumroad, not on this website. They process your name, email, payment and download data '
        'as independent controllers under their own privacy policies (<a href="https://www.etsy.com/legal/privacy/">Etsy</a>, '
        '<a href="https://gumroad.com/privacy">Gumroad</a>). We receive the order details we need to deliver and support your purchase '
        '(for example your name, email and what you bought) and use them only for that and for legally required records.',
        'Buy links contain labels such as utm_source=northsr.com so the marketplace can tell us a visit came from this store. They contain no personal data.']),
    ('Messages', ['If you message us through Etsy, Gumroad or the Northstar Ventures contact form, we use your message and contact details only to reply, '
                  'and keep them as long as needed for that conversation and any legal obligations.']),
    ('Legal basis and your rights', ['We process data to run and secure the website and to understand which products are useful (legitimate interests, '
        'Art. 6(1)(f) GDPR) and to fulfil purchases (contract, Art. 6(1)(b)). You can ask for access, correction, deletion, restriction or a copy of your data, '
        'and object to processing. You can also complain to the Bulgarian Commission for Personal Data Protection (cpdp.bg) or your local authority.']),
    ('Transfers', ['Vercel, Google, Etsy and Gumroad are based in the United States. Transfers rely on the EU–US Data Privacy Framework or standard contractual clauses.']),
    ('Changes', ['Last updated: December 2026. We will update this page if our practices change.'])]
CONTACT = [('Get in touch', [f'For orders, send us a message through <a href="{ETSY_SHOP}">our Etsy shop</a> or reply to your Gumroad receipt email. That keeps your order details together and gets the fastest answer.',
                             f'For business enquiries, use the contact page on the <a href="{MAIN_SITE}contact">Northstar Ventures website</a>.'])]


STATIC = {
    'styles.css': None, 'store.js': None,
}


def write(rel, content):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write(content)


def main():
    keep = os.path.join(OUT, 'images', 'S1-christmas-gift-sticker-pack')
    saved = None
    if os.path.isdir(keep):
        saved = tempfile.mkdtemp()
        shutil.copytree(keep, os.path.join(saved, 'S1'))
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(os.path.join(HERE, 'static'), OUT, dirs_exist_ok=True)
    # images
    pub = os.path.join(ROOT, 'public-previews')
    for name in os.listdir(pub):
        shutil.copytree(os.path.join(pub, name), os.path.join(OUT, 'images', name), dirs_exist_ok=True)
    sp = '/home/claude/stickers/build/listing'
    if os.path.isdir(sp):
        shutil.copytree(sp, os.path.join(OUT, 'images', 'S1-christmas-gift-sticker-pack'), dirs_exist_ok=True)
    elif saved:
        shutil.copytree(os.path.join(saved, 'S1'), os.path.join(OUT, 'images', 'S1-christmas-gift-sticker-pack'), dirs_exist_ok=True)
    shutil.copy(os.path.join(pub, '01-ultimate-christmas-planner', '01-cover.jpg'), os.path.join(OUT, 'images', 'og-store.jpg'))

    write('index.html', home())
    for k in COLL:
        write(f'{k}/index.html', collection(k))
    write('bundles/index.html', bundles())
    for p in all_products():
        write(f'product/{p["slug"]}/index.html', product(p))
    write('about/index.html', text_page('/about', 'About us', 'About Northstar Digital Store.', ABOUT))
    write('faq/index.html', text_page('/faq', 'Frequently asked questions', 'Ordering, downloading and printing help.', FAQ))
    write('license/index.html', text_page('/license', 'License', 'Personal use license for our digital products.', LICENSE))
    write('refund-policy/index.html', text_page('/refund-policy', 'Refund policy', 'Our refund policy for digital products.', REFUND))
    write('contact/index.html', text_page('/contact', 'Contact', 'How to reach Northstar Digital Store.', CONTACT))
    write('privacy/index.html', text_page('/privacy', 'Privacy notice', 'How Northstar Digital Store handles data.', PRIVACY))
    write('404.html', page('/404', 'Page not found | Northstar Digital Store', 'Page not found.',
                           f'<section class="phead"><div class="wrap"><h1>Page not found</h1><p class="lead"><a href="{link("/", 0)}">Back to the store</a></p></div></section>', 0))
    if not PREVIEW:
        urls = ['/', '/christmas', '/new-year', '/business', '/bundles', '/about', '/faq', '/license', '/refund-policy',
                '/privacy', '/contact'] + ['/product/' + p['slug'] for p in all_products() if is_live(p)]
        write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
              ''.join(f'  <url><loc>{BASE_URL}{u}</loc></url>\n' for u in urls) + '</urlset>\n')
        write('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n')
        write('vercel.json', json.dumps({'cleanUrls': True, 'trailingSlash': False,
                                         'headers': [{'source': '/(.*)', 'headers': [
                                             {'key': 'X-Content-Type-Options', 'value': 'nosniff'},
                                             {'key': 'Referrer-Policy', 'value': 'strict-origin-when-cross-origin'},
                                             {'key': 'X-Frame-Options', 'value': 'SAMEORIGIN'}]}]}, indent=2))
    n = sum(len(fs) for _, _, fs in os.walk(OUT))
    print(OUT, n, 'files')


if __name__ == '__main__':
    main()
