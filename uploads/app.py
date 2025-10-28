import os
import logging
from pathlib import Path

from dotenv import load_dotenv
from pydantic import SecretStr

import chainlit as cl
from langchain_community.document_loaders import PyPDFLoader, UnstructuredHTMLLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings
from langchain_groq import ChatGroq
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

# -------------------------
# Setup Logging
# -------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# -------------------------
# Load Environment Variables
# -------------------------
load_dotenv()
GROQ_API_KEY = SecretStr(os.getenv("GROQ_API_KEY") or "")
if not GROQ_API_KEY.get_secret_value():
    logger.error("GROQ_API_KEY is missing in the .env file")
    raise ValueError("GROQ_API_KEY is required")

# -------------------------
# Configuration
# -------------------------
DOCS_DIR = "docs/"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
EMBEDDING_MODEL = "nomic-embed-text:v1.5"
LLM_MODEL = "llama-3.1-8b-instant"

# -------------------------
# Prompt Template
# -------------------------
prompt_template = PromptTemplate.from_template(
    """You are an assistant for question-answering tasks. Use the following pieces of retrieved context to answer the question.
    In a markdown format with details.
    If you don't know the answer, say that you don't know. Maximum three sentences.
    
    Context: {context}
    
    Question: {question}
    
    Answer: """
)

# -------------------------
# Document Loader
# -------------------------
def load_documents_from_dir(directory: str):
    """Load all supported documents from a directory."""
    documents = []
    doc_files = list(Path(directory).glob("*"))
    if not doc_files:
        logger.warning(f"No files found in {directory}")
        return documents

    for file_path in doc_files:
        try:
            if file_path.suffix == ".pdf":
                loader = PyPDFLoader(str(file_path))
            elif file_path.suffix == ".html":
                loader = UnstructuredHTMLLoader(str(file_path))
            elif file_path.suffix == ".txt":
                loader = TextLoader(str(file_path))
            else:
                logger.info(f"Skipping unsupported file: {file_path}")
                continue
            documents.extend(loader.load())
        except Exception as e:
            logger.error(f"Failed to load {file_path}: {e}")
    return documents

# -------------------------
# Helper Functions
# -------------------------
def split_documents(documents):
    """Split documents into chunks."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    return splitter.split_documents(documents)

def initialize_embeddings():
    """Initialize Ollama embeddings."""
    return OllamaEmbeddings(model=EMBEDDING_MODEL)

def initialize_vector_store(documents, embeddings):
    """Create a FAISS vector store from documents."""
    return FAISS.from_documents(documents, embeddings)

def initialize_llm(api_key):
    """Initialize Groq LLM."""
    return ChatGroq(model=LLM_MODEL, api_key=api_key)

def format_documents(docs):
    """Combine documents into a single string for QA context."""
    return "\n\n".join(doc.page_content for doc in docs)

# -------------------------
# Chainlit Event Handlers
# -------------------------
@cl.on_chat_start
async def start():
    """Initialize the Document Q&A system."""
    try:
        documents = load_documents_from_dir(DOCS_DIR)
        if not documents:
            await cl.Message(content=f"No documents found in {DOCS_DIR}. Please add files to proceed.").send()
            return

        logger.info(f"Loaded {len(documents)} documents")
        chunks = split_documents(documents)
        logger.info(f"Split into {len(chunks)} chunks")

        try:
            embeddings = initialize_embeddings()
            vector_store = initialize_vector_store(chunks, embeddings)
        except Exception as e:
            logger.error(f"Embeddings or vector store failed: {e}")
            await cl.Message(content="Failed to initialize embeddings or vector store.").send()
            return

        retriever = vector_store.as_retriever(search_kwargs={"k": 4})

        try:
            llm = initialize_llm(GROQ_API_KEY)
        except Exception as e:
            logger.error(f"LLM initialization failed: {e}")
            await cl.Message(content="Failed to initialize LLM. Check API key and network.").send()
            return

        # Create QA chain
        qa_chain = (
            {
                "context": retriever | format_documents,
                "question": RunnablePassthrough()
            }
            | prompt_template
            | llm
            | StrOutputParser()
        )

        # Store in user session
        cl.user_session.set("qa_chain", qa_chain)
        cl.user_session.set("retriever", retriever)

        logger.info("QA chain initialized and stored in session")
        await cl.Message(content="Document Q&A system is ready! Ask your question.").send()

    except Exception as e:
        logger.error(f"Error in on_chat_start: {e}")
        await cl.Message(content=f"Initialization failed: {e}").send()


@cl.on_message
async def handle_message(message: cl.Message):
    """Handle incoming messages and respond with QA results."""
    try:
        qa_chain = cl.user_session.get("qa_chain")
        retriever = cl.user_session.get("retriever")

        if qa_chain is None or retriever is None:
            logger.error("QA chain or retriever not initialized in session")
            await cl.Message(content="QA system not initialized. Please restart the session.").send()
            return

        # Query the QA system
        answer = qa_chain.invoke(message.content)
        source_docs = retriever.invoke(message.content)

        # Format source documents for response
        sources_text = "\n\n**Sources:**\n"
        for i, doc in enumerate(source_docs, 1):
            sources_text += f"{i}. {doc.metadata.get('source', 'Unknown')} (Page: {doc.metadata.get('page', 'N/A')})\n"

        await cl.Message(content=answer + sources_text).send()

    except Exception as e:
        logger.error(f"Error in handle_message: {e}")
        await cl.Message(content=f"Error processing query: {e}").send()

# -------------------------
# Main Entry Point
# -------------------------
if __name__ == "__main__":
    os.makedirs(DOCS_DIR, exist_ok=True)
    logger.info("Starting Chainlit app")
    print("Run the app using: chainlit run app.py")
