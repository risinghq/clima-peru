# Deploy

One image holds the site, the API, the corpus and the language model. Building
it downloads the corpus:

```sh
docker build -t clima-peru .
docker run --rm -p 8000:8000 clima-peru
```

To download the studies again, pass a new value of `CORPUS_MONTH`:

```sh
docker build -t clima-peru --build-arg CORPUS_MONTH=2027-01 .
```

## Run it behind a Cloudflare tunnel

`deploy/compose.yml` runs the image beside a tunnel and publishes no port.

1. Clone the repository to `~/deploy/clima-peru`.
2. Create a tunnel whose public hostname points at `http://app:8000`.
3. Write `TUNNEL_TOKEN=...` to `~/.config/clima-peru/prod.env`, mode 600.
4. Copy the two `deploy/clima-peru-deploy` units to `~/.config/systemd/user`.
5. Run `loginctl enable-linger`, then
   `systemctl --user enable --now clima-peru-deploy.timer`.

The timer runs `deploy/deploy.sh` every five minutes. It rebuilds when `master`
has a new commit and at the start of each month, which brings in new studies.
The running site stays up when a build fails. To see why one failed:

```sh
journalctl --user -u clima-peru-deploy -n 50
```
