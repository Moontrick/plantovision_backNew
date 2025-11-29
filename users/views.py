from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status
import os

from metrics.core import Plantoscopy
from metrics.types import AnalyzeType
from .models import UserPhotos, UserResultPhotos
from .serializers import (
    UserCreateSerializer,
    UserSerializer,
    UserPhotosSerializer,
    UserPhotosSerializerView,
    UserPhotosResultSerializerView
)


class RegisterView(APIView):
    def post(self, request):
        data = request.data
        serializer = UserCreateSerializer(data=data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = serializer.create(serializer.validated_data)
        user = UserSerializer(user)
        return Response(user.data, status=status.HTTP_201_CREATED)


class RetrieveUserView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        user = UserSerializer(user)
        return Response(user.data, status=status.HTTP_200_OK)


class PhotosView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        data = request.data
        serializer = UserPhotosSerializer(data=data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user_photo_instance = serializer.save()

        # image_path = ''
        # analyzer = Plantoscopy(image_path, AnalyzeType.PHOTO)

        return Response(serializer.data, status=status.HTTP_201_CREATED)


class UserResultPhotoView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        print("GET RESULT")
        # import ipdb; ipdb.set_trace()
        photo_pers_identifier = request.data.get('photo_pers_identifier')
        photo_secure_number = request.data.get('photo_secure_number')
        user_result_photos = UserResultPhotos.objects.filter(
            photo_pers_identifier=photo_pers_identifier,
            photo_secure_number=photo_secure_number
        )

        serializer = UserPhotosResultSerializerView(user_result_photos, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UserPhotosView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user_photos = UserPhotos.objects.filter(user_name=request.user)
        serializer = UserPhotosSerializerView(user_photos, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, format=None):
        photo_pers_identifier = request.data.get('photo_pers_identifier')
        photo_secure_number = request.data.get('photo_secure_number')

        # Попытайтесь найти фотографии с переданными идентификаторами
        user_photos = UserPhotos.objects.filter(
            user_name=request.user,
            photo_pers_identifier=photo_pers_identifier,
            photo_secure_number=photo_secure_number
        )

        if user_photos.exists():
            # Удаление файлов из каталога media/images
            for photo in user_photos:
                if os.path.exists(photo.user_photo.path):
                    os.remove(photo.user_photo.path)
            user_photos.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)  # Фотографии успешно удалены
        else:
            return Response(status=status.HTTP_404_NOT_FOUND)  # Фотографии с данными идентификаторами не найдены
