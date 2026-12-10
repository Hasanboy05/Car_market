
import time

class RequestTimeMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        start_time = time.perf_counter()

        response = self.get_response(request)

        end_time = time.perf_counter()

        execution_time = end_time - start_time

        print(f"URL: {request.path}")
        print(f"Bajarilish vaqti: {execution_time:.4f} sekund")
        print("-" * 40)

        return response