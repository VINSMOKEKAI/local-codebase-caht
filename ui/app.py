from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
import os
import sys

# Add parent directory to path to import RAG modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag import RAGSystem
from file_processor import FileProcessor

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = '../uploads'

# Initialize RAG system
rag_system = RAGSystem(model_name="nomic-embed-text:v1.5")
file_processor = FileProcessor()

# Load existing vectorstore if available
data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "vectorstore")
if os.path.exists(data_dir):
    rag_system.load_vectorstore(data_dir)

class ChatSession:
    def __init__(self):
        self.messages = []
    
    def add_message(self, role, content):
        self.messages.append({"role": role, "content": content})
    
    def get_context(self):
        return self.messages[-5:] if self.messages else []

# Store chat sessions
sessions = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'files' not in request.files:
        return jsonify({'success': False, 'error': 'No file part'})
    
    files = request.files.getlist('files')
    processed_docs = []
    
    try:
        for file in files:
            if file.filename:
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                os.makedirs(os.path.dirname(filepath), exist_ok=True)
                file.save(filepath)
                
                # Process the file
                docs = file_processor.process_file(filepath)
                processed_docs.extend(docs)
        
        if processed_docs:
            # Add to vectorstore
            rag_system.add_documents(processed_docs)
            # Save vectorstore
            rag_system.save_vectorstore(data_dir)
            
            return jsonify({
                'success': True,
                'doc_count': len(processed_docs)
            })
        
        return jsonify({
            'success': False,
            'error': 'No documents could be processed'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    if not data or 'message' not in data:
        return jsonify({'error': 'No message provided'})
    
    user_message = data['message']
    session_id = request.remote_addr
    
    if session_id not in sessions:
        sessions[session_id] = ChatSession()
    
    session = sessions[session_id]
    session.add_message("user", user_message)
    
    try:
        response = rag_system.query_chat(user_message, session.get_context())
        session.add_message("assistant", response)
        return jsonify({'response': response})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/system-info', methods=['GET'])
def system_info():
    try:
        doc_count = rag_system.get_document_count()
        return jsonify({
            'success': True,
            'doc_count': doc_count,
            'model_status': 'active'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

if __name__ == '__main__':
    app.run(debug=True, port=5000)