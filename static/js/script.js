document.addEventListener('DOMContentLoaded', function () {
  const uploadInput = document.getElementById('resume-upload');
  if (uploadInput) {
    uploadInput.addEventListener('change', function () {
      const fileName = this.files && this.files[0] ? this.files[0].name : 'No file selected';
      const dropZone = this.closest('.drop-zone');
      if (dropZone) {
        const label = dropZone.querySelector('p');
        if (label) label.textContent = fileName;
      }
    });
  }

  const passwordInput = document.getElementById('password');
  const strengthText = document.querySelector('.strength-text');
  const strengthFill = document.querySelector('.strength-fill');
  if (passwordInput && strengthText && strengthFill) {
    passwordInput.addEventListener('input', function () {
      const value = this.value;
      let score = 0;
      if (value.length >= 8) score += 35;
      if (/[A-Z]/.test(value)) score += 20;
      if (/[0-9]/.test(value)) score += 20;
      if (/[^A-Za-z0-9]/.test(value)) score += 25;

      const width = Math.min(100, score);
      strengthFill.style.width = width + '%';
      if (width < 45) {
        strengthText.textContent = 'Weak';
        strengthText.style.color = '#EF4444';
      } else if (width < 75) {
        strengthText.textContent = 'Medium';
        strengthText.style.color = '#FFB020';
      } else {
        strengthText.textContent = 'Strong';
        strengthText.style.color = '#00B87A';
      }
    });
  }
});
