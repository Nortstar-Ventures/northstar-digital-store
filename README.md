# Northstar Digital Store

Static storefront for Northstar Digital Store (printables, planners, templates).
Purchases happen on Etsy and Gumroad; paid product files are never stored in this repository.

- `catalogue/catalogue_data.py` holds the product data and verified marketplace URLs.
- `python3 catalogue/build_catalogue.py && python3 northstar-digital-store/build_site.py` rebuilds the site into `northstar-digital-store/dist/`.
- Vercel serves `northstar-digital-store/dist` as-is (Root Directory: `northstar-digital-store/dist`, framework: Other, no build command).
- Tests: `python3 -m unittest discover -s tests` (run after building `dist/`).
