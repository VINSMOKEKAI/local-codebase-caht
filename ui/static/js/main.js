document.addEventListener('DOMContentLoaded', function() {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const fileList = document.getElementById('fileList');
    const chatMessages = document.getElementById('chatMessages');
    const userInput = document.getElementById('userInput');
    const sendBtn = document.getElementById('sendBtn');

    // File Upload Handling
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.style.borderColor = '#3498db';
        dropZone.style.backgroundColor = '#f8f9fa';
    });

    dropZone.addEventListener('dragleave', (e) => {
        e.preventDefault();
        dropZone.style.borderColor = '#dcdde1';
        dropZone.style.backgroundColor = 'transparent';
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.style.borderColor = '#dcdde1';
        dropZone.style.backgroundColor = 'transparent';
        
        const files = e.dataTransfer.files;
        handleFiles(files);
    });

    fileInput.addEventListener('change', (e) => {
        handleFiles(e.target.files);
    });

    function handleFiles(files) {
        const formData = new FormData();
        Array.from(files).forEach(file => {
            formData.append('files', file);
            addFileToList(file.name);
        });

        // Upload files to server
        fetch('/upload', {
            method: 'POST',
            body: formData
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updateDocsCount(data.doc_count);
                markFilesSuccess();
                showMessage('System', 'Files processed successfully!', 'ai');
            } else {
                showMessage('System', 'Error processing files: ' + data.error, 'ai');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showMessage('System', 'Error uploading files', 'ai');
        });
    }

    function addFileToList(fileName) {
        const fileItem = document.createElement('div');
        fileItem.className = 'file-item';
        fileItem.innerHTML = `
            <i class="fas fa-file"></i>
            <span>${fileName}</span>
            <div class="file-status">Processing...</div>
        `;
        fileList.appendChild(fileItem);
    }

    function markFilesSuccess() {
        const items = document.querySelectorAll('.file-item');
        items.forEach(it => {
            it.classList.add('success');
            const status = it.querySelector('.file-status');
            if (status) status.textContent = 'Indexed';
        });
    }

    // Chat Functionality
    sendBtn.addEventListener('click', sendMessage);
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    function sendMessage() {
        const message = userInput.value.trim();
        if (!message) return;

        // Show user message
        showMessage('You', message, 'user');
        userInput.value = '';

        // Send to server and get response
        fetch('/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message: message })
        })
        .then(response => response.json())
        .then(data => {
            showMessage('Assistant', data.response, 'ai');
        })
        .catch(error => {
            console.error('Error:', error);
            showMessage('System', 'Error getting response', 'ai');
        });
    }

    function showMessage(sender, text, type) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${type}`;
        messageDiv.innerHTML = `
            <strong>${sender}:</strong>
            <p>${text}</p>
        `;
        chatMessages.appendChild(messageDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function updateDocsCount(count) {
        document.getElementById('docsCount').textContent = `${count} documents`;
    }

    // Fetch system info on load
    function fetchSystemInfo() {
        fetch('/system-info')
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    document.getElementById('docsCount').textContent = `${data.doc_count} documents`;
                    document.getElementById('modelStatus').textContent = data.model_status || 'active';
                }
            })
            .catch(err => console.debug('system-info error', err));
    }

    fetchSystemInfo();

    // Auto-resize textarea
    userInput.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = (this.scrollHeight) + 'px';
    });
});