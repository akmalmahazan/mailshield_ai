// Scan button: show the loading state while the scan runs
document.getElementById("scan-form").addEventListener("submit", function () {
  var button = document.getElementById("scan-button");
  button.disabled = true;
  button.classList.add("is-scanning"); // the moving line along the bottom of the button
  button.querySelector(".btn-text").textContent = button.dataset.scanning;
  document.getElementById("moment").hidden = true;
  document.getElementById("scanning").hidden = false;
});