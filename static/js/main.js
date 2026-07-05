/**
 * Athlete.K — shared front-end interactions.
 * Calculation logic lives entirely on the server (Flask + the
 * existing Python nutrition engine); this file only handles
 * small UI conveniences.
 */

document.addEventListener('DOMContentLoaded', () => {
  // Auto-dismiss flashed form-error alerts after a few seconds.
  const alertBox = document.querySelector('.ak-alert');
  if (alertBox) {
    setTimeout(() => {
      alertBox.style.transition = 'opacity 0.4s ease';
      alertBox.style.opacity = '0';
      setTimeout(() => alertBox.remove(), 400);
    }, 6000);
  }
});
