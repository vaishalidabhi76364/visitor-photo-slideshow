# AI interaction log

This log records representative prompts and review interactions used to build and inspect this coursework project. The two correction entries document mistakes caught during code review and the fixes applied.

## Prompt 1 – Requirements analysis
**Prompt:** “Design a visitor photo slideshow for an event venue. Visitors submit a name, multiple photos and explicit consent. Returning visitors should see and delete their earlier photos. Identify privacy, validation, retention and concurrency requirements.”

**Outcome:** Defined visitor UUID cookie, consent metadata, file limits, retention, deletion and slideshow behavior.

## Prompt 2 – Stack and architecture
**Prompt:** “Use only HTML, CSS, JavaScript, Python, Flask and SQLite. Propose a maintainable folder structure, routes, database schema and Mermaid architecture diagram.”

**Outcome:** Flask application factory, templates/static assets, SQLite `photos` table and documentation files.

## Prompt 3 – Upload security
**Prompt:** “Implement a secure Flask multipart upload. Allow JPEG, PNG and WebP, max 5 MB each and five files. Validate actual image content, generate filenames, resize to 1920px and strip EXIF.”

**Outcome:** Pillow decoding and re-encoding, server-generated UUID filenames, and request-level validation.

## Prompt 4 – Visitor identity and deletion
**Prompt:** “Use a random UUID in a long-lived HttpOnly cookie to associate uploads with a returning browser. Add a delete-my-photos action that only removes the current visitor's photos.”

**Outcome:** Visitor cookie and visitor-scoped deletion endpoint. Documentation explains that clearing cookies or switching devices loses this association.

## Prompt 5 – Slideshow updates
**Prompt:** “Create a shared display page that loops through uploaded images and updates when a new visitor uploads a photo, without requiring a manual refresh.”

**Outcome:** Browser slideshow timer plus a Server-Sent Events endpoint that signals photo-list changes.

## Prompt 6 – Automated tests
**Prompt:** “Write Flask unittest tests for upload, missing consent, listing, deletion and health check using a temporary SQLite database and generated test images.”

**Outcome:** Tests use an isolated temporary directory and Pillow-generated PNG image.

## Prompt 7 – AI mistake caught: trusting file extensions
**Initial AI suggestion (incorrect):** “Check that the uploaded filename ends in `.jpg`, `.png` or `.webp` and then save it.”

**How it was noticed:** During security review, a renamed executable or malformed file could pass an extension-only check. Browser-provided MIME types are also user-controlled.

**Fix:** The implementation decodes the file with Pillow and checks the detected image format against JPEG/PNG/WebP. It then re-encodes the image as JPEG and assigns a server-generated UUID filename.

## Prompt 8 – AI mistake caught: deleting by display name
**Initial AI suggestion (incorrect):** “Find and delete a visitor's photos by matching the submitted name.”

**How it was noticed:** Two different visitors can use the same name, and one visitor can change their display name. Name matching could delete another person's photos or fail to delete the correct ones.

**Fix:** The implementation associates every photo with a random visitor UUID stored in an HttpOnly cookie. The display name is only a caption; deletion filters by `visitor_id`.

## Review note
The AI log is a prepared project record for this starter implementation. If additional AI tools or prompts are used during later development, append the exact prompt, outcome, review finding and correction rather than claiming unperformed testing.
