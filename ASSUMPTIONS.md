# Assumptions

1. **Visitor identity:** A random UUID is stored in a one-year, HttpOnly, SameSite=Lax cookie. The visitor name is display-only and is not used to identify returning visitors. Clearing cookies or changing devices creates a new visitor identity.
2. **Consent:** Uploading requires an unticked checkbox. The database records the UTC consent timestamp and consent text version (`1.0`) for each photo.
3. **Public display:** The slideshow is intended for a venue-controlled screen. The visitor name and processed photo are public to anyone who can reach the display URL.
4. **Deletion:** “Delete my photos” removes all photos linked to the current browser's visitor UUID. It cannot find uploads made from a different browser/device after the cookie is lost.
5. **Retention:** Photos expire after 30 days by default. Cleanup is performed when `/api/photos` is requested or an upload occurs; a production deployment should also schedule cleanup independently.
6. **Image policy:** JPEG, PNG and WebP only; each original is limited to 5 MB; at most five photos per request. Pillow decodes the actual image, then converts and re-encodes it as JPEG at a maximum 1920-pixel edge. Re-encoding removes EXIF metadata.
7. **Storage:** SQLite stores metadata; processed images are stored on the local filesystem. SQLite uses WAL mode. The filesystem and database must be backed up together.
8. **Ordering:** Newly uploaded photos receive queue priority for 30 seconds after upload completion. The display sorts those active priority photos ahead of older photos, then returns to the normal newest-first loop. Slides change every seven seconds.
9. **Concurrency:** At most four upload handlers may run concurrently in one Python process. Further requests receive HTTP 503. The cap is process-local.
10. **Rate limiting:** A simple in-memory limit allows ten upload attempts per IP per minute. It is process-local and suitable for local/demo use, not a distributed production deployment.
11. **Deployment:** The project is developed for Python 3.10+ and local testing. Production use requires HTTPS, a strong secret, a production WSGI server, backups, monitoring, and privacy review.
12. **No accounts:** There is no login or admin account in this scope.
