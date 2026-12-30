# Textbooks

The textbooks SICP JS and SICPy are written and built in [`sicp`](https://github.com/source-academy/sicp), which publishes them as static files at <https://sicp.sourceacademy.org>. The frontend shows them interactively at [`/sicpjs`](https://sourceacademy.org/sicpjs) and [`/sicpy`](https://sourceacademy.org/sicpy). It keeps no copy of their content: it fetches it from that site while running.

A push to `main` in `sicp` therefore changes what learners see, without a release of the frontend.

## What the frontend fetches

`json/` holds SICP JS and `json_py/` holds SICPy, with the same file names.

| File                  | Content                                                        |
| --------------------- | -------------------------------------------------------------- |
| `<section>.json`      | one section, such as `1.1.1.json`, as a tree of tagged nodes   |
| `toc.json`            | the table of contents                                          |
| `toc-navigation.json` | the previous and next section of each section                  |
| `searchData.json`     | what text search and index search look through, in the browser |

The sections refer to their figures by path, such as `img_javascript/ch1-Z-G-7.svg`, and the frontend loads those from the same site.

Treat these names and the shape of the JSON as an interface: a change in `sicp` needs the matching change in the frontend, and the two are deployed separately. Both books have five chapters, but the deployment of `sicp` can hold back the later chapters of a book (`SICP_PUBLISHED_CHAPTERS` in `.github/workflows/deploy-pages.yml`), so the list of sections can change. This is why the frontend fetches the table of contents and does not keep its own.

To use another copy of the files, for example one built locally, set `REACT_APP_SICPJS_BACKEND_URL` in the frontend; it applies to both books. [Developing `sicp`](https://github.com/source-academy/sicp/blob/main/docs/development.md) shows how to serve one.

## Other published files

The same site has the PDF editions, the side-by-side comparisons with the Scheme original, and an archive of the programs and a Markdown file of each book. The [`sicp` README](https://github.com/source-academy/sicp#readme) links them.

## The evaluators

`sicp` tests the programs of the books with [`js-slang`](https://github.com/source-academy/js-slang) and [`py-slang`](https://github.com/source-academy/py-slang), installed from npm. A new version reaches the books' tests when `sicp` updates its dependency.

---

Checked against `sicp` (`javascript/parseXmlJson.js`, `javascript/generateTocJson.js`, `javascript/search.ts`, `.github/workflows/deploy-pages.yml`) and `frontend` (`src/queryKeys/sicp.ts`, `src/features/textbook/navigationBar/autocomplete/query.ts`, `src/features/sicp/parser/ParseJson.tsx`).
