"""Catch-all Vercel Python function for the academy JSON API."""
import threading
from server import Handler, init_db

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
    def _dispatch(self, method):
        try:
            ensure_database()
            return getattr(super(), method)()
        except Exception as exc:
            # Keep SQL/connection details out of the public response while leaving
            # a useful error class and SQLSTATE in the Vercel function logs.
            print(f"API {method} failed: {type(exc).__name__} sqlstate={getattr(exc, 'sqlstate', None)}")
            return self.send_json({
                "error": "تعذر الاتصال بقاعدة البيانات أو حفظ التقدم. تحقق من إعداد DATABASE_URL في Vercel ومن /api/health، ثم أعد المحاولة. لم يُعتمد إنجاز الدرس.",
                "code": "DATABASE_OR_API_ERROR",
            }, 503)

    def do_GET(self):
        return self._dispatch("do_GET")

    def do_POST(self):
        return self._dispatch("do_POST")
