# ClaimDesk ops app

The internal claims console: searchable queue, full claim detail, manual review updates and demo reset. On port 3001.

```bash
npm install
npm run dev      # http://localhost:3001
npm run lint && npm test && npm run build
```

The Vite dev server proxies `/api` to `http://localhost:8000`; set `VITE_API_PROXY_TARGET` to point elsewhere. In Docker, nginx serves the build and proxies `/api` to the backend service.

Internal notes are shown here and never in the customer app. Every saved update appends an audit event.
