/**
 * CDE-BIM Authentication
 * Manejo de login y autenticación
 */

document.addEventListener('DOMContentLoaded', () => {
    // Verificar si ya hay sesión activa
    const token = localStorage.getItem('cde_token');
    if (token) {
        window.location.href = '/dashboard';
        return;
    }

    const loginForm = document.getElementById('loginForm');
    const errorMessage = document.getElementById('errorMessage');
    const submitBtn = loginForm.querySelector('button[type="submit"]');
    const btnText = submitBtn.querySelector('.btn-text');
    const btnLoader = submitBtn.querySelector('.btn-loader');

    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        // Reset error
        errorMessage.style.display = 'none';
        
        // Get form data
        const email = document.getElementById('email').value;
        const password = document.getElementById('password').value;
        
        // Show loading
        btnText.style.display = 'none';
        btnLoader.style.display = 'inline-flex';
        submitBtn.disabled = true;
        
        try {
            const response = await fetch('/api/auth/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ email, password })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                // Save token and user data
                localStorage.setItem('cde_token', data.access_token);
                localStorage.setItem('cde_user', JSON.stringify(data.user));
                
                // Redirect to dashboard
                window.location.href = '/dashboard';
            } else {
                // Show error
                errorMessage.textContent = data.detail || 'Error al iniciar sesión';
                errorMessage.style.display = 'block';
            }
        } catch (error) {
            console.error('Login error:', error);
            errorMessage.textContent = 'Error de conexión. Por favor, intenta de nuevo.';
            errorMessage.style.display = 'block';
        } finally {
            // Hide loading
            btnText.style.display = 'inline';
            btnLoader.style.display = 'none';
            submitBtn.disabled = false;
        }
    });
});
