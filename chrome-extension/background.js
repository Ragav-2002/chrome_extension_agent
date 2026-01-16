chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === 'chat') {
        fetch('http://127.0.0.1:5000/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message: request.message }),
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            sendResponse(data);
        })
        .catch(error => {
            sendResponse({ error: 'Could not connect to the backend. Make sure the server is running on http://127.0.0.1:5000' });
        });
        return true; // Will respond asynchronously
    }
});