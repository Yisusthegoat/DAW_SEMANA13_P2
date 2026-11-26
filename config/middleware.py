import logging
import time

logger = logging.getLogger('audit')


class AuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.perf_counter()
        response = self.get_response(request)
        if request.path.startswith('/api/'):
            logger.info('method=%s path=%s status=%s user=%s elapsed_ms=%.2f',
                        request.method, request.path, response.status_code,
                        getattr(request.user, 'pk', None), (time.perf_counter() - start) * 1000)
            if response.status_code == 429:
                logger.warning('throttled path=%s', request.path)
        return response
