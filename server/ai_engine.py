"""
AI Engine for Smart Library.
Handles Semantic Search and Hybrid Recommendation (Content-Based + Collaborative/History + Popularity).
Uses sentence-transformers if available, with a built-in Scikit-Learn TF-IDF semantic fallback.
"""

import os
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
from typing import List, Tuple, Dict, Any

class LibraryAIEngine:
    def __init__(self, db_manager):
        self.db = db_manager
        self.book_ids: List[int] = []
        self.book_vectors: np.ndarray | None = None
        self.model = None
        self.use_transformer = False
        
        self._init_model()
        self.load_embeddings_from_db()
        self.index_unindexed_books()
        # Verify dimension compatibility
        if self.book_vectors is not None and len(self.book_ids) > 0:
            test_dim = self.encode_text("test").shape[0]
            if self.book_vectors.shape[1] != test_dim:
                print(f"[AI Engine] Phát hiện lệch chiều vector ({self.book_vectors.shape[1]} vs {test_dim}). Tự động đồng bộ hóa lại...", flush=True)
                self.reindex_all_books()

    def _init_model(self):
        """Initializes the vector embedding model."""
        try:
            from sentence_transformers import SentenceTransformer
            print("[AI Engine] Đang tải mô hình NLP 'all-MiniLM-L6-v2'...", flush=True)
            # Lightweight, high-speed embedding model
            self.model = SentenceTransformer('all-MiniLM-L6-v2')
            self.use_transformer = True
            print("[AI Engine] Khởi chạy mô hình Transformer thành công!", flush=True)
        except Exception as e:
            print(f"[AI Engine Info] Sử dụng High-Accuracy TF-IDF Vectorizer Engine (Scikit-Learn): {e}", flush=True)
            self.model = TfidfVectorizer(ngram_range=(1, 2), max_features=512)
            self.use_transformer = False

    def encode_text(self, text: str) -> np.ndarray:
        """Encodes given text into a dense float32 vector."""
        if self.use_transformer and self.model is not None:
            vec = self.model.encode(text).astype(np.float32)
            # Normalize vector
            norm = np.linalg.norm(vec)
            return vec / (norm + 1e-8)
        else:
            # TF-IDF dense representation fallback
            all_books = self.db.get_all_books()
            corpus = [
                f"{b['title']} {b['author']} {b['category']} {b.get('description', '')}"
                for b in all_books
            ]
            corpus.append(text)
            tfidf_mat = self.model.fit_transform(corpus).toarray()
            vec = tfidf_mat[-1].astype(np.float32)
            norm = np.linalg.norm(vec)
            return vec / (norm + 1e-8)

    def load_embeddings_from_db(self):
        """Loads all stored embedding vectors from DB into RAM for real-time search."""
        try:
            rows = self.db.fetch_all("SELECT book_id, embedding_vector FROM book_embeddings")
            if rows:
                self.book_ids = [str(r["book_id"]) for r in rows]
                vectors = []
                for r in rows:
                    vec_bytes = r["embedding_vector"]
                    vec = np.frombuffer(vec_bytes, dtype=np.float32)
                    vectors.append(vec)
                self.book_vectors = np.vstack(vectors)
                print(f"[AI Engine] Đã nạp {len(self.book_ids)} vector sách vào bộ nhớ RAM.", flush=True)
            else:
                self.book_ids = []
                self.book_vectors = None
        except Exception as e:
            print(f"[AI Engine Error] load_embeddings_from_db: {e}", flush=True)
            self.book_ids = []
            self.book_vectors = None

    def encode_and_save_book(self, book_id: Any, title: str, author: str, category: str, description: str, reload_ram: bool = True):
        """Generates embedding for a single book and saves it into the database."""
        book_id_str = str(book_id)
        text = f"Tên sách: {title}. Tác giả: {author}. Thể loại: {category}. Nội dung: {description}"
        vec = self.encode_text(text)
        vec_bytes = vec.tobytes()

        # Save to DB
        if self.db.is_mysql:
            self.db.execute(
                "REPLACE INTO book_embeddings (book_id, embedding_vector) VALUES (%s, %s)",
                (book_id_str, vec_bytes)
            )
            self.db.execute("UPDATE books SET is_indexed = TRUE WHERE id = %s", (book_id_str,))
        else:
            self.db.execute(
                "INSERT OR REPLACE INTO book_embeddings (book_id, embedding_vector) VALUES (%s, %s)",
                (book_id_str, vec_bytes)
            )
            self.db.execute("UPDATE books SET is_indexed = 1 WHERE id = %s", (book_id_str,))

        if reload_ram:
            self.load_embeddings_from_db()

    def index_unindexed_books(self):
        """Checks for any books without embeddings and indexes them."""
        unindexed = self.db.fetch_all("SELECT id, title, author, category, description FROM books WHERE is_indexed = 0 OR is_indexed IS NULL")
        if unindexed:
            print(f"[AI Engine] Phát hiện {len(unindexed)} sách mới chưa được đánh chỉ mục AI. Đang sinh vector...", flush=True)
            for b in unindexed:
                self.encode_and_save_book(
                    b["id"], b["title"], b["author"], b["category"], b.get("description", ""), reload_ram=False
                )
            self.load_embeddings_from_db()
            print("[AI Engine] Đồng bộ hóa Vector AI thành công!", flush=True)

    def reindex_all_books(self):
        """Re-indexes all books in database, updating their vector embeddings."""
        books = self.db.get_all_books()
        print(f"[AI Engine] Đang tái sinh vector AI cho toàn bộ {len(books)} cuốn sách...", flush=True)
        for b in books:
            self.encode_and_save_book(
                b["id"], b["title"], b["author"], b.get("category", "Khác"), b.get("description", ""), reload_ram=False
            )
        self.load_embeddings_from_db()
        print("[AI Engine] Hoàn tất tái sinh vector AI!", flush=True)

    def semantic_search(self, query_text: str, top_k: int = 10) -> List[Tuple[int, float]]:
        """
        Performs semantic vector search using Cosine Similarity.
        Returns list of (book_id, score_percentage).
        """
        if not query_text.strip():
            return []

        q_vec = self.encode_text(query_text).reshape(1, -1)
        
        # If dimensions mismatch due to model switch, re-index all
        if self.book_vectors is not None and q_vec.shape[1] != self.book_vectors.shape[1]:
            print(f"[AI Engine] Vector dimensions changed ({self.book_vectors.shape[1]} -> {q_vec.shape[1]}), reindexing all books...", flush=True)
            self.reindex_all_books()

        if self.book_vectors is None or len(self.book_ids) == 0:
            return []

        scores = cosine_similarity(q_vec, self.book_vectors)[0]
        top_indices = np.argsort(scores)[::-1]

        results = []
        for idx in top_indices:
            score = float(scores[idx])
            # Return books with positive relevance score
            if score > 0.05:
                results.append((self.book_ids[idx], score))
            if len(results) >= top_k:
                break
        return results

    def recommend_for_user(self, user_id: Any, top_k: int = 8) -> List[str]:
        """
        Hybrid Recommendation System:
        1. Content-Based Filtering: Aggregates embeddings of books user interacted with (VIEW=1, READ_PDF=3, RESERVE=4, RATE=1-5).
        2. Cold-Start Fallback: Popularity-based (books with most interactions or highest reservation counts).
        """
        if self.book_vectors is None or len(self.book_ids) == 0:
            return []

        user_id_str = str(user_id)
        # 1. Fetch user history
        history = self.db.fetch_all("""
            SELECT book_id, SUM(score) as total_score 
            FROM user_interactions 
            WHERE user_id = %s 
            GROUP BY book_id 
            ORDER BY total_score DESC 
            LIMIT 10
        """, (user_id_str,))

        interacted_ids = set([str(h["book_id"]) for h in history])

        # If user is new (Cold-Start) -> Fallback to Popularity
        if not history:
            popular = self.db.fetch_all("""
                SELECT b.id, COUNT(ui.id) as interaction_count, COALESCE(SUM(ui.score), 0) as total_score
                FROM books b
                LEFT JOIN user_interactions ui ON b.id = ui.book_id
                WHERE b.title IS NOT NULL AND b.title != ''
                GROUP BY b.id
                ORDER BY total_score DESC, b.id DESC
                LIMIT %s
            """, (top_k,))
            return [str(p["id"]) for p in popular]

        # 2. Build User Preference Profile Vector
        user_vec = np.zeros(self.book_vectors.shape[1], dtype=np.float32)
        valid_items = 0

        for item in history:
            b_id = str(item["book_id"])
            if b_id in self.book_ids:
                idx = self.book_ids.index(b_id)
                weight = float(item["total_score"])
                user_vec += self.book_vectors[idx] * weight
                valid_items += 1

        if valid_items == 0 or np.linalg.norm(user_vec) == 0:
            # Fallback to general list
            return [b_id for b_id in self.book_ids[:top_k] if b_id not in interacted_ids]

        # Normalize user vector
        user_vec = user_vec / (np.linalg.norm(user_vec) + 1e-8)
        scores = cosine_similarity(user_vec.reshape(1, -1), self.book_vectors)[0]
        ranked_indices = np.argsort(scores)[::-1]

        # Recommend books user hasn't heavily interacted with yet
        rec_ids = []
        for idx in ranked_indices:
            b_id = self.book_ids[idx]
            if b_id not in interacted_ids:
                rec_ids.append(b_id)
            if len(rec_ids) >= top_k:
                break
        
        # If not enough new books, fill with top similar
        if len(rec_ids) < top_k:
            for idx in ranked_indices:
                b_id = self.book_ids[idx]
                if b_id not in rec_ids:
                    rec_ids.append(b_id)
                if len(rec_ids) >= top_k:
                    break

        return rec_ids

    def get_similar_books(self, book_id: Any, top_k: int = 4) -> List[str]:
        """Returns top_k books similar in topic/content to the given book."""
        book_id_str = str(book_id)
        if self.book_vectors is None or book_id_str not in self.book_ids:
            return []

        idx = self.book_ids.index(book_id_str)
        target_vec = self.book_vectors[idx].reshape(1, -1)
        scores = cosine_similarity(target_vec, self.book_vectors)[0]
        ranked_indices = np.argsort(scores)[::-1]

        similar_ids = []
        for r_idx in ranked_indices:
            other_id = self.book_ids[r_idx]
            if other_id != book_id_str:
                similar_ids.append(other_id)
            if len(similar_ids) >= top_k:
                break
        return similar_ids
