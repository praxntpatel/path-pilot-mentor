import os
from typing import List
from pathlib import Path
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from app.core.config import settings

class RagPipeline:
    def __init__(self):
        # Using HuggingFaceEmbeddings with the same sentence-transformers model
        self.embedding = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        self.persist_directory = settings.CHROMA_DB_DIR
        self.vectorstore = None
        self._init_vectorstore()
        
    def _init_vectorstore(self):
        """Initializes Chroma vector store. Reuses database on disk if present."""
        os.makedirs(self.persist_directory, exist_ok=True)
        
        try:
            # Load existing
            self.vectorstore = Chroma(
                persist_directory=self.persist_directory,
                embedding_function=self.embedding
            )
            # Check if vectorstore is empty, if so, seed it with default guide
            # We check the size by doing a dummy search
            results = self.vectorstore.similarity_search("career", k=1)
            if not results:
                self._seed_default()
        except Exception:
            self._seed_default()

    def _seed_default(self):
        """Seeds the database with initial career guiding rules."""
        default_texts = [
            "Path Pilot helps students with career guidance and placement preparation.",
            "Students should build real-world coding projects to secure top placements.",
            "Consistency in problem-solving significantly improves programming and DSA skills.",
            "AI engineering requires solid foundations in Python, prompt engineering, and machine learning.",
            "Building a tailored resume increases selection chances for software roles.",
            "Students should practice DSA regularly on platforms like LeetCode or Hackerrank.",
            "Building projects increases practical understanding of theoretical concepts.",
            "Strong communication and mock interviews are critical for landing software roles."
        ]
        self.vectorstore = Chroma.from_texts(
            texts=default_texts,
            embedding=self.embedding,
            persist_directory=self.persist_directory
        )

    def add_document(self, file_path: str) -> int:
        """Parses, chunks, embeds, and indexes a PDF, TXT, or MD document into Chroma.
        
        Returns:
            int: The number of text chunks successfully added.
        """
        path = Path(file_path)
        content = ""
        
        if path.suffix.lower() == ".pdf":
            try:
                reader = PdfReader(file_path)
                for page in reader.pages:
                    text = page.extract_text()
                    if text:
                        content += text + "\n"
            except Exception as e:
                print(f"Error reading PDF {file_path}: {e}")
                return 0
        else:
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            except Exception as e:
                print(f"Error reading text file {file_path}: {e}")
                return 0
                
        if not content.strip():
            return 0
            
        # Split document into chunks
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=600,
            chunk_overlap=60
        )
        chunks = splitter.split_text(content)
        
        if chunks:
            self.vectorstore.add_texts(
                texts=chunks,
                metadatas=[{"source": path.name} for _ in chunks]
            )
            
        return len(chunks)

    def retrieve_context(self, query: str, k: int = 2) -> str:
        """Performs semantic search on Chroma and returns context with source attribution.
        
        Args:
            query: User's question or search prompt.
            k: Number of relevant text chunks to retrieve.
        """
        if not self.vectorstore:
            return ""
        
        try:
            docs = self.vectorstore.similarity_search_with_scores(query, k=k)
            
            if not docs:
                return ""
            
            context_parts = []
            for doc, score in docs:
                source = doc.metadata.get("source", "Knowledge Base") if doc.metadata else "Knowledge Base"
                relevance = f"(relevance: {score:.1%})"
                content = f"From {source} {relevance}:\n{doc.page_content}"
                context_parts.append(content)
            
            context = "\n\n".join(context_parts)
            return context
        except Exception as e:
            print(f"Error in RAG retrieval: {e}")
            return ""

# Global pipeline instance
rag_pipeline = RagPipeline()
