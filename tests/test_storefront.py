"""Storefront regression tests. Run: python3 -m unittest discover -s tests (after building dist/)."""
import json
import os
import re
import unittest
from urllib.parse import parse_qs, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, 'northstar-digital-store', 'dist')
CAT = json.load(open(os.path.join(ROOT, 'catalogue', 'catalogue.json')))
ALL = CAT['extraProducts'] + CAT['products']
LIVE = [p for p in ALL if p.get('etsyUrl') or p.get('gumroadUrl')]
SOON = [p for p in ALL if not (p.get('etsyUrl') or p.get('gumroadUrl'))]


def read(rel):
    with open(os.path.join(DIST, rel), encoding='utf-8') as f:
        return f.read()


def section(html, sid):
    m = re.search(r'<section[^>]*id="%s"[^>]*>(.*?)</section>' % sid, html, re.S)
    return m.group(1) if m else ''


class Storefront(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(LIVE), 4)
        self.assertEqual(len(SOON), 27)

    def test_home_puts_live_products_first(self):
        html = read('index.html')
        avail, soon = section(html, 'available'), section(html, 'coming-soon')
        for p in LIVE:
            self.assertIn(f'/product/{p["slug"]}"', avail, p['slug'])
            self.assertNotIn(f'/product/{p["slug"]}"', soon, p['slug'])
        for p in SOON:
            self.assertIn(f'/product/{p["slug"]}"', soon, p['slug'])
            self.assertNotIn(f'/product/{p["slug"]}"', avail, p['slug'])
        self.assertLess(html.index('id="available"'), html.index('id="coming-soon"'))

    def test_hero_planner_link_and_order(self):
        html = read('index.html')
        self.assertIn('href="/product/ultimate-christmas-planner">See the Christmas Planner', html)
        avail = section(html, 'available')
        slugs = re.findall(r'href="/product/([^"]+)"', avail)
        self.assertEqual(slugs[0], 'ultimate-christmas-planner')

    def test_prices_shown_in_usd(self):
        for rel in ['index.html'] + [f'product/{p["slug"]}/index.html' for p in LIVE]:
            html = read(rel)
            shown = re.findall(r'<strong>([^<]*)</strong>|<p class="price">([^<]*)', html)
            for a, b in shown:
                v = (a or b).strip()
                if v.startswith(('$', 'about $', '€')):
                    self.assertFalse(v.startswith('€'), f'{rel}: {v}')

    def test_checkout_links_unchanged_and_tracked(self):
        for p in LIVE:
            html = read(f'product/{p["slug"]}/index.html')
            links = re.findall(r'<a class="btn buy[^"]*" href="([^"]+)"[^>]*data-out="(\w+)" data-pid="(\w+)"', html)
            self.assertTrue(links, p['slug'])
            for href, mk, pid in links:
                href = href.replace('&amp;', '&')
                u = urlsplit(href)
                base = f'{u.scheme}://{u.netloc}{u.path}'
                self.assertIn(base, {p.get('etsyUrl'), p.get('gumroadUrl')}, href)
                q = parse_qs(u.query)
                self.assertEqual(q['utm_source'], ['northsr.com'])
                self.assertEqual(q['utm_content'], [f'{pid}-{mk}'])
                self.assertFalse(set(q) - {'utm_source', 'utm_medium', 'utm_campaign', 'utm_content'}, 'only UTM labels are added')

    def test_coming_soon_pages_have_no_checkout_and_are_noindex(self):
        for p in SOON:
            html = read(f'product/{p["slug"]}/index.html')
            self.assertNotIn('data-out=', html, p['slug'])
            self.assertIn('name="robots" content="noindex', html, p['slug'])

    def test_privacy_page_linked_and_in_sitemap(self):
        html = read('privacy/index.html')
        self.assertNotRegex(html, r'\b(LLC|Ltd|EOOD|ЕООД|Inc\.)\b')
        self.assertIn('Daniel Parushev', html)
        for word in ('Vercel', 'Etsy', 'Gumroad', 'Google Fonts', 'cookies', 'GDPR'):
            self.assertIn(word, html)
        self.assertIn('href="/privacy"', read('index.html'))
        sm = read('sitemap.xml')
        self.assertIn('/privacy</loc>', sm)
        for p in SOON:
            self.assertNotIn(f'/product/{p["slug"]}<', sm)

    def test_sticker_images_kept(self):
        d = os.path.join(DIST, 'images', 'S1-christmas-gift-sticker-pack')
        self.assertEqual(sorted(os.listdir(d))[:1], ['01-cover.jpg'])
        self.assertGreaterEqual(len(os.listdir(d)), 4)

    def test_mobile_buy_bar_only_on_live_pages(self):
        for p in LIVE:
            self.assertIn('class="buybar"', read(f'product/{p["slug"]}/index.html'))
        self.assertNotIn('class="buybar"', read(f'product/{SOON[0]["slug"]}/index.html'))

    def test_no_personal_data_in_tracking(self):
        with open(os.path.join(ROOT, 'northstar-digital-store', 'static', 'store.js')) as f:
            js = f.read()
        self.assertNotIn('document.cookie', js)
        self.assertNotIn('localStorage', js)


if __name__ == '__main__':
    unittest.main()
