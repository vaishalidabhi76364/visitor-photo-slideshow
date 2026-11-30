# Architecture

## Stack choice

- **HTML:** semantic upload form and slideshow screen.
- **CSS:** responsive layout for visitor phones and a shared TV display.
- **JavaScript:** client-side file checks, upload progress using `XMLHttpRequest`, slideshow rotation, and automatic refresh through `EventSource`.
- **Python + Flask:** lightweight routing, validation, request handling, CSRF protection, and server-rendered templates.
- **SQLite:** durable photo metadata with WAL mode and indexes.
- **Pillow:** decode/validate images and re-encode them to remove metadata and standardize output.

This stack is intentionally small, easy to run locally, and suitable for a coursework prototype without a separate frontend build tool.

## Main flow

1. A visitor opens `/upload`. The server creates a random visitor UUID if the browser has no valid cookie and sets it as HttpOnly.
2. The visitor enters a display name, selects up to five photos, and explicitly checks consent.
3. Flask validates CSRF, rate limit, consent, name, file count, file size, and decoded image format. The upload semaphore caps concurrent handlers.
4. Pillow re-encodes each image as a resized JPEG. The app stores the image under a random UUID filename and inserts metadata into SQLite.
5. `/display` loads `/api/photos`; `/events` sends an SSE notification when the photo list changes.
6. Newly completed uploads receive a 30-second priority window. The browser places photos whose priority window is still active ahead of older photos, then cycles through the full list every seven seconds. A visitor can post to `/delete-my-photos` to delete all records and image files associated with the current cookie.
7. Expired records and files are removed during photo-list reads or uploads.

## Data model

### `photos`

| Column | Type | Description |
|---|---|---|
| `id` | TEXT primary key | Random UUID for a photo |
| `visitor_id` | TEXT | UUID from the visitor cookie |
| `visitor_name` | TEXT | Sanitized public display name |
| `filename` | TEXT unique | UUID-based processed image filename |
| `created_at` | TEXT | UTC upload completion timestamp |
| `expires_at` | TEXT | UTC expiry timestamp |
| `consent_at` | TEXT | UTC consent timestamp |
| `consent_version` | TEXT | Version of the consent wording |

A visitor can have many photos. The visitor UUID is not a database user account and is not exposed in the public API.

## Mermaid diagram

```mermaid
flowchart TD
    A[Visitor browser] -->|GET /upload| B[Flask application]
    B --> C[HttpOnly visitor UUID cookie]
    A -->|POST name photos consent| D[Validation and upload limit]
    D --> E[Pillow decode resize re-encode]
    E --> F[Processed JPEG files]
    E --> G[(SQLite WAL database)]
    F --> G
    H[TV browser /display] -->|GET /api/photos| B
    H -->|SSE /events| B
    B -->|photo metadata| H
    B -->|photos-changed event| H
    H --> I[Looping slideshow]
    A -->|POST /delete-my-photos| J[Delete visitor's DB rows and files]
    J --> G
    J --> F
```

## Routes

| Route | Method | Purpose |
|---|---|---|
| `/` | GET | Redirect to upload |
| `/upload` | GET | Visitor upload form |
| `/upload` | POST | Validate and save photos |
| `/display` | GET | Shared slideshow UI |
| `/api/photos` | GET | Active photo metadata |
| `/events` | GET | Server-Sent Events update stream |
| `/media/<filename>` | GET | Serve UUID-named processed JPEG |
| `/delete-my-photos` | POST | Delete current visitor's photos |
| `/health` | GET | Basic health check |

## Security and privacy controls

- Do not trust filename extensions or browser MIME types; decode image content.
- Limit file size/count and request size.
- Generate filenames server-side; never use user-supplied filenames for storage.
- Strip EXIF by decoding and re-encoding.
- Require explicit consent and record consent version/timestamp.
- Use CSRF tokens for state-changing forms.
- Use HttpOnly/SameSite visitor cookie; set Secure automatically when HTTPS is active.
- Keep database and upload folder outside the public static directory.
- Deploy behind HTTPS and a production WSGI server.
