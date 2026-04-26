# AccelP3 Frontend

This is the Loveable-generated React + Vite frontend for the AccelP3 clinical trial planning workspace.

## What is already integrated

- `POST /api/qc`
  - Runs intake plus literature QC
- `POST /api/plan`
  - Starts the full planning workflow
- `GET /api/jobs/:id`
  - Polls workflow progress and returns human-readable messages

The frontend now uses live backend data instead of the original seed-only demo flow.

## Expected local setup

1. Start the Python backend demo server from the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_demo_server.ps1
```

2. In a separate terminal, run the frontend from this folder:

```powershell
npm install
npm run dev
```

3. Open the Vite development URL shown in the terminal.

## API routing

`vite.config.ts` includes a development proxy:

- `/api/*` -> `http://127.0.0.1:8010`

This means the frontend can call relative API paths during local development without manual CORS setup.
