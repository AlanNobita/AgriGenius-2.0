from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename
import os
import uuid
from PyPDF2 import PdfReader

from chatbot.hybrid_retriever import get_retriever
from chatbot.rag import generate_answer

api_bp = Blueprint('api', __name__)


@api_bp.route('/query', methods=['POST'])
def query():
    data = request.get_json() or {}
    user_query = data.get('query')
    if not user_query:
        return jsonify({'error': 'Query is required'}), 400
    answer, contexts = generate_answer(user_query, top_k=4)
    return jsonify({'response': answer, 'contexts': contexts})


PDF_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'pdfs')
os.makedirs(PDF_DIR, exist_ok=True)


def extract_text_from_pdf(path: str) -> str:
    texts = []
    try:
        reader = PdfReader(path)
        for p in reader.pages:
            try:
                texts.append(p.extract_text() or "")
            except Exception:
                continue
    except Exception as e:
        print("PDF read error:", e)
    return "\n".join(texts)


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200):
    if not text:
        return []
    chunks = []
    i = 0
    L = len(text)
    while i < L:
        chunk = text[i: i + chunk_size]
        chunks.append(chunk)
        i += chunk_size - overlap
    return chunks


@api_bp.route('/api/upload_pdf', methods=['POST'])
def upload_pdf():
    if 'pdf' not in request.files:
        return jsonify({'error': 'no file'}), 400
    f = request.files['pdf']
    if f.filename == '':
        return jsonify({'error': 'empty filename'}), 400
    ext = os.path.splitext(f.filename)[1].lower()
    if ext != '.pdf':
        return jsonify({'error': 'only pdf allowed'}), 400
    fname = f"{uuid.uuid4().hex}_{secure_filename(f.filename)}"
    path = os.path.join(PDF_DIR, fname)
    f.save(path)
    text = extract_text_from_pdf(path)
    chunks = chunk_text(text)
    docs = []
    for i, ch in enumerate(chunks):
        docs.append({
            'id': f"{fname}__{i}",
            'text': ch,
            'meta': {'source': f.filename}
        })
    retriever = get_retriever()
    retriever.add_documents(docs)
    return jsonify({'status': 'ingested', 'chunks': len(chunks)})


@api_bp.route('/api/chat_rag', methods=['POST'])
def chat_rag():
    payload = request.get_json() or {}
    q = payload.get('query', '')
    if not q:
        return jsonify({'error': 'empty query'}), 400
    answer, contexts = generate_answer(q, top_k=4)
    return jsonify({'answer': answer, 'contexts': contexts})