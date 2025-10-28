import os
from langchain_core.documents import Document
from rag import RAGSystem

def initialize_vectorstore():
    """Initialize the vectorstore with sample documents."""
    # Create a data directory if it doesn't exist
    data_dir = "data"
    os.makedirs(data_dir, exist_ok=True)
    
    # Create some sample documents
    sample_docs = [
        Document(
            page_content="This is a sample document about AI and machine learning.",
            metadata={"source": "sample1.txt"}
        ),
        Document(
            page_content="RAG systems combine retrieval with generative AI for better responses.",
            metadata={"source": "sample2.txt"}
        ),
        Document(
            page_content="Language models can be enhanced with external knowledge through retrieval.",
            metadata={"source": "sample3.txt"}
        )
    ]
    
    # Initialize RAG system
    rag_system = RAGSystem()
    
    # Create vectorstore with sample documents
    rag_system.create_vectorstore(sample_docs)
    
    # Save the vectorstore
    rag_system.save_vectorstore(os.path.join(data_dir, "vectorstore"))
    
    return os.path.join(data_dir, "vectorstore")

if __name__ == "__main__":
    vectorstore_path = initialize_vectorstore()
    print(f"Vectorstore initialized and saved to: {vectorstore_path}")