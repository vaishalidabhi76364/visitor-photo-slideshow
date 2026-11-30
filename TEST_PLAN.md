# Tests and test results

## Automated tests

Run:

```powershell
python -m unittest discover -s tests -v
```

The automated suite contains:

| Test | Expected result |
|---|---|
| `test_health_endpoint` | `/health` returns JSON status `ok` |
| `test_upload_requires_consent` | Upload without consent returns HTTP 400 |
| `test_upload_and_photo_list` | Valid image upload redirects and appears in `/api/photos` |
| `test_delete_my_photos` | Current visitor's photo is deleted and list becomes empty |

**Baseline status:** Tests are included but have not been executed in the user's environment. Run the command above and record the actual date, environment and pass/fail output here. Do not mark tests as passed until they have been run.

## Manual test plan

| # | Test | Steps | Expected result | Result |
|---:|---|---|---|---|
| 1 | Upload one image | Enter name, select one JPEG/PNG/WebP, check consent, upload | Success message; image appears on display | Not run |
| 2 | Consent required | Leave checkbox unticked and submit | HTTP 400 / validation error | Not run |
| 3 | File count | Select six images | Browser blocks selection; server also rejects more than five | Not run |
| 4 | File size | Upload an image larger than 5 MB | Rejected with clear message | Not run |
| 5 | Unsupported file | Rename a non-image file to `.jpg` and upload | Rejected by image decoder | Not run |
| 6 | Display update | Keep `/display` open and upload from another browser | New image appears without manual refresh | Not run |
| 7 | Returning visitor | Upload, refresh upload page in same browser, upload again | Both uploads belong to same visitor cookie | Not run |
| 8 | Delete | Click “Delete my photos” in same browser | All photos linked to that cookie disappear | Not run |
| 9 | Cookie loss | Clear browser cookies and upload again | New visitor identity is created; old photos are not linked | Not run |
| 10 | Expiration | Set a short TTL in a test environment and request `/api/photos` after expiry | Expired DB rows and files are removed | Not run |
| 11 | Concurrent upload cap | Send more than four simultaneous upload requests | Excess request receives HTTP 503 while capacity is full | Not run |
| 12 | Mobile layout | Open upload page on a phone-sized viewport | Form remains readable and usable | Not run |

## Operational checks

- Confirm the database and `instance/uploads` directory are writable.
- Confirm `.env` is not committed.
- In production, verify HTTPS is active so the visitor cookie receives the Secure attribute.
- Verify backups include both the SQLite database and image directory.
