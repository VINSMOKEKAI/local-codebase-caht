import os
from typing import List
from langchain_community.document_loaders import (
    TextLoader,
    PyPDFLoader,
    DirectoryLoader,
    PythonLoader
)
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

class FileProcessor:
    """Handles file processing and document creation for the RAG system."""
    
    def __init__(self, upload_dir: str = "uploads"):
        self.upload_dir = upload_dir
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len
        )
        os.makedirs(upload_dir, exist_ok=True)
    
    def process_file(self, file_path: str) -> List[Document]:
        """Process a single file and return documents."""
        _, ext = os.path.splitext(file_path)
        
        try:
            if ext.lower() == '.pdf':
                loader = PyPDFLoader(file_path)
            elif ext.lower() == '.py':
                loader = PythonLoader(file_path)
            else:  # Default to text loader for .txt and other text files
                loader = TextLoader(file_path)
            
            documents = loader.load()
            # Split documents into smaller chunks for better processing
            return self.text_splitter.split_documents(documents)
        
        except Exception as e:
            print(f"Error processing file {file_path}: {str(e)}")
            return []
    
    def process_directory(self, directory: str | None = None) -> List[Document]:
        """Process all supported files in a directory."""
        target_dir = directory if directory is not None else self.upload_dir
            
        all_documents = []
        
        # Process all files in directory
        for root, _, files in os.walk(target_dir):
            for file in files:
                file_path = os.path.join(root, file)
                _, ext = os.path.splitext(file_path)
                
                if ext.lower() in [".txt", ".pdf", ".py", ".md", ".json"]:
                    documents = self.process_file(file_path)
                    all_documents.extend(documents)
        
        return all_documents

    def save_file(self, file_content: bytes, filename: str) -> str:
        """Save an uploaded file to the upload directory."""
        file_path = os.path.join(self.upload_dir, filename)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        with open(file_path, 'wb') as f:
            f.write(file_content)
        
        return file_path