import os
from dotenv import load_dotenv

from langchain_ollama import OllamaLLM
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_core.messages import AIMessage, HumanMessage

from rag import RAGSystem
from file_processor import FileProcessor
import shutil

# ============================================================
# Environment Setup
# ============================================================

# Load environment variables (e.g., model configurations or API keys)
load_dotenv()


# ============================================================
# Constants & Configurations
# ============================================================

SYSTEM_PROMPT = (
    "You are a helpful assistant. "
    "Respond to the user's questions based on the current conversation and prior history."
)

MODEL_NAME = "llama3:latest"
EMBEDDING_MODEL = "nomic-embed-text:v1.5"

COMMANDS = {
    "exit": ["/exit", "/quit"],
    "clear": ["/clear"],
    "history": ["/history"],
    "upload": ["/upload"],
    "process": ["/process"]
}

# ============================================================
# RAG prompt template
# ============================================================

# New SYSTEM_PROMPT for RAG
RAG_SYSTEM_PROMPT = (
    "You are a helpful assistant for code analysis. "
    "Use the following **context** to answer the user's question. "
    "If you cannot find the answer in the context, state that you don't know "
    "or that the information isn't available in the codebase. "
    "\n\n**Context:**\n{context}"
)


# ============================================================
# ChatSession Class — Handles Chat State & LLM Interaction
# ============================================================

class ChatSession:
    """
    Represents a user chat session.
    - Manages message history
    - Builds and invokes the LangChain LLM pipeline
    """

    def __init__(self):
        self.messages = []  # Stores conversation history as a list of {role, content}
        self.rag_system = RAGSystem(model_name=EMBEDDING_MODEL)
        self.file_processor = FileProcessor()
        
        # Initialize or load vectorstore
        self.data_dir = os.path.join(os.path.dirname(__file__), "data", "vectorstore")
        if os.path.exists(self.data_dir):
            self.rag_system.load_vectorstore(self.data_dir)
        else:
            from initialize_db import initialize_vectorstore
            vectorstore_path = initialize_vectorstore()
            self.rag_system.load_vectorstore(vectorstore_path)
        
        self.chain = self._build_chain()

    # -----------------------------
    # 🔧 Build the LLM Chain
    # -----------------------------

    def _build_chain(self):
        """Constructs the LangChain processing chain for chat."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", RAG_SYSTEM_PROMPT),
            MessagesPlaceholder(variable_name="chat_history"),
            ("user", "Question: {question}")
        ])

        llm = OllamaLLM(model=MODEL_NAME)
        parser = StrOutputParser()

        def get_context(input_dict):
            question = input_dict["question"]
            docs = self.rag_system.query_vectorstore(question)
            return self.rag_system.format_docs(docs)

        chain = (
            RunnablePassthrough.assign(
                chat_history=lambda x: self._convert_to_langchain_messages(x["messages"]),
                context=lambda x: get_context(x)
            )
            | prompt
            | llm
            | parser
        )
        
        return chain

    # -----------------------------
    # 🔄 Message Conversion Utility
    # -----------------------------
    @staticmethod
    def _convert_to_langchain_messages(messages):
        """Convert dict messages into LangChain message objects."""
        return [
            HumanMessage(content=msg["content"])
            if msg["role"] == "user"
            else AIMessage(content=msg["content"])
            for msg in messages
        ]

    # -----------------------------
    # 💬 Message Handling
    # -----------------------------
    def add_message(self, role, content):
        """Add a message (user or assistant) to the session history."""
        self.messages.append({"role": role, "content": content})

    def clear_history(self):
        """Clear all chat history."""
        self.messages = []
        print("✓ Chat history cleared.\n")

    def show_history(self):
        """Display the complete chat history."""
        if not self.messages:
            print("(No messages yet)\n")
            return

        print("\n" + "=" * 50)
        for i, msg in enumerate(self.messages, start=1):
            role = "You" if msg["role"] == "user" else "Assistant"
            print(f"{i}. {role}: {msg['content']}")
        print("=" * 50 + "\n")
        
    def upload_file(self, file_path: str):
        """Upload a file to the knowledge base."""
        if not os.path.exists(file_path):
            print(f"❌ File not found: {file_path}")
            return False
            
        try:
            # Copy file to uploads directory
            filename = os.path.basename(file_path)
            dest_path = os.path.join(self.file_processor.upload_dir, filename)
            shutil.copy2(file_path, dest_path)
            
            # Process the file
            documents = self.file_processor.process_file(dest_path)
            if documents:
                # Add to vectorstore
                self.rag_system.add_documents(documents)
                # Save updated vectorstore
                self.rag_system.save_vectorstore(self.data_dir)
                print(f"✓ Successfully processed and added {filename} to knowledge base")
                return True
            else:
                print(f"❌ No content could be extracted from {filename}")
                return False
                
        except Exception as e:
            print(f"❌ Error processing file: {str(e)}")
            return False
            
    def process_directory(self):
        """Process all files in the uploads directory."""
        try:
            documents = self.file_processor.process_directory()
            if documents:
                # Add to vectorstore
                self.rag_system.add_documents(documents)
                # Save updated vectorstore
                self.rag_system.save_vectorstore(self.data_dir)
                print(f"✓ Successfully processed all files in uploads directory")
                return True
            else:
                print("❌ No content could be extracted from files")
                return False
                
        except Exception as e:
            print(f"❌ Error processing directory: {str(e)}")
            return False

    # -----------------------------
    # 🧠 LLM Response Generation
    # -----------------------------
    def get_response(self, user_input):
        """Send user input to the LLM and get its response."""
        self.add_message("user", user_input)

        try:
            response = self.chain.invoke({
                "question": user_input,
                "messages": self.messages
            })
            self.add_message("assistant", response)
            return response

        except Exception as e:
            # Roll back the last user message if LLM fails
            self.messages.pop()
            raise Exception(f"LLM Error: {e}")


# ============================================================
# Utility Functions (UI + Command Handling)
# ============================================================

def print_welcome():
    """Display startup banner and available commands."""
    print("\n" + "=" * 50)
    print("🐘 Green Elephant Chat Terminal")
    print("=" * 50)
    print("Commands:")
    print("  /exit, /quit  - Exit the chat")
    print("  /clear        - Clear chat history")
    print("  /history      - Show chat history")
    print("  /upload       - Upload a file to the knowledge base")
    print("  /process      - Process all files in the uploads directory")
    print("=" * 50 + "\n")


def handle_command(command, session):
    """
    Process user-entered commands.
    Returns True if the program should exit.
    """
    parts = command.strip().split()
    cmd = parts[0].lower()

    if cmd in COMMANDS["exit"]:
        print("\n👋 Goodbye!\n")
        return True

    elif cmd in COMMANDS["clear"]:
        session.clear_history()

    elif cmd in COMMANDS["history"]:
        session.show_history()
        
    elif cmd in COMMANDS["upload"]:
        if len(parts) < 2:
            print("❌ Please provide a file path: /upload /path/to/file")
            return False
        file_path = " ".join(parts[1:])
        session.upload_file(file_path)
        
    elif cmd in COMMANDS["process"]:
        session.process_directory()

    return False


# ============================================================
# Main Application Loop
# ============================================================

def main():
    """Entry point — runs the interactive chat terminal."""
    print_welcome()
    session = ChatSession()

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n👋 Goodbye!\n")
            break

        if not user_input:
            continue  # Ignore blank input

        # Handle slash commands (/exit, /clear, etc.)
        if user_input.startswith("/"):
            if handle_command(user_input, session):
                break
            continue

        # Get AI response
        print("⏳ Thinking...", end="\r")
        try:
            response = session.get_response(user_input)
            print(" " * 30, end="\r")  # Clear "Thinking..." message
            print(f"\nAssistant: {response}\n")
        except Exception as e:
            print(" " * 30, end="\r")
            print(f"\n❌ Error: {e}\n")


# ============================================================
# Run
# ============================================================

if __name__ == "__main__":
    main()
