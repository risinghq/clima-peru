# Deploy

The site is one Cloudflare Worker, `clima`, and the files in `web/dist`. The
[`Deploy`](../.github/workflows/deploy.yml) workflow publishes both when
`master` changes, after every check passes.

To publish from your machine:

```sh
mise run build
mise run deploy
```

The build calls no model and downloads no study. It writes three things:

- `web/dist`, the code and styles for the browser
- `web/build`, the Worker, which holds the pages too
- `web/dist/data`, the data of the API, from `readings/`, `answers/` and
  `vectors/`

## Credentials

| Variable                | Value                                       |
| ----------------------- | ------------------------------------------- |
| `CLOUDFLARE_API_TOKEN`  | A token that can edit Workers and the route |
| `CLOUDFLARE_ACCOUNT_ID` | The account of the Worker                   |

The workflow reads them from the secrets of the repository or its organization.
The Worker itself has no secrets.

## Pages that are already open

A Worker version serves only its own files. `mise run deploy` first copies the
files of the live release into `web/dist`, so a page opened before the deploy
still finds its code. It keeps one release back. It stops when the live site has
no `manifest.json`.

## Another address

Change `routes` and `account_id` in [`wrangler.jsonc`](../web/wrangler.jsonc),
and the address in
[`keep-last-release.ts`](../web/scripts/keep-last-release.ts). For the first
deploy there is no live release to copy, so run in `web`:

```sh
node_modules/.bin/wrangler deploy
```
