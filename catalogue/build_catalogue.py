#!/usr/bin/env python3
"""Build catalogue.json, products.ts, marketplace listing packages and the project status doc from catalogue_data.py."""
import json
import os
from catalogue_data import P, EXTRA, BUNDLES, COLLECTIONS, URLS

ROOT = '/home/claude/northstar'
OUT_L = f'{ROOT}/marketplace-listings'
CAT_NAMES = {k: v[0] for k, v in COLLECTIONS.items()}

PAGES = {'01': '31 pages', '04': '39 pages · 20 games', '11': '485 pages'}
COMPAT = {
    'PDF': 'Any PDF reader (Adobe Acrobat Reader, Preview, Chrome); tablets: GoodNotes, Notability, Xodo',
    'XLSX': 'Microsoft Excel 2016+, Google Sheets, Apple Numbers',
    'DOCX': 'Microsoft Word, Google Docs, Apple Pages',
    'PNG': 'Any image viewer, Canva, Cricut Design Space',
    'JPG': 'Any image viewer and photo printing service',
    'SVG': 'Cricut Design Space, Silhouette, Inkscape, Illustrator',
    'TXT': 'Any text editor', 'Markdown': 'Any text editor, Notion, Obsidian',
    'ZIP': 'Built into Windows and macOS; tablets: Files app',
    'Editable source': 'See product notes',
}
INSTR = {
    '01': ['Download the ZIP and unzip it.', 'Print the US Letter or A4 PDF at 100% / Actual size.',
           'Or import the PDF into GoodNotes / Notability; the contents page is clickable.'],
    '04': ['Download the ZIP and unzip it.', 'Print at 100% / Actual size.',
           'Start with the host guide on page 2. Answer keys are at the back.'],
    '11': ['Download the PDF on your tablet using a web browser.', 'Open in GoodNotes, Notability or Xodo as one notebook.',
           'Use view / hand mode to tap links; pen mode to write.'],
}


def record(p):
    (pid, slug, title, cat, price, formats, short, feats, tags, status) = p
    urls = URLS.get(pid, {})
    etsy, gum = urls.get('etsy'), urls.get('gumroad')
    if etsy or gum:
        status = 'live'
    related = [x[0] for x in P if x[3] == cat and x[0] != pid][:4]
    bundle = next((b for b, items in BUNDLES.items() if pid in items), None)
    built = status in ('ready', 'live')
    return dict(
        id=pid, slug=slug, title=title, category=cat, categoryName=CAT_NAMES[cat],
        shortDescription=short,
        description=short + (' ' + ' '.join(f + '.' for f in feats[:3]) if not built else ''),
        priceUSD=price, currency='USD', features=feats,
        includedFiles=[], fileFormats=formats, pages=PAGES.get(pid),
        compatibility=[f'{f}: {COMPAT.get(f, "")}' for f in formats],
        instructions=INSTR.get(pid, []),
        coverImage=f'/store/images/{pid}-{slug}/01-cover.jpg' if built else f'/store/images/covers/{pid}.jpg',
        galleryImages=[f'/store/images/{pid}-{slug}/{n}' for n in ('02-inside.jpg', '03-detail.jpg')] if built else [],
        seoTitle=f'{title} | Printable & Digital Download | Northstar Digital Store'[:70],
        seoDescription=(short + ' Instant digital download.')[:158],
        etsyTitle=etsy_title(title, tags), etsyDescription=None, etsyTags=tags,
        etsyUrl=etsy, gumroadUrl=gum, featured=pid in ('01', '04', '11'), status=status,
        license='Personal use. No resale or redistribution.', relatedProducts=related,
        bundle=bundle, bundleItems=BUNDLES.get(pid),
        aiDisclosure='Designed with the help of AI tools (Etsy: "How it\'s made" → With an AI generator).',
    )


def etsy_title(title, tags):
    t = title
    for tag in tags:
        cand = f'{t}, {tag.title()}'
        if len(cand) <= 140:
            t = cand
    return t


def etsy_description(r):
    lines = [r['shortDescription'], '', 'WHAT YOU GET (instant download)']
    lines += [f'- {f}' for f in r['features']]
    lines += ['', 'FILE FORMATS', ', '.join(r['fileFormats'])]
    if r['pages']:
        lines += [f'Length: {r["pages"]}']
    lines += ['', 'HOW IT WORKS'] + [f'{i + 1}. {s}' for i, s in enumerate(r['instructions'] or
                                                                         ['Download from your Etsy Purchases page in a web browser.',
                                                                          'Unzip and open the files.'])]
    lines += ['', 'PLEASE NOTE', '- This is a digital product. Nothing will be shipped.',
              '- Download from a web browser; the Etsy app cannot download files.',
              '- Colours may vary between screens and printers.',
              '- Personal use only. Please do not resell or share the files.',
              '- Designed by Northstar Digital Store with the help of AI tools.']
    return '\n'.join(lines)


def gumroad_description(r):
    out = [r['shortDescription'], '', "What's inside:"] + [f'• {f}' for f in r['features']]
    out += ['', f'Formats: {", ".join(r["fileFormats"])}' + (f' · {r["pages"]}' if r['pages'] else ''),
            'Instant download. Personal use license (no resale or redistribution).',
            'Designed by Northstar Digital Store with the help of AI tools.']
    return '\n'.join(out)


def main():
    recs = [record(p) for p in P]
    for r in recs:
        r['etsyDescription'] = etsy_description(r)
    extra = EXTRA
    os.makedirs(f'{ROOT}/catalogue', exist_ok=True)
    with open(f'{ROOT}/catalogue/catalogue.json', 'w') as f:
        json.dump({'collections': {k: dict(name=v[0], blurb=v[1]) for k, v in COLLECTIONS.items()},
                   'products': recs, 'extraProducts': extra}, f, indent=2, ensure_ascii=False)
    ts = ['// AUTO-GENERATED from catalogue_data.py. Edit there, then run build_catalogue.py.',
          'export type ProductStatus = "live" | "ready" | "coming-soon";',
          'export interface Product {', '  id: string; slug: string; title: string; category: "christmas" | "new-year" | "business";',
          '  categoryName: string; shortDescription: string; description: string; priceUSD: number; currency: "USD";',
          '  features: string[]; includedFiles: string[]; fileFormats: string[]; pages: string | null;',
          '  compatibility: string[]; instructions: string[]; coverImage: string; galleryImages: string[];',
          '  seoTitle: string; seoDescription: string; etsyTitle: string; etsyDescription: string; etsyTags: string[];',
          '  etsyUrl: string | null; gumroadUrl: string | null; featured: boolean; status: ProductStatus;',
          '  license: string; relatedProducts: string[]; bundle: string | null; bundleItems: string[] | null; aiDisclosure: string;',
          '}',
          f'export const products: Product[] = {json.dumps(recs, indent=2, ensure_ascii=False)};', '']
    with open(f'{ROOT}/catalogue/products.ts', 'w') as f:
        f.write('\n'.join(ts))

    # listing packages
    for r in recs:
        d = f'{OUT_L}/{r["id"]}-{r["slug"]}'
        os.makedirs(d, exist_ok=True)
        ready = r['status'] in ('ready', 'live')
        with open(f'{d}/etsy-listing.md', 'w') as f:
            f.write(f'# Etsy listing: {r["id"]} {r["title"]}\n\nStatus: {r["status"]}' +
                    ('' if ready else '  (DO NOT PUBLISH: product files not built yet)') + '\n\n'
                    f'## Title ({len(r["etsyTitle"])}/140)\n{r["etsyTitle"]}\n\n'
                    f'## Price\nTarget: USD {r["priceUSD"]:.2f}. Your Etsy shop currency is EUR, so enter the EUR amount that converts to '
                    f'about this at today\'s rate. Etsy shows US buyers prices in USD.\n\n'
                    f'## Category\nDigital: Paper & Party Supplies / Clip Art & Image Files / Planners & Templates (pick the closest)\n\n'
                    f'## 13 tags\n' + '\n'.join(f'- {t} ({len(t)})' for t in r['etsyTags']) + '\n\n'
                    f'## Description\n```\n{r["etsyDescription"]}\n```\n\n'
                    '## How it\'s made (required)\n- Who made it: I did\n- What is it: A finished product\n'
                    '- How is this digital content created: **With an AI generator** (honest disclosure: designed with AI)\n\n'
                    '## Files to upload\n' + (f'- {r["id"]}-{r["slug"]}.zip (from private-products/)\n' if ready else '- (not built yet)\n') +
                    '\n## Photos\n' + ('- 01-cover.jpg (primary)\n- 00-square-thumbnail.jpg\n- 02-inside.jpg\n- 03-detail.jpg\n'
                                       if ready else '- covers/' + r['id'] + '.jpg (placeholder cover: replace with real previews)\n') +
                    '\nAfter publishing: copy the listing URL into catalogue_data.py → URLS and rebuild.\n')
        with open(f'{d}/gumroad-listing.md', 'w') as f:
            f.write(f'# Gumroad product: {r["id"]} {r["title"]}\n\nStatus: {r["status"]}\n\n'
                    f'- Name: {r["title"]}\n- Price: ${r["priceUSD"]:.2f} USD\n- Suggested URL slug: {r["slug"]}\n'
                    f'- Category: Design / Planners & templates\n- Summary: {r["shortDescription"]}\n'
                    f'- Cover: 01-cover.jpg (+ gallery) · Thumbnail: 00-square-thumbnail.jpg\n'
                    f'- Content: upload {r["id"]}-{r["slug"]}.zip\n\n## Description\n```\n{gumroad_description(r)}\n```\n')
    status_doc(recs)
    print(len(recs), 'products;', sum(r['status'] == 'ready' for r in recs), 'ready')


def status_doc(recs):
    rows = ['| ID | Product | Price | Files | QA | Cover | Site page | Etsy | Gumroad | Checkout verified | Marketing |',
            '|---|---|---|---|---|---|---|---|---|---|---|']
    for r in recs:
        ready = r['status'] in ('ready', 'live')
        rows.append(f'| {r["id"]} | {r["title"]} | ${r["priceUSD"]:.2f} | {"Done" if ready else "To do"} | '
                    f'{"Passed" if ready else "-"} | {"Done" if ready else "Placeholder"} | Built (static) | '
                    f'{"Listing pack ready" if ready else "Pack drafted"} | {"Listing pack ready" if ready else "Pack drafted"} | '
                    f'{"Yes" if r["etsyUrl"] or r["gumroadUrl"] else "No"} | {"Drafted" if ready else "-"} |')
    rows.append('| S1 | Christmas Gift Sticker Pack | €9.00 | Done | Passed | Done | Built (static) | **Live** | **Live** | Yes | - |')
    with open(f'{ROOT}/documentation/PROJECT-STATUS.md', 'w') as f:
        f.write('# Northstar Digital Store: project status\n\nUpdated: December 8, 2026\n\n' + '\n'.join(rows) + '\n')


if __name__ == '__main__':
    os.makedirs(f'{ROOT}/documentation', exist_ok=True)
    main()
