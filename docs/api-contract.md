# API contract, version 1

What the web app sends to the server, and what the server sends back.
The same shapes are written in `api/schemas.py` for the server and `web/src/api/types.ts` for the app. If you change one, change all three, then run `python -m api.make_samples`. That saves the server's real answers for every case in `web/src/samples/answers.json`, which are also good examples to read.

## What differs from section 14 of the build spec

| Change | Why |
|---|---|
| `POST /predict` takes a required `crop` | The design asks the farmer for the crop, but the spec had nowhere to send it. |
| Names and advice come back in English **and** Malayalam | The farmer can switch language on the result without uploading the photo again. `lang` is no longer sent. |
| Diseases have a fixed `id` as well as a name | The app and the database need something that doesn't change when a translation is corrected. |
| `is_healthy` added | A healthy leaf is a normal `ok` result, and the app shows a different screen for it. |
| `cause_type` added | Two MangoLeafBD classes, Cutting Weevil and Gall Midge, are pest damage, not diseases. |
| `advice.review` added | The app hides doses until a named expert has reviewed them. |
| `sample` added | A made-up answer can never be mistaken for a real one. |
| `leaf_image`, `leaf_x`, `leaf_y` added | The farmer can see which part was taken as the leaf, and point at the leaf if it is wrong. |
| One error format | The app can explain what went wrong in either language. |
| The app doesn't call `GET /history` | See "History" below. |

## How the crop is used

1. The app shows the crops from `GET /classes`. The farmer must pick one. Nothing is picked in advance, because a wrong default would give a wrong diagnosis.
2. The server considers only the classes of that crop. This works whether you train one model per crop or one model for all crops. With one model, set the scores of other crops' classes aside **before** the softmax, and fit the temperature and threshold the same way.
3. The answer repeats the crop, and the app shows it above the disease name.

**Known limit:** if the farmer picks banana and photographs a mango leaf, the server can still give a confident banana answer. Test this with real photos before the demo. If it happens often, a combined model could compare its best crop with the chosen one and answer `uncertain`.

## `GET /health`

Says whether the server is awake and which model it runs.

```json
{ "status": "ok", "model_version": "string", "sample": false }
```

## `GET /classes`

Only list crops the loaded model was trained on. Tomato appears in the app by itself once it is listed here.

```json
{
  "sample": false,
  "crops": [
    {
      "id": "banana",
      "name": { "en": "Banana", "ml": "വാഴ" },
      "classes": [
        { "id": "banana_sigatoka", "name": { "en": "Sigatoka leaf spot", "ml": "…" }, "cause_type": "fungal", "is_healthy": false }
      ]
    }
  ]
}
```

`sample` is `true` while a stand-in model is running. The app then shows its sample notice and sample buttons.

**Class ids** are `<crop>_<dataset class name>`, in lower case with underscores:

- BananaLSD: `banana_cordana`, `banana_healthy`, `banana_pestalotiopsis`, `banana_sigatoka`
- MangoLeafBD: `mango_anthracnose`, `mango_bacterial_canker`, `mango_cutting_weevil`, `mango_die_back`, `mango_gall_midge`, `mango_healthy`, `mango_powdery_mildew`, `mango_sooty_mould`

Ask your reviewer to confirm the `cause_type` and the Malayalam name of every class. The ones in `kb/knowledge_base.json` are a first draft.

`cause_type` is one of `fungal`, `bacterial`, `viral`, `pest`, `nutrient`, `none`.

## `POST /predict`

Request, as `multipart/form-data`:

| Field | Required | Value |
|---|---|---|
| `image` | yes | JPG or PNG, at most 8 MB |
| `crop` | yes | a crop `id` from `GET /classes` |
| `leaf_x`, `leaf_y` | no | Where the farmer tapped the leaf, from 0 up to 1 across and down the photo. Send both or neither |
| `sample_answer` | no | Only for the stand-in model: the class `id` to answer, or `uncertain`. The app's sample buttons use it. A trained model ignores it |

The app shrinks photos to at most 1600 pixels on the long side and saves them again as JPG before sending. That also removes the GPS location. The server must still remove EXIF data itself, because other programs can call it.

Response, status 200:

```json
{
  "status": "ok",
  "sample": false,
  "model_version": "string",
  "crop": { "id": "banana", "name": { "en": "Banana", "ml": "വാഴ" } },
  "disease": {
    "id": "banana_sigatoka",
    "name": { "en": "Sigatoka leaf spot", "ml": "…" },
    "cause_type": "fungal",
    "is_healthy": false
  },
  "confidence": 0.88,
  "top3": [ { "id": "banana_sigatoka", "name": { "en": "…", "ml": "…" }, "confidence": 0.88 } ],
  "severity": { "level": "early", "lesion_area_pct": 6.0, "scale_confirmed": false },
  "leaf_image": "base64 PNG",
  "gradcam_image": "base64 PNG",
  "advice": {
    "organic":  [ { "text": { "en": "…", "ml": "…" }, "dose": null, "interval": null } ],
    "chemical": [ { "ingredient": "…", "dose": "…", "interval": "…", "notes": { "en": "…", "ml": "…" } } ],
    "safety":   [ { "en": "…", "ml": "…" } ],
    "source":   { "name": "…", "edition": "…", "page_or_url": "…" },
    "review":   { "reviewed_by": "…", "review_date": "YYYY-MM-DD" }
  }
}
```

### What is filled in for each case

| | Disease found | Healthy leaf | Not sure | Not a leaf |
|---|---|---|---|---|
| `status` | `ok` | `ok` | `uncertain` | `not_a_leaf` |
| `disease` | filled | filled, `is_healthy: true` | `null` | `null` |
| `confidence` | filled | filled | filled | `null` |
| `top3` | filled | filled | `[]` | `[]` |
| `severity` | filled, or `null` if it couldn't be measured | `null` | `null` | `null` |
| `leaf_image` | filled | `null` | `null` | `null` |
| `gradcam_image` | filled or `null` | `null` | `null` | `null` |
| `advice` | filled or `null` | `null` | `null` | `null` |

For "Not sure", the server must not send its guess. A farmer who sees a name may spray for it.

### Rules for single fields

- **`confidence`** is from 0 to 1, after temperature scaling. The app shows it as a percentage.
- **`leaf_image`** is dark over everything that was not taken as leaf and pink over the damage, on a transparent background. It is stretched over the whole photo. If it looks wrong, the app sends the photo again with `leaf_x` and `leaf_y`.
- **`gradcam_image`** is only the heat colours on a transparent background, not blended with the photo. It covers the whole photo, so the app stretches it over the picture. This matches `Resize(224, 224)`, which squeezes the whole photo and doesn't crop it.
- **`severity.scale_confirmed`** stays `false` until an agriculture expert confirms the bands for that crop. While it is `false`, the app says the bands are placeholders.
- **`advice.*.dose`** and **`interval`** are copied exactly from the official source, or `null`. Never write a guess, "TODO" or an empty string here.
- **`advice.review.reviewed_by`** is `null` until a named expert has reviewed the entry. While it is `null`, the server sends no chemicals and `null` for every dose. The app hides them in that case even if they are sent.
- **`advice.source`** is `null` until the advice has been copied from an official source.
- The advisory-only disclaimer is fixed text in the app, in both languages, so the server doesn't send it.

## Errors

Any status other than 200 has this body:

```json
{ "error": { "code": "file_too_large", "message": "For developers, in English" } }
```

| HTTP status | `code` | When |
|---|---|---|
| 400 | `invalid_image` | The file can't be opened as a picture |
| 413 | `file_too_large` | Over 8 MB |
| 415 | `unsupported_type` | Not JPG or PNG |
| 422 | `unknown_crop` | `crop` is missing or not in `GET /classes` |
| 422 | `invalid_point` | Only one of `leaf_x` and `leaf_y`, or a value outside 0 to 1 |
| 500 | `server_error` | Anything else |


## History

The app keeps past results in the browser on the farmer's own phone, without the photo. It doesn't call the server for them.

The app has no login, so `GET /history` from the build spec would show every farmer's checks to everyone. The server doesn't have it. The team reads the log on the server's own computer with `python -m api.log`.
