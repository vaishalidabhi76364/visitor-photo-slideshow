import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from app import create_app


def make_image():
    stream = io.BytesIO()
    Image.new("RGB", (40, 30), "purple").save(stream, format="PNG")
    stream.seek(0)
    return stream


class VisitorSlideshowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        base = Path(self.temp.name)
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "DATABASE": str(base / "test.sqlite3"),
            "UPLOAD_FOLDER": str(base / "uploads"),
            "PHOTO_TTL_DAYS": 30,
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp.cleanup()

    def token(self):
        with self.client.session_transaction() as sess:
            return sess["csrf_token"]

    def test_upload_requires_consent(self):
        response = self.client.post("/upload", data={
            "csrf_token": self.token(), "name": "Test Visitor",
            "photos": (make_image(), "test.png")
        }, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 400)

    def test_upload_and_photo_list(self):
        response = self.client.post("/upload", data={
            "csrf_token": self.token(), "name": "Test Visitor", "consent": "on",
            "photos": (make_image(), "test.png")
        }, content_type="multipart/form-data", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        photos = self.client.get("/api/photos").get_json()
        self.assertEqual(len(photos), 1)
        self.assertEqual(photos[0]["name"], "Test Visitor")
        self.assertTrue(photos[0]["url"].endswith(".jpg"))

    def test_delete_my_photos(self):
        self.client.post("/upload", data={
            "csrf_token": self.token(), "name": "Test Visitor", "consent": "on",
            "photos": (make_image(), "test.png")
        }, content_type="multipart/form-data")
        response = self.client.post("/delete-my-photos", data={"csrf_token": self.token()})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get("/api/photos").get_json(), [])

    def test_health_endpoint(self):
        self.assertEqual(self.client.get("/health").get_json()["status"], "ok")


if __name__ == "__main__":
    unittest.main()
