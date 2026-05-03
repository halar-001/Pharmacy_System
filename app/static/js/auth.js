// app/static/js/auth.js
document.getElementById('loginForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button');
    const errorDiv = document.getElementById('loginError');
    btn.innerText = 'Authenticating...';
    btn.disabled = true;

    try {
        const res = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                username: document.getElementById('username').value,
                password: document.getElementById('password').value
            })
        });

        const data = await res.json();
        if (res.ok && data.success) {
            window.location.href = '/dashboard';
        } else {
            errorDiv.innerText = data.message || 'Invalid credentials.';
            errorDiv.style.display = 'block';
        }
    } catch (error) {
        errorDiv.innerText = 'Server error. Please try again.';
        errorDiv.style.display = 'block';
    } finally {
        if (errorDiv.style.display === 'block') {
            btn.innerText = 'Sign In';
            btn.disabled = false;
        }
    }
});