import os

from dotenv import load_dotenv
from django.http import HttpResponse
from rest_framework import status
from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from .serializers import RegistrationSerializer, LoginSerializer
from place.clients.redis import RedisClient
load_dotenv()
WIDTH = int(os.getenv('WIDTH'))
HEIGHT = int(os.getenv('HEIGHT'))
CANVAS_KEY = os.getenv('CANVAS_KEY')

r = RedisClient()
class RegistrationView(CreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = RegistrationSerializer

class LoginView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            print("вход успешный")
            return serializer.data
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class IndexView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        try:
            x = request.data.get('x')
            y = request.data.get('y')
            color_id = request.data.get('color_id')

            index = y * WIDTH + x

            r.execute_command(
                "BITFIELD",
                CANVAS_KEY,
                "SET",
                "u5",
                f"#{index}",
                color_id
            )
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_200_OK)


class CanvasView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            canvas = r.get_canvas(CANVAS_KEY) or b""
            canvas_size = (WIDTH * HEIGHT * 5 + 7) // 8
            canvas = canvas[:canvas_size].ljust(canvas_size, b"\x00")

            response = HttpResponse(canvas, content_type="application/octet-stream")
            response["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            return response
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


