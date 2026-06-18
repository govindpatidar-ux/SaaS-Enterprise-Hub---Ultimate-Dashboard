import time
import logging

# Standard production level logging layer stream initialization
logger = logging.getLogger(__name__)

class PerformanceAndSecurityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_time = time.time()
        response = self.get_response(request)
        duration = time.time() - start_time
        
        # Fixed: Replaced raw block print statements with clean production level logs pipeline
        logger.info(f"[MONITOR] Path: {request.path} | User: {request.user} | Execution Speed: {duration:.4f}s")
        
        response['X-Enterprise-Secure-SaaS'] = 'True'
        return response