# Working in clima-peru

Use the pinned tools from `mise.toml`. Run `mise run check` before handing off
changes. Text on the site is plain Spanish. Code and documentation are English.

Two things live in two places and must agree:

- The slugs in `src/clima_peru/labels.py` with the names in `web/src/labels.ts`.
- The files that `src/clima_peru/site_data.py` writes with the types in
  `web/worker/data.ts`.

A page runs in the Worker first, so a component reads `window` and `document`
only in the apply step of an effect or in an event.

When a rule for choosing studies or checking findings changes, change
`web/src/pages/method.tsx` too, because it explains the rules to visitors. When
a message or an explanation changes, run `clima embed`, or the build stops. When
`reading/proof.py` changes, run `clima prove`: old readings must pass it too.

The data is in `data/`, which Git ignores, and `release.json` names the version
to pull. Do not edit a reading: write what is wrong in `corrections.json`. Never
change a `quote`: it is the study's own sentence, and the finding's id comes
from it.

`clima read`, `clima update`, `clima sample`, `clima repeat` and `clima answer`
spend model quota, so run them only when asked. `clima embed` costs a fraction
of a cent. `clima release` publishes for good.

A change to an instruction, a model or the form of an answer in `reading/` makes
every study due for that step and the ones after it. `clima read --dry-run` says
how many.

Do not copy texts from the IGP observatory that inspired this site. They are
signed work with no licence to reuse. See [docs/readme.md](docs/readme.md) for
the manual.
