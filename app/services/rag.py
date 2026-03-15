import os
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.documents import Document
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from app.config import settings

# ✅ LOCAL embeddings — no API, no quota, no version issues
# Model downloads once (~90MB), then runs fully offline
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)

# Gemini only used for Q&A chat (text generation — free tier works fine)
llm = ChatGoogleGenerativeAI(
    model=settings.GEMINI_MODEL,  # from .env
    google_api_key=settings.GEMINI_API_KEY,
    temperature=0.3
)


def build_vectorstore(transcript: dict, session_id: str) -> Chroma:
    documents = []

    if transcript["segments"]:
        for seg in transcript["segments"]:
            doc = Document(
                page_content=seg["text"],
                metadata={
                    "start": seg["start"],
                    "end":   seg["end"],
                    "source": "meeting_transcript"
                }
            )
            documents.append(doc)
    else:
        doc = Document(
            page_content=transcript["full_text"],
            metadata={"source": "meeting_transcript", "start": 0, "end": 0}
        )
        documents.append(doc)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " "]
    )
    chunks = splitter.split_documents(documents)

    # Each session isolated
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=f"session_{session_id[:8]}",
    )
    return vectorstore


def ask_question(vectorstore: Chroma, question: str) -> dict:
    try:
        retriever = vectorstore.as_retriever(
            search_kwargs={"k": settings.TOP_K_RESULTS}
        )

        prompt = PromptTemplate.from_template("""
You are a helpful assistant answering questions about a meeting transcript.
Use ONLY the context below to answer.
If the answer is not in the context, say "I don't have that information from this meeting."
Be concise and direct.

Context: {context}

Question: {question}

Answer:""")

        def format_docs(docs):
            return "\n\n".join(doc.page_content for doc in docs)

        chain = (
            {"context": retriever | format_docs, "question": RunnablePassthrough()}
            | prompt
            | llm
            | StrOutputParser()
        )

        answer = chain.invoke(question)

        source_docs = retriever.invoke(question)
        sources = []
        for doc in source_docs:
            if "start" in doc.metadata:
                sources.append({
                    "start": doc.metadata["start"],
                    "end":   doc.metadata["end"],
                    "text":  doc.page_content[:100] + "..."
                })

        return {
            "success": True,
            "answer":  answer,
            "sources": sources
        }

    except Exception as e:
        return {
            "success": False,
            "error":   str(e),
            "answer":  "",
            "sources": []
        }