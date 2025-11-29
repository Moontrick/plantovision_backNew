from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth import get_user_model
from django.core import exceptions
import random
import string
from io import BytesIO
from PIL import Image, ImageFilter
from datetime import datetime
from .models import UserPhotos, UserResultPhotos
from django.core.files.uploadedfile import SimpleUploadedFile
from dataclasses import dataclass
from metrics.core import Plantoscopy
import os
User = get_user_model()


class UserCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("first_name", "email", "password")

    def validate(self, data):
        user = User(**data)
        password = data.get("password")
        try:
            validate_password(password, user)
        except exceptions.ValidationError as e:
            serializers_errors = serializers.as_serializer_error(e)
            raise exceptions.ValidationError(
                {"password": serializers_errors['non_field_errors']}
            )
        return data

    def create(self, validated_data):
        # Генерируем случайные значения для pers_identifier и secure_number
        pers_identifier = ''.join(random.choices(string.digits, k=4))
        secure_number = ''.join(random.choices(string.ascii_letters + string.digits, k=8))

        user = User.objects.create_user(
            first_name=validated_data["first_name"],
            pers_identifier="".join(random.choices(string.digits, k=4)),  # Генерация pers_identifier
            secure_number="".join(random.choices(string.ascii_letters + string.digits, k=8)),  # Генерация secure_number
            email=validated_data["email"],
            password=validated_data["password"],
        )
        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "first_name", "pers_identifier", "secure_number", "email")


class UserPhotosSerializerView(serializers.ModelSerializer):
    class Meta:
        model = UserPhotos
        fields = ('user_name', 'user_photo', "date_upload", "photo_pers_identifier", "photo_secure_number")


class UserPhotosSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserPhotos
        fields = ('user_name', 'user_photo')

    def create(self, validated_data):
        date_upload = datetime.now().date()
        user_name_id = validated_data.get('user_name')
        user_photo = validated_data.get('user_photo')
        photo_pers_identifier = "".join(random.choices(string.digits, k=4))
        photo_secure_number = "".join(random.choices(string.ascii_letters + string.digits, k=8))

        user_photo_instance = UserPhotos(
            user_name=user_name_id,
            user_photo=user_photo,
            date_upload=date_upload,
            photo_pers_identifier=photo_pers_identifier,
            photo_secure_number=photo_secure_number
        )
        user_photo_instance.save()

        test_img = Image.open(user_photo).convert("RGB")
        print(user_photo)
        metrics = Plantoscopy(f'./media/images/{user_photo}')
        flatness = metrics.calc_flatness()
        print(flatness)
        

        result_k = flatness["coefficient_K"]["result"]
        image_k = flatness["coefficient_K"]["image"]

        result_i = flatness["coefficient_I"]["result"]
        image_i = flatness["coefficient_I"]["image"]


        result = flatness["coefficient_common"]["result"]
        imageresulte = flatness["coefficient_common"]["image"]
        coefficient_alpha = flatness["coefficient_alpha"]
        buffer = BytesIO()
        image_k.save(buffer, format='JPEG')

        
        image_rotated_right = SimpleUploadedFile(f'{photo_pers_identifier}{photo_secure_number}.jpg', buffer.getvalue())

        buffer = BytesIO()
        image_i.save(buffer, format='JPEG')


        user_photo_second = SimpleUploadedFile(f'{photo_pers_identifier}{photo_secure_number}.jpg', buffer.getvalue())


        buffer = BytesIO()
        imageresulte.save(buffer, format='JPEG')
        user_photo_third = SimpleUploadedFile(f'{photo_pers_identifier}{photo_secure_number}.jpg', buffer.getvalue())
        result_view = ""
        preview_result = ""
        if result_k >= 0.3 and result_k <= 0.35: preview_result = "Норма"
        else: preview_result = "Плоскостопие 1 степени"
        result_view = result_view + preview_result + ", "
        if result_i is not None:
            if result_i > 0 and result_i <= 36: result_view = result_view + "Экскавированная стопа, "
            elif result_i > 36 and result_i <= 43: result_view = result_view +"Субэкскавированная стопа, "
            elif result_i > 43 and result_i <= 50: result_view = result_view +"Нормальная стопа, "
            elif result_i > 50 and result_i <= 60: result_view = result_view +"Уплощенная стопа, "
            elif result_i > 60 and result_i <= 70: result_view = result_view +"Плоскостопие, "
            result_i = round(result_i, 2)
        else:
            result_view = "ошибка коэффициента I"
        if coefficient_alpha < 0: result_view = result_view + "Приведения первого пальца"
        elif coefficient_alpha >= 0 and coefficient_alpha <= 10 : result_view = result_view + "Норма"
        else: result_view = result_view + "Вальгусное отклонение первого пальца"
        if result is not None:
            result = round(result, 2)
        else:
            result = 0
        result_k = round(result_k, 2)
        
        coefficient_alpha = round(coefficient_alpha, 2)
        user_photo_instance1 = UserResultPhotos(
            user_photo_first=image_rotated_right,
            user_photo_second=user_photo_second,
            user_photo_third=user_photo_third,
            date_upload=date_upload,
            coeficientcommont=result,
            coeficientK=result_k,
            coeficientI=result_i,
            coefficient_alpha=coefficient_alpha,
            preview_result=preview_result,
            result_view=result_view,
            photo_pers_identifier=photo_pers_identifier,
            photo_secure_number=photo_secure_number
        )
        
        user_photo_instance1.save()

        return user_photo_instance


class UserPhotosResultSerializerView(serializers.ModelSerializer):
    # @dataclass
    class Meta:
        model = UserResultPhotos
        fields = ('user_photo_first', 'user_photo_second', "user_photo_third",
                  "date_upload", "preview_result", "result_view","coeficientcommont", "coeficientK", "coeficientI", "coefficient_alpha",
                  "photo_pers_identifier", "photo_secure_number"
                  )
