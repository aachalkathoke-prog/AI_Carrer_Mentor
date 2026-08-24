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

function togglePasswordVisibility(inputId, btn) {
  const input = document.getElementById(inputId);
  if (!input) return;
  if (input.type === 'password') {
    input.type = 'text';
    btn.innerHTML = `
      <svg width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
        <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path>
        <line x1="1" y1="1" x2="23" y2="23"></line>
      </svg>`;
  } else {
    input.type = 'password';
    btn.innerHTML = `
      <svg width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
        <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
        <circle cx="12" cy="12" r="3"></circle>
      </svg>`;
  }
}

function handleFormSubmit(form) {
  const btn = form.querySelector('button[type="submit"]');
  if (btn && !btn.disabled) {
    btn.disabled = true;
    btn.style.opacity = '0.75';
    btn.style.cursor = 'not-allowed';
    btn.textContent = 'AUTHENTICATING...';
  }
}

function openGoogleAuthModal(event) {
  if (event) event.preventDefault();
  const modal = document.getElementById('google-auth-modal');
  if (modal) {
    modal.style.display = 'flex';
    document.body.style.overflow = 'hidden';
  }
}

function closeGoogleAuthModal() {
  const modal = document.getElementById('google-auth-modal');
  if (modal) {
    modal.style.display = 'none';
    document.body.style.overflow = '';
  }
}

function closeGoogleModalOnOverlay(event) {
  if (event.target && event.target.id === 'google-auth-modal') {
    closeGoogleAuthModal();
  }
}

function toggleCustomGoogleAcc() {
  const wrap = document.getElementById('g-custom-wrap');
  if (wrap) {
    wrap.style.display = wrap.style.display === 'none' ? 'block' : 'none';
    if (wrap.style.display === 'block') {
      const input = wrap.querySelector('input[name="google_email"]');
      if (input) input.focus();
    }
  }
}


