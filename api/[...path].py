"""Catch-all Vercel Python function for the academy JSON API."""
import threading
from server import Handler, admin_error_details, init_db

# Initialize lazily on the first API request. Vercel can import a function
# module before database environment variables are ready, so relying only on
# module import may leave the PostgreSQL schema missing in a warm instance.
_initialized = False
_init_lock = threading.Lock()


def ensure_database():
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if not _initialized:
            init_db()
            _initialized = True


class handler(Handler):
    def _is_authenticated_admin(self):
        """Check the existing session without emitting a response."""
        try:
            user = self.user()
            return bool(user and user["role"] == "admin")
        except Exception as exc:
            print(f"Admin diagnostic authorization check failed: {type(exc).__name__}")
            return False

    def _dispatch(self, method):
        try:
            ensure_database()
            return getattr(super(), method)()
        except Exception as exc:
            # The DB bootstrap may fail before Handler.do_GET reaches its own
            # admin-only diagnostics. Verify the existing session first; never
            # expose this exception to unauthenticated or non-admin requests.
            if method == "do_GET" and self.path.split("?", 1)[0] == "/api/admin/overview" and self._is_authenticated_admin():
                print(f"Admin overview failed during database initialization: {type(exc).__name__} sqlstate={getattr(exc, 'sqlstate', None)}")
                return self.send_json(admin_error_details(exc, "initialize database/schema"), 500)
            print(f"API {method} failed: {type(exc).__name__} sqlstate={getattr(exc, 'sqlstate', None)}")
            return self.send_json({
                "error": "تعذر الاتصال بقاعدة البيانات أو حفظ التقدم. تحقق من إعداد DATABASE_URL في Vercel ومن /api/health، ثم أعد المحاولة. لم يُعتمد إنجاز الدرس.",
                "code": "DATABASE_OR_API_ERROR",
            }, 503)

    def do_GET(self):
        return self._dispatch("do_GET")

    def do_POST(self):
        return self._dispatch("do_POST")
