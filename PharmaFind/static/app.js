document.addEventListener("DOMContentLoaded", () => {
  const locationBtn = document.getElementById("locationBtn");
  const lat = document.getElementById("lat");
  const lng = document.getElementById("lng");
  const status = document.getElementById("locationStatus");

  if (locationBtn && navigator.geolocation) {
    locationBtn.addEventListener("click", () => {
      status.textContent = "Requesting your location…";
      navigator.geolocation.getCurrentPosition(
        (position) => {
          lat.value = position.coords.latitude;
          lng.value = position.coords.longitude;
          status.textContent = "Location ready. Search now to sort results by distance.";
        },
        () => {
          status.textContent = "Location permission was not granted. You can still search normally.";
        }
      );
    });
  }
});
