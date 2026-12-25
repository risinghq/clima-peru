# Working in clima-peru

Use the pinned tools from `mise.toml`. Run `mise run check` before handing off
changes. Text on the site is plain Spanish. Code and documentation are English.

Two things live in both halves and must agree: the slugs in
`src/clima_peru/labels.py` with the names in `web/src/labels.ts`, and the site
paths in `src/clima_peru/app.py` with the routes in `web/src/app.tsx`. When a
rule for choosing studies or checking findings changes, change
`web/src/pages/method.tsx` too, because it explains the rules to visitors.

`readings/` and `answers/` are published data. Never change a `quote`: it is the
study's own sentence, and the finding's id comes from it. `clima read` and
`clima answer` spend model quota, so run them only when asked.

Do not copy texts from the IGP observatory that inspired this site. They are
signed work with no licence to reuse. See [docs/readme.md](docs/readme.md) for
the manual.
