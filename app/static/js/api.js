// app/static/js/api.js
/**
 * Global wrapper for fetch requests to handle network errors cleanly.
 */
async function fetchAPI(endpoint, method = 'GET', body = null) {
    const options = {
        method: method,
        headers: { 'Content-Type': 'application/json' }
    };
    
    if (body) {
        options.body = JSON.stringify(body);
    }

    try {
        const response = await fetch(endpoint, options);
        
        // If unauthorized, force them back to the login screen
        if (response.status === 401) {
            window.location.href = '/api/auth/login';
            return null;
        }
        
        return await response.json();
    } catch (error) {
        console.error(`API Error on ${endpoint}:`, error);
        return { success: false, message: 'Server communication error.' };
    }
}