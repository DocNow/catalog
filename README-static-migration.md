# DocNow Catalog: static migration candidate
December 18, 2026

## Preview first
This package is an overlay for the existing DocNow/catalog Git repository.
It adds `docs/` (the complete prebuilt website) and `tools/build_static_catalog.py`.
It does not overwrite original Markdown files or Git history.

From the existing local clone:
  git switch -c catalog-static-2026
  unzip ~/Downloads/DocNow-catalog-static-2026-12-18.zip
  python3 -m http.server 8001 --bind 127.0.0.1 --directory docs

Visit http://127.0.0.1:8001/ and test search, date/subject filters and detail pages.
Stop the server with Control-C. Do not change DNS during review.

## Site architecture
Publish only docs/ using GitHub Pages after the candidate is reviewed. This
folder contains plain HTML, CSS, JavaScript, JSON and RSS. No Gatsby, React,
Netlify CMS, Google Analytics, Node installation or server-side code is needed.
The preview package includes .nojekyll and the intended CNAME. Keep Netlify live
until the GitHub Pages custom domain is configured and the DNS cutover verified.

All 144 current Markdown slugs and metadata fields used by the original
catalog UI were compared with the production Netlify ZIP. IDs are counted as
reported (7,705,235,114), not unique. All 144 record pages are generated, including
the most recently added Climate Change record. The checked-in Gatsby JSON was
outdated and was not used. Date display uses the underlying calendar date
rather than applying a browser timezone offset. Search is literal rather than
a regular expression. Detailed pages show every recorded date range.

The original Markdown records and their metadata remain in the Git repository,
including historical creator email fields and other fields not shown in the
original site. The new public JSON and HTML omit creator email fields and
redact an explicit email in one description; names and attribution are kept.
This reduces exposure in the new site, not in the public Git history or old
deployments. One remote image becomes an ordinary link, avoiding automatic
loading from a third party. The local image is retained. The 107-entry legacy
YAML export is retained unchanged for compatibility, not used for the new
catalog; the current export is data/datasets.json.

Both historical Tweet-ID CSV.GZ files match the production copy byte-for-byte.
Their paths in docs/data/datasets/ use the lowercase filenames in the Netlify
production archive. The two corresponding catalog entries now point to those
files rather than the old www.docnow.io/catalog/datasets/... paths. The main
site's old URLs may need separate redirects. The files contain Tweet IDs,
not full tweet text. External dataset links have not been checked for availability.

The original Gatsby files and package manifests are untouched by this overlay;
they are no longer used for publishing. After validation, decide whether to
remove the obsolete configuration, code and manifests from the working branch
(retaining them in Git history), and update the main README.

## Regeneration (optional)
The generated website is ready to publish. Rebuilding requires Python 3.9+,
PyYAML, lxml and Pandoc. From the repository root run:
  python3 tools/build_static_catalog.py . docs
Do not install the old Node dependencies. Preserve docs/assets/ as source
assets for the lightweight site. When removing old Gatsby files, keep
src/datasets/, src/images/, static/images/, static/data/datasets/ and
static/data/datasets.yml, which the generator reads.
If records are removed, clear previously generated dataset pages before
regenerating so obsolete HTML isn't published.

## Validation
Compared the complete set of slugs, counts, titles, creator names, subjects,
repositories and dates to the Netlify production JSON; no mismatches.
Checked every internal relative HTML link, all 144 RSS entries and both
CSV.GZ files. JavaScript syntax and filter/sort logic passed mock-DOM tests.
A real browser test was unavailable in the build environment; preview
manually before authorizing deployment. No live DNS or repository changes were made.
