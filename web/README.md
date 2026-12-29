# CropXphere web app

The farmer picks a crop, adds a leaf photo, and sees the disease, severity and advice in English or Malayalam. Built with React, TypeScript and Vite. It can be installed on a phone.

**It runs on made-up sample answers until you connect a server.** The app says so on every screen and every result.

## Run it

You need Node.js 22.12 or newer.

```
cd web
npm install
npm run dev
```

Open the address it prints. To try it on a phone on the same Wi-Fi, run `npm run dev -- --host`.

| Command | What it does |
|---|---|
| `npm test` | Tests the main flow in both languages, and that doses stay hidden until reviewed |
| `npm run build` | Makes the finished app in `dist/` |
| `npx vite build --mode onefile` | Packs the app into one HTML file in `dist-preview/`, for sharing |

Installing the app on a phone needs an `https` address.

## Connect the real server

1. Build the FastAPI server to match [`docs/api-contract.md`](../docs/api-contract.md).
2. Copy `.env.example` to `.env.local` and set `VITE_API_URL`.
3. Restart `npm run dev`. The sample notice and sample buttons disappear by themselves.

## Where things are

| Path | What is in it |
|---|---|
| `src/App.tsx` | Which screen is showing, and the check from photo to result |
| `src/api/` | The answer format, the server calls and the sample answers |
| `src/i18n.ts` | Every word the app shows, in both languages |
| `src/components/` | One file per screen |
| `src/lib/` | Shrinking photos, past checks, reading aloud, the dose rule |

## Before real use

- A fluent Malayalam speaker must check `src/i18n.ts` and the disease names. Much of the text is a draft.
- An expert must review the advice. The general tips in `src/api/samples.ts` come from the design, not from an official source.
- Test "Listen" on real phones. Many have no Malayalam voice, and the app then shows a message instead of the button.
