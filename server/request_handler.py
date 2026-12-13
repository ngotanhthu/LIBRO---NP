"""
Request Handler for Smart Library TCP Server.
Routes incoming JSON requests to Database and AI Engine operations.
Handles file uploads (covers, PDFs) via Base64 decoding.
"""

import os
import base64
import time
import datetime
from typing import Dict, Any

class RequestHandler:
    def __init__(self, db_manager, ai_engine):
        self.db = db_manager
        self.ai = ai_engine
        
        # Base paths for file storage
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.covers_dir = os.path.join(self.base_dir, "storage", "covers")
        self.pdfs_dir = os.path.join(self.base_dir, "storage", "pdfs")
        os.makedirs(self.covers_dir, exist_ok=True)
        os.makedirs(self.pdfs_dir, exist_ok=True)
        
        self._ensure_sample_files()

    def _ensure_sample_files(self):
        """Creates fallback sample PDF and cover if they don't exist."""
        # 1. Fallback cover
        default_cover = os.path.join(self.covers_dir, "default.jpg")
        if not os.path.exists(default_cover):
            try:
                from PIL import Image, ImageDraw, ImageFont
                img = Image.new('RGB', (300, 420), color=(37, 99, 235))
                draw = ImageDraw.Draw(img)
                draw.rectangle([(20, 20), (280, 400)], outline=(255, 255, 255), width=3)
                draw.text((45, 180), "SMART LIBRARY", fill=(255, 255, 255))
                draw.text((70, 220), "Book Cover", fill=(220, 230, 255))
                img.save(default_cover, format="JPEG")
            except Exception:
                # Minimal 1x1 jpeg fallback
                with open(default_cover, "wb") as f:
                    f.write(b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x01\x00`\x00`\x00\x00\xff\xdb\x00C\x00\x08\x06\x06\x07\x06\x05\x08\x07\x07\x07\t\t\x08\n\x0c\x14\r\x0c\x0b\x0b\x0c\x19\x12\x13\x0f\x14\x1d\x1a\x1f\x1e\x1d\x1a\x1c\x1c $.\' \",#\x1c\x1c(7),01444\x1f\'9=82<.342\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00\xff\xc4\x00\x1f\x00\x00\x01\x05\x01\x01\x01\x01\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x01\x02\x03\x04\x05\x06\x07\x08\t\n\x0b\xff\xda\x00\x08\x01\x01\x00\x00?\x00\xbf\x00\xff\xd9')

        # 2. Sample PDF
        default_pdf = os.path.join(self.pdfs_dir, "sample.pdf")
        if not os.path.exists(default_pdf):
            try:
                import fitz
                doc = fitz.open()
                # Page 1
                page1 = doc.new_page(width=595, height=842)
                page1.insert_text(
                    (72, 100), "THƯ VIỆN SỐ THÔNG MINH - SMART LIBRARY",
                    fontsize=20, color=(0.14, 0.38, 0.92)
                )
                page1.insert_text(
                    (72, 140), "ĐỒ ÁN CƠ SỞ 4 - HỆ THỐNG DESKTOP CLIENT / TCP SOCKET SERVER",
                    fontsize=12, color=(0.2, 0.2, 0.2)
                )
                page1.insert_text(
                    (72, 180), "TRÌNH ĐỌC SÁCH ĐIỆN TỬ PDF TÍCH HỢP TRỰC TIẾP TRÊN ỨNG DỤNG",
                    fontsize=14, color=(0.1, 0.1, 0.1)
                )
                page1.insert_text(
                    (72, 230),
                    "Chào mừng bạn đến với bản xem trước điện tử của cuốn sách!\n\n"
                    "Trình đọc này được tích hợp trực tiếp bằng thư viện PyMuPDF (fitz),\n"
                    "cho phép giải mã và hiển thị vector/bitmap sắc nét với tốc độ cực cao.\n\n"
                    "Các tính năng chính trên thanh công cụ:\n"
                    "- Chuyển trang: Trang trước / Trang sau / Nhảy đến trang bất kỳ\n"
                    "- Phóng to / Thu nhỏ: Zoom in, Zoom out hoặc căn vừa độ rộng cửa sổ\n"
                    "- Tự động ghi nhận lịch sử đọc (+3 điểm tương tác cho Lõi AI Recommender)\n\n"
                    "Vui lòng nhấn 'Trang sau' để xem tiếp mục lục và nội dung trích đoạn.",
                    fontsize=11, color=(0.25, 0.25, 0.25)
                )
                
                # Page 2
                page2 = doc.new_page(width=595, height=842)
                page2.insert_text((72, 100), "CHƯƠNG 1: TỔNG QUAN KIẾN TRÚC HỆ THỐNG", fontsize=16, color=(0.14, 0.38, 0.92))
                page2.insert_text(
                    (72, 140),
                    "1. Giao thức Mạng Socket TCP/IP:\n"
                    "Giao thức vận chuyển dữ liệu ở tầng Transport layer. Gói tin được thiết kế theo\n"
                    "chuẩn công nghiệp: 4-byte Big-Endian Length Header + JSON Payload, loại bỏ hoàn toàn\n"
                    "hiện tượng dính gói (packet sticking) hoặc phân mảnh gói tin.\n\n"
                    "2. Cơ sở Dữ liệu & Quản lý Xung đột Đồng thời (Concurrency Control):\n"
                    "Khi nhiều độc giả cùng đặt mượn 1 cuốn sách có số lượng tồn kho giới hạn,\n"
                    "Server sử dụng Transaction cấp cao kết hợp khóa dòng 'SELECT ... FOR UPDATE'.\n"
                    "Đảm bảo kho sách không bao giờ bị âm hoặc sai lệch số liệu.\n\n"
                    "3. Lõi Trí tuệ Nhân tạo Đa nhiệm:\n"
                    "- Tìm kiếm ngữ nghĩa (Semantic Search) qua mô hình Transformer & Cosine Similarity.\n"
                    "- Đề xuất sách cá nhân hóa Hybrid (Content-Based + Collaborative Filtering).",
                    fontsize=11, color=(0.25, 0.25, 0.25)
                )
                doc.save(default_pdf)
                doc.close()
            except Exception as e:
                print(f"[Request Handler Info] Tạo PDF mẫu: {e}")

    def handle(self, req: Dict[str, Any]) -> Dict[str, Any]:
        """Main routing function for all client requests."""
        if not isinstance(req, dict):
            return {"status": "ERROR", "message": "Gói tin không đúng định dạng JSON!"}

        action = req.get("action")
        try:
            if action == "LOGIN":
                return self._handle_login(req)
            elif action == "REGISTER":
                return self._handle_register(req)
            elif action == "GET_HOME_DATA":
                return self._handle_get_home_data(req)
            elif action == "SEMANTIC_SEARCH":
                return self._handle_semantic_search(req)
            elif action == "KEYWORD_SEARCH":
                return self._handle_keyword_search(req)
            elif action == "GET_BOOK_DETAIL":
                return self._handle_get_book_detail(req)
            elif action == "RESERVE_BOOK":
                return self._handle_reserve_book(req)
            elif action == "RATE_BOOK":
                return self._handle_rate_book(req)
            elif action == "LOG_INTERACTION":
                return self._handle_log_interaction(req)
            elif action == "GET_PDF":
                return self._handle_get_pdf(req)
            elif action == "GET_COVER":
                return self._handle_get_cover(req)
            elif action == "ADD_BOOK":
                return self._handle_add_book(req)
            elif action == "GET_RESERVATIONS":
                return self._handle_get_reservations(req)
            elif action == "UPDATE_RESERVATION_STATUS":
                return self._handle_update_reservation_status(req)
            elif action == "DELETE_BOOK":
                return self._handle_delete_book(req)
            elif action == "TOGGLE_FAVORITE":
                return self._handle_toggle_favorite(req)
            elif action == "GET_USER_FAVORITES":
                return self._handle_get_user_favorites(req)
            elif action == "GET_USER_LOANS":
                return self._handle_get_user_loans(req)
            elif action == "RETURN_BOOK":
                return self._handle_return_book(req)
            elif action == "CANCEL_RESERVATION":
                return self._handle_cancel_reservation(req)
            elif action == "GET_USER_ACTIVITY":
                return self._handle_get_user_activity(req)
            elif action == "GET_CURATED_COLLECTIONS":
                return self._handle_get_curated_collections(req)
            elif action == "GET_ADMIN_STATS":
                return self._handle_get_admin_stats(req)
            elif action == "GET_ALL_READERS":
                return self._handle_get_all_readers(req)
            elif action == "UPDATE_BOOK":
                return self._handle_update_book(req)
            elif action == "TOGGLE_USER_STATUS":
                return self._handle_toggle_user_status(req)
            elif action == "REINDEX_AI":
                return self._handle_reindex_ai(req)
            elif action == "GET_ALL_BOOKS":
                return self._handle_get_all_books(req)
            elif action == "ADD_BOOK":
                return self._handle_add_book(req)
            elif action == "UPDATE_PROFILE":
                return self._handle_update_profile(req)
            else:
                return {"status": "ERROR", "message": f"Hành động '{action}' không được hỗ trợ!"}
        except Exception as e:
            print(f"[Request Handler Error] Error processing action '{action}': {e}")
            return {"status": "ERROR", "message": f"Lỗi xử lý nghiệp vụ trên Server: {str(e)}"}

    def _handle_login(self, req: Dict[str, Any]) -> Dict[str, Any]:
        username = req.get("username", "").strip()
        password = req.get("password", "").strip()
        if not username or not password:
            return {"status": "ERROR", "message": "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu!"}
        
        user = self.db.authenticate_user(username, password)
        if user:
            return {"status": "OK", "user": user, "message": f"Đăng nhập thành công! Chào mừng {user['full_name']}."}
        else:
            return {"status": "ERROR", "message": "Sai tên đăng nhập hoặc mật khẩu!"}

    def _handle_register(self, req: Dict[str, Any]) -> Dict[str, Any]:
        username = req.get("username", "").strip()
        password = req.get("password", "").strip()
        full_name = req.get("full_name", "").strip() or username
        role = req.get("role", "READER")
        
        if not username or not password:
            return {"status": "ERROR", "message": "Vui lòng nhập đầy đủ thông tin!"}
        
        success, msg = self.db.register_user(username, password, full_name, role)
        return {"status": "OK" if success else "ERROR", "message": msg}

    def _handle_get_home_data(self, req: Dict[str, Any]) -> Dict[str, Any]:
        user_id = req.get("user_id")
        category = req.get("category", "Tất cả")
        
        # 1. AI Recommendation for this user
        rec_ids = []
        if user_id:
            rec_ids = self.ai.recommend_for_user(user_id, top_k=6)
        
        recommended_books = []
        if rec_ids:
            recommended_books = self.db.get_books_by_ids(rec_ids)
        
        # 2. General catalog filtered by category
        all_books = self.db.get_all_books(category=category)
        categories = self.db.get_categories()
        
        return {
            "status": "OK",
            "recommended_books": recommended_books,
            "all_books": all_books,
            "categories": categories
        }

    def _handle_semantic_search(self, req: Dict[str, Any]) -> Dict[str, Any]:
        query = req.get("query", "").strip()
        top_k = req.get("top_k", 10)
        user_id = req.get("user_id")
        
        matches = self.ai.semantic_search(query, top_k=top_k)
        if not matches:
            return {"status": "OK", "books": [], "scores": {}, "message": "Không tìm thấy sách phù hợp với mô tả ngữ nghĩa!"}
        
        book_ids = [m[0] for m in matches]
        score_dict = {m[0]: round(m[1] * 100, 1) for m in matches}
        books = self.db.get_books_by_ids(book_ids)
        
        # Attach similarity score directly to each book item
        for b in books:
            b["similarity_score"] = score_dict.get(b["id"], 0.0)

        # Log search interaction if user is logged in
        if user_id and books:
            self.db.log_interaction(user_id, books[0]["id"], "VIEW", 1.0)

        return {"status": "OK", "books": books, "scores": score_dict}

    def _handle_keyword_search(self, req: Dict[str, Any]) -> Dict[str, Any]:
        keyword = req.get("keyword", "").strip()
        category = req.get("category")
        books = self.db.get_all_books(search_keyword=keyword, category=category)
        return {"status": "OK", "books": books}

    def _handle_get_book_detail(self, req: Dict[str, Any]) -> Dict[str, Any]:
        book_id = req.get("book_id")
        user_id = req.get("user_id")
        
        book = self.db.get_book_by_id(book_id)
        if not book:
            return {"status": "ERROR", "message": "Không tìm thấy cuốn sách này!"}
            
        # Log view interaction (+1 point)
        if user_id:
            self.db.log_interaction(user_id, book_id, "VIEW", 1.0)
            
        # Get AI similar books
        similar_ids = self.ai.get_similar_books(book_id, top_k=4)
        similar_books = self.db.get_books_by_ids(similar_ids)

        # Check if user has favorited this book
        is_fav = False
        if user_id:
            is_fav = self.db.is_book_favorite(user_id, book_id)

        reviews = self.db.get_book_reviews(book_id)
        
        return {
            "status": "OK",
            "book": book,
            "similar_books": similar_books,
            "is_favorite": is_fav,
            "reviews": reviews
        }

    def _handle_reserve_book(self, req: Dict[str, Any]) -> Dict[str, Any]:
        user_id = req.get("user_id")
        book_id = req.get("book_id")
        days = int(req.get("days", 7))
        
        if not user_id or not book_id:
            return {"status": "ERROR", "message": "Thông tin đặt sách không hợp lệ!"}
            
        # Safe transaction reservation with FOR UPDATE lock
        success, msg, loan_id = self.db.reserve_book_safe(user_id, book_id, days=days)
        if success:
            # High reward interaction (+4 points) for AI profile
            self.db.log_interaction(user_id, book_id, "RESERVE", 4.0)
            self.db.create_notification(
                user_id,
                "Xác nhận đặt mượn sách LIBRO",
                f"Phiếu mượn {loan_id}: {msg}"
            )
            
        return {
            "status": "OK" if success else "ERROR",
            "message": msg,
            "loan_id": loan_id,
            "notification_sent": success
        }

    def _handle_rate_book(self, req: Dict[str, Any]) -> Dict[str, Any]:
        user_id = req.get("user_id")
        book_id = req.get("book_id")
        rating = float(req.get("rating", 5.0))
        comment = (req.get("comment") or "").strip()

        if comment and user_id and book_id:
            self.db.add_book_review(user_id, book_id, rating, comment)
        elif user_id and book_id:
            self.db.log_interaction(user_id, book_id, "RATE", rating)

        reviews = self.db.get_book_reviews(book_id) if book_id else []
        return {
            "status": "OK",
            "message": f"Cảm ơn bạn đã đánh giá {rating:.0f} sao! AI đã cập nhật sở thích của bạn.",
            "reviews": reviews
        }

    def _handle_log_interaction(self, req: Dict[str, Any]) -> Dict[str, Any]:
        user_id = req.get("user_id")
        book_id = req.get("book_id")
        action_type = req.get("action_type", "VIEW")
        score = float(req.get("score", 1.0))
        
        if user_id and book_id:
            self.db.log_interaction(user_id, book_id, action_type, score)
        return {"status": "OK"}

    def _handle_get_pdf(self, req: Dict[str, Any]) -> Dict[str, Any]:
        book_id = req.get("book_id")
        user_id = req.get("user_id")
        book = self.db.get_book_by_id(book_id)
        
        # Log reading interaction (+3 points)
        if user_id and book_id:
            self.db.log_interaction(user_id, book_id, "READ_PDF", 3.0)
            
        pdf_path = None
        if book and book.get("pdf_path"):
            candidate = os.path.join(self.base_dir, book["pdf_path"])
            if os.path.exists(candidate):
                pdf_path = candidate

        if pdf_path and os.path.exists(pdf_path):
            with open(pdf_path, "rb") as f:
                pdf_bytes = f.read()
            b64 = base64.b64encode(pdf_bytes).decode('utf-8')
            return {
                "status": "OK",
                "pdf_base64": b64,
                "filename": os.path.basename(pdf_path)
            }

        # If book has an external pdf_url, return it directly instead of overriding with sample.pdf
        pdf_url = (book.get("pdf_url") or "").strip() if book else ""
        if pdf_url:
            if pdf_url.startswith("https2://"):
                pdf_url = "https://" + pdf_url[len("https2://"):]
            return {
                "status": "OK",
                "pdf_url": pdf_url
            }

        # Fallback to sample.pdf only when no local file and no pdf_url exist
        sample_path = os.path.join(self.pdfs_dir, "sample.pdf")
        if not os.path.exists(sample_path):
            return {"status": "ERROR", "message": "Tệp PDF chưa khả dụng cho cuốn sách này."}
            
        with open(sample_path, "rb") as f:
            pdf_bytes = f.read()
            
        b64 = base64.b64encode(pdf_bytes).decode('utf-8')
        return {
            "status": "OK",
            "pdf_base64": b64,
            "filename": os.path.basename(sample_path),
            "is_sample": True
        }

    def _handle_get_cover(self, req: Dict[str, Any]) -> Dict[str, Any]:
        cover_path = req.get("cover_path")
        full_path = None
        if cover_path:
            candidate = os.path.join(self.base_dir, cover_path)
            if os.path.exists(candidate):
                full_path = candidate
        
        if not full_path or not os.path.exists(full_path):
            full_path = os.path.join(self.covers_dir, "default.jpg")

        if os.path.exists(full_path):
            with open(full_path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode('utf-8')
            return {"status": "OK", "cover_base64": b64}
        return {"status": "ERROR", "message": "Không tìm thấy ảnh bìa"}

    def _handle_add_book(self, req: Dict[str, Any]) -> Dict[str, Any]:
        title = req.get("title", "").strip()
        author = req.get("author", "").strip()
        category = req.get("category", "Khác").strip()
        description = req.get("description", "").strip()
        quantity = int(req.get("quantity", 5))

        if not title or not author:
            return {"status": "ERROR", "message": "Tên sách và tác giả không được để trống!"}

        timestamp = int(time.time())
        
        # 1. Process Cover Image
        cover_b64 = req.get("cover_base64")
        cover_rel_path = "storage/covers/default.jpg"
        if cover_b64:
            cover_filename = f"cover_{timestamp}.jpg"
            cover_full_path = os.path.join(self.covers_dir, cover_filename)
            with open(cover_full_path, "wb") as f:
                f.write(base64.b64decode(cover_b64))
            cover_rel_path = f"storage/covers/{cover_filename}"

        # 2. Process PDF File
        pdf_b64 = req.get("pdf_base64")
        pdf_rel_path = None
        if pdf_b64:
            pdf_filename = f"book_{timestamp}.pdf"
            pdf_full_path = os.path.join(self.pdfs_dir, pdf_filename)
            with open(pdf_full_path, "wb") as f:
                f.write(base64.b64decode(pdf_b64))
            pdf_rel_path = f"storage/pdfs/{pdf_filename}"
        else:
            pdf_rel_path = "storage/pdfs/sample.pdf"

        # 3. Insert Book into DB
        book_id = self.db.insert_book(
            title=title,
            author=author,
            category=category,
            description=description,
            quantity=quantity,
            cover_path=cover_rel_path,
            pdf_path=pdf_rel_path
        )

        # 4. Generate AI Vector Embedding immediately
        self.ai.encode_and_save_book(book_id, title, author, category, description)

        return {
            "status": "OK",
            "book_id": book_id,
            "message": f"Thêm sách '{title}' và cập nhật Vector AI thành công!"
        }

    def _handle_get_reservations(self, req: Dict[str, Any]) -> Dict[str, Any]:
        user_id = req.get("user_id")  # If None, librarian sees all
        reservations = self.db.get_reservations(user_id=user_id)
        return {"status": "OK", "reservations": reservations}

    def _handle_update_reservation_status(self, req: Dict[str, Any]) -> Dict[str, Any]:
        reservation_id = req.get("reservation_id")
        new_status = req.get("new_status")
        if not reservation_id or not new_status:
            return {"status": "ERROR", "message": "Thông tin phiếu không hợp lệ!"}

        success, msg = self.db.update_reservation_status(reservation_id, new_status)
        return {"status": "OK" if success else "ERROR", "message": msg}

    def _handle_delete_book(self, req: Dict[str, Any]) -> Dict[str, Any]:
        book_id = req.get("book_id")
        if not book_id:
            return {"status": "ERROR", "message": "ID sách không hợp lệ!"}
        self.db.delete_book(book_id)
        self.ai.load_embeddings_from_db()
        return {"status": "OK", "message": "Đã xóa sách khỏi hệ thống!"}

    def _handle_toggle_favorite(self, req: Dict[str, Any]) -> Dict[str, Any]:
        user_id = req.get("user_id")
        book_id = req.get("book_id")
        if not user_id or not book_id:
            return {"status": "ERROR", "message": "Thông tin không hợp lệ!"}
        success, is_fav, msg = self.db.toggle_favorite(user_id, book_id)
        return {"status": "OK" if success else "ERROR", "is_favorite": is_fav, "message": msg}

    def _handle_get_user_favorites(self, req: Dict[str, Any]) -> Dict[str, Any]:
        user_id = req.get("user_id")
        if not user_id:
            return {"status": "ERROR", "message": "Vui lòng đăng nhập để xem sách yêu thích!"}
        favs = self.db.get_user_favorites(user_id)
        return {"status": "OK", "favorites": favs}

    def _handle_get_user_loans(self, req: Dict[str, Any]) -> Dict[str, Any]:
        user_id = req.get("user_id")
        if not user_id:
            return {"status": "ERROR", "message": "Vui lòng đăng nhập để xem danh sách mượn!"}
        loans = self.db.get_user_loans(user_id)
        return {"status": "OK", "loans": loans}

    def _handle_return_book(self, req: Dict[str, Any]) -> Dict[str, Any]:
        loan_id = req.get("loan_id")
        user_id = req.get("user_id")
        if not loan_id or not user_id:
            return {"status": "ERROR", "message": "Thông tin trả sách không hợp lệ!"}
        success, msg = self.db.return_book(loan_id, user_id)
        return {"status": "OK" if success else "ERROR", "message": msg}

    def _handle_cancel_reservation(self, req: Dict[str, Any]) -> Dict[str, Any]:
        res_id = req.get("reservation_id") or req.get("loan_id")
        user_id = req.get("user_id")
        if not res_id or not user_id:
            return {"status": "ERROR", "message": "Thông tin hủy phiếu không hợp lệ!"}
        success, msg = self.db.cancel_reservation(res_id, user_id)
        return {"status": "OK" if success else "ERROR", "message": msg}

    def _handle_get_user_activity(self, req: Dict[str, Any]) -> Dict[str, Any]:
        user_id = req.get("user_id")
        if not user_id:
            return {"status": "ERROR", "message": "Vui lòng đăng nhập để xem hoạt động!"}
        activity = self.db.get_user_activity(user_id)
        return {"status": "OK", **activity}

    def _handle_get_curated_collections(self, req: Dict[str, Any]) -> Dict[str, Any]:
        user_id = req.get("user_id")
        collections = self.db.get_curated_collections(user_id=user_id, ai_engine=self.ai)
        return {"status": "OK", "collections": collections}

    def _handle_get_admin_stats(self, req: Dict[str, Any]) -> Dict[str, Any]:
        stats = self.db.get_admin_dashboard_stats()
        return {"status": "OK", "stats": stats}

    def _handle_get_all_readers(self, req: Dict[str, Any]) -> Dict[str, Any]:
        readers = self.db.get_all_readers()
        return {"status": "OK", "readers": readers}

    def _handle_update_book(self, req: Dict[str, Any]) -> Dict[str, Any]:
        book_id = req.get("book_id")
        title = req.get("title", "").strip()
        author = req.get("author", "").strip()
        category = req.get("category", "Khác").strip()
        quantity = int(req.get("quantity", 1))
        description = req.get("description", "").strip()
        price = int(req.get("price", 0))

        if not book_id or not title:
            return {"status": "ERROR", "message": "Thông tin sách không hợp lệ!"}

        success, msg = self.db.update_book_info(book_id, title, author, category, quantity, description, price)
        if success:
            # Re-index this book in AI
            self.ai.encode_and_save_book(book_id, title, author, category, description)
        return {"status": "OK" if success else "ERROR", "message": msg}

    def _handle_toggle_user_status(self, req: Dict[str, Any]) -> Dict[str, Any]:
        user_id = req.get("user_id")
        if not user_id:
            return {"status": "ERROR", "message": "ID người dùng không hợp lệ!"}
        success, msg = self.db.toggle_user_status(user_id)
        return {"status": "OK" if success else "ERROR", "message": msg}

    def _handle_reindex_ai(self, req: Dict[str, Any]) -> Dict[str, Any]:
        books = self.db.get_all_books()
        count = 0
        for b in books:
            self.ai.encode_and_save_book(
                b["id"], b["title"], b["author"], b.get("category", "Khác"), b.get("description", "")
            )
            count += 1
        return {"status": "OK", "message": f"Đã quét và tái lập chỉ mục thành công {count} cuốn sách vào Vector AI!"}


    def _handle_get_all_books(self, req: Dict[str, Any]) -> Dict[str, Any]:
        """Return all books in library, optionally filtered by category."""
        category = req.get("category")
        books = self.db.get_all_books(category=category if category else None)
        return {"status": "OK", "books": books, "total": len(books)}

    def _handle_add_book(self, req: Dict[str, Any]) -> Dict[str, Any]:
        """Add a new book to the library (admin only)."""
        book = req.get("book", {})
        if not book.get("id") or not book.get("title"):
            return {"status": "ERROR", "message": "Thiếu ID hoặc tiêu đề sách!"}
        try:
            conn = self.db.get_connection()
            cursor = conn.cursor()
            sql = self.db._format_sql("""
                INSERT INTO books (id, title, author, category, description, quantity,
                                   rating, image_url, pdf_url, is_indexed)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """)
            cursor.execute(sql, (
                book["id"], book.get("title", ""), book.get("author", ""),
                book.get("category", "Khác"), book.get("description", ""),
                int(book.get("quantity", 1)), float(book.get("rating", 5.0)),
                book.get("image_url", ""), book.get("pdf_url", ""),
            ))
            conn.commit()
            conn.close()
            # Index into AI
            try:
                self.ai.encode_and_save_book(
                    book["id"], book["title"], book.get("author", ""),
                    book.get("category", ""), book.get("description", "")
                )
            except Exception:
                pass
            return {"status": "OK", "message": f"Đã thêm sách '{book['title']}' thành công!"}
        except Exception as e:
            return {"status": "ERROR", "message": f"Lỗi thêm sách: {e}"}


    def _handle_update_profile(self, req: Dict[str, Any]) -> Dict[str, Any]:
        user_id = req.get("user_id")
        full_name = req.get("full_name", "").strip()
        email = req.get("email", "").strip()
        new_password = req.get("new_password", "")
        avatar = req.get("avatar", None)
        if not user_id or not full_name:
            return {"status": "ERROR", "message": "Vui lòng nhập đầy đủ họ tên!"}
        success, msg, updated_user = self.db.update_user_profile(
            user_id, full_name, email, new_password, avatar
        )
        return {"status": "OK" if success else "ERROR", "message": msg, "user": updated_user}
