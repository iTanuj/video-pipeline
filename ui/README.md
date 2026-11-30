# Studio UI

The dashboard for the video pipeline: video cards, script, package, approvals, usage and
file list. It reads the files in `productions/` and has one write action (approving a gate).

## Develop

```sh
npm install
npm run dev      # http://127.0.0.1:5173, proxies /api and /media to :8787
```

Start the API in another terminal from the repository root:

```sh
.venv/bin/python -m studio.web
```

## Build

```sh
npm run build    # writes dist/; the Python server serves it at http://127.0.0.1:8787
```
