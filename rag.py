from typing import List, Dict, Optional
import faiss
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaEmbeddings, OllamaLLM
from langchain_core.documents import Document

class RAGSystem:
    """
    Handles Retrieval Augmented Generation (RAG) functionality.
    - Manages vector storage
    - Handles document retrieval
    - Provides context for LLM responses
    """

    def __init__(self, model_name: str = "nomic-embed-text:v1.5", chat_model: str = "llama3:latest"):
        """Initialize the RAG system with specified models."""
        # Initialize embeddings for document vectorization
        self.embeddings = OllamaEmbeddings(
            model=model_name,
            base_url="http://localhost:11434"  # Default Ollama server URL
        )
        
        # Initialize LLM for chat
        self.llm = OllamaLLM(
            model=chat_model,
            base_url="http://localhost:11434"
        )
        
        self.vectorstore = None

    def create_vectorstore(self, documents: List[Document]):
        """Create a FAISS vectorstore from the provided documents."""
        self.vectorstore = FAISS.from_documents(documents, self.embeddings)
        return self.vectorstore

    def load_vectorstore(self, persist_directory: str):
        """Load an existing FAISS vectorstore from disk."""
        self.vectorstore = FAISS.load_local(
            persist_directory, 
            self.embeddings,
            allow_dangerous_deserialization=True  # Only use with trusted data
        )
        return self.vectorstore

    def save_vectorstore(self, persist_directory: str):
        """Save the current vectorstore to disk."""
        if self.vectorstore:
            self.vectorstore.save_local(persist_directory)

    def get_retriever(self, k: int = 3):
        """Get a retriever interface to the vectorstore."""
        if not self.vectorstore:
            raise ValueError("Vectorstore not initialized. Please create or load a vectorstore first.")
        return self.vectorstore.as_retriever(search_kwargs={"k": k})

    @staticmethod
    def format_docs(docs: List[Document]) -> str:
        """Format a list of documents into a single string context."""
        return "\n\n".join(f"Document {i+1}:\n{doc.page_content}" for i, doc in enumerate(docs))

    def query_vectorstore(self, query: str, k: int = 3) -> List[Document]:
        """Query the vectorstore for relevant documents."""
        if not self.vectorstore:
            raise ValueError("Vectorstore not initialized. Please create or load a vectorstore first.")
        return self.vectorstore.similarity_search(query, k=k)

    def add_documents(self, documents: List[Document]):
        """Add new documents to the existing vectorstore."""
        if not self.vectorstore:
            return self.create_vectorstore(documents)
        self.vectorstore.add_documents(documents)
        return self.vectorstore

    def get_document_count(self) -> int:
        """Get the number of documents in the vectorstore."""
        if not self.vectorstore:
            return 0
        return len(self.vectorstore.index_to_docstore_id)

    def query_chat(self, query: str, chat_history: Optional[List[Dict[str, str]]] = None) -> str:
        """
        Query the RAG system with chat history context.
        Args:
            query: The user's question
            chat_history: List of previous messages in the format [{"role": "user"|"assistant", "content": str}]
        Returns:
            str: The AI's response
        """
        try:
            # Get relevant documents
            docs = self.query_vectorstore(query, k=3)
            retrieved_context = self.format_docs(docs)

            # Format chat history
            history_text = "No previous messages"
            if chat_history:
                history_lines = []
                for msg in chat_history:
                    role = "Human" if msg["role"] == "user" else "Assistant"
                    history_lines.append(f"{role}: {msg['content']}")
                history_text = "\n".join(history_lines)

            # Create complete prompt as a single string
            prompt = f"""Based on the following context and chat history, provide a helpful response:

Context:
{retrieved_context}

Chat History:
{history_text}

User Question: {query}"""

            # Get response from LLM
            response = self.llm.invoke(prompt)
            return str(response).strip() if response else "I apologize, but I couldn't generate a response."
            
        except Exception as e:
            return f"An error occurred: {str(e)}"
