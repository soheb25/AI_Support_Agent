import os
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

_vector_store = None

def get_vector_store():
    """Initializes and caches the FAISS vector store with FAQ documents."""
    global _vector_store
    if _vector_store is not None:
        return _vector_store

    docs_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "faq_docs")
    
    if not os.path.exists(docs_dir) or not os.listdir(docs_dir):
        raise ValueError("FAQ documents directory is missing or empty.")

    loader = DirectoryLoader(docs_dir, glob="**/*.md", loader_cls=TextLoader, loader_kwargs={'encoding': 'utf-8'})
    documents = loader.load()

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    splits = text_splitter.split_documents(documents)

    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    
    _vector_store = FAISS.from_documents(splits, embeddings)
    
    return _vector_store
