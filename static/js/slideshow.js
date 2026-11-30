const image = document.getElementById("slide-image");
const caption = document.getElementById("caption");
const emptyState = document.getElementById("empty-state");
const count = document.getElementById("slide-count");
let photos = [];
let index = 0;
let timer = null;
let currentPhotoId = null;

async function refreshPhotos() {
  try {
    const response = await fetch("/api/photos", { cache: "no-store" });
    if (!response.ok) throw new Error("Could not load photos");
    const incoming = await response.json();
    // For 30 seconds after upload, newly completed photos stay at the front of the queue.
    const now = Date.now();
    incoming.sort((a, b) => {
      const aPriority = Date.parse(a.priority_until) > now;
      const bPriority = Date.parse(b.priority_until) > now;
      if (aPriority !== bPriority) return aPriority ? -1 : 1;
      return Date.parse(b.created_at) - Date.parse(a.created_at);
    });
    // Keep the currently displayed photo where possible.
    const previousId = currentPhotoId;
    photos = incoming;
    if (!photos.length) {
      image.hidden = true; caption.hidden = true; emptyState.hidden = false;
      count.textContent = "Waiting for photos";
      currentPhotoId = null;
      return;
    }
    emptyState.hidden = true;
    count.textContent = `${photos.length} photo${photos.length === 1 ? "" : "s"} in the slideshow`;
    if (previousId) {
      const found = photos.findIndex(p => p.id === previousId);
      index = found >= 0 ? found : 0;
    } else index = 0;
    showPhoto(photos[index]);
  } catch (error) {
    console.error(error);
  }
}

function showPhoto(photo) {
  if (!photo) return;
  currentPhotoId = photo.id;
  image.src = photo.url;
  image.hidden = false;
  caption.textContent = photo.name;
  caption.hidden = false;
}

function nextPhoto() {
  if (!photos.length) return;
  index = (index + 1) % photos.length;
  showPhoto(photos[index]);
}

function startSlideshow() {
  if (timer) clearInterval(timer);
  timer = setInterval(nextPhoto, 7000);
}

refreshPhotos().then(startSlideshow);
const events = new EventSource("/events");
events.addEventListener("photos-changed", refreshPhotos);
events.onerror = () => console.info("Slideshow event stream reconnecting…");
