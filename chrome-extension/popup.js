document.addEventListener('DOMContentLoaded', function() {
    const chat = document.getElementById('chat');
    const messageInput = document.getElementById('message-input');
    const sendBtn = document.getElementById('send-btn');

    sendBtn.addEventListener('click', sendMessage);
    messageInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });

    function sendMessage() {
        const message = messageInput.value.trim();
        if (!message) return;

        addMessage('user', message);
        messageInput.value = '';

        chrome.runtime.sendMessage({ action: 'chat', message: message }, response => {
            if (chrome.runtime.lastError) {
                addMessage('agent', 'Error: Extension communication failed.');
                return;
            }

            if (response.response) {
                addMessage('agent', response.response);
            } else if (response.error) {
                addMessage('agent', 'Error: ' + response.error);
            }
        });
    }

    function addMessage(sender, text) {
        const messageDiv = document.createElement('div');
        messageDiv.className = 'message ' + sender;
        messageDiv.textContent = text;
        chat.appendChild(messageDiv);
        chat.scrollTop = chat.scrollHeight;
    }
});