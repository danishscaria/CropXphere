# CropXphere web app

The farmer picks a crop, adds a leaf photo, and sees the disease, severity and advice in English or Malayalam. Built with React, TypeScript and Vite. It can be installed on a phone.

The app gets everything from the server in `../api`. To run both, see the [main README](../README.md).

## Change the app

Keep `python start.py` running in one window. In a second one:

```
cd web
npm install
npm run dev
```

Open the address it prints. Changes to the code appear at once, and checks go to the running server.

| Command | What it does |
|---|---|
| `npm test` | Tests the main flow in both languages, and that doses stay hidden until reviewed |
| `npm run build` | Makes the finished app in `dist/`, which the server delivers |
| `npx vite build --mode onefile` | Packs the app into one HTML file in `dist-preview/`. It needs no server and shows saved answers |

## Where things are

| Path | What is in it |
|---|---|
| `src/App.tsx` | Which screen is showing, and the check from photo to result |
| `src/api/` | The answer format and the server calls |
| `src/samples/` | The drawn sample pictures and saved server answers |
| `src/i18n.ts` | Every word the app shows, in both languages |
| `src/components/` | One file per screen |
| `src/lib/` | Shrinking photos, past checks, reading aloud, the dose rule |

## Before real use

- A fluent Malayalam speaker must check `src/i18n.ts` and the disease names. Much of the text is a draft.
- An expert must review the advice. The safety tips in `kb/knowledge_base.json` come from the design, not from an official source.
- Test "Listen" on real phones. Many have no Malayalam voice, and the app then shows a message instead of the button.
