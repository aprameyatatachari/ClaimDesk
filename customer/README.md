# ClaimDesk customer app

The customer-facing side of ClaimDesk: policy lookup, claim filing and the public claim tracker. Mobile-first, on port 3000.

```bash
npm install
npm run dev      # http://localhost:3000
npm run lint && npm test && npm run build
```

The Vite dev server proxies `/api` to `http://localhost:8000`; set `VITE_API_PROXY_TARGET` to point elsewhere. In Docker, nginx serves the build and proxies `/api` to the backend service.

Routes: `/` (policy lookup), `/claims`, `/claims/new`, `/claims/:claimId`.
