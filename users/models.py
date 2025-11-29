from django.db import models
from django.contrib.auth.models import BaseUserManager, AbstractBaseUser, PermissionsMixin
from django.contrib.auth import get_user_model


class UserAccountManager(BaseUserManager):
    def create_user(self, first_name, pers_identifier, secure_number, email, password=None):
        if not email:
            raise ValueError("Users must have an email address")

        email = self.normalize_email(email).lower()
        user = self.model(
            first_name=first_name,
            pers_identifier=pers_identifier,
            secure_number=secure_number,
            email=email,
        )

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, first_name, pers_identifier, secure_number, email, password=None):
        user = self.create_user(
            first_name,
            pers_identifier,
            secure_number,
            email,
            password=password,
        )
        user.is_staff = True
        user.is_superuser = True
        user.save(using=self._db)

        return user


class UserAccount(AbstractBaseUser, PermissionsMixin):
    first_name = models.CharField(max_length=255)
    pers_identifier = models.CharField(max_length=255)
    secure_number = models.CharField(max_length=255)
    email = models.EmailField(max_length=255, unique=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserAccountManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ['first_name']


class UserPhotos(models.Model):
    user_name = models.ForeignKey(get_user_model(), on_delete=models.CASCADE, to_field='id')
    user_photo = models.ImageField(upload_to='images/')
    date_upload = models.DateField()
    photo_pers_identifier = models.CharField(max_length=255)
    photo_secure_number = models.CharField(max_length=255)

    def __str__(self):
        return f"Photos for {self.user.email}"


class UserResultPhotos(models.Model):
    user_photo_first = models.ImageField(upload_to='images/result_photo/')
    user_photo_second = models.ImageField(upload_to='images/result_photo/')
    user_photo_third = models.ImageField(upload_to='images/result_photo/', null=True)
    date_upload = models.DateField()
    coeficientcommont = models.CharField(max_length=255, null=True)
    coeficientK = models.CharField(max_length=255, null=True)
    coeficientI= models.CharField(max_length=255, null=True)
    coefficient_alpha=models.CharField(max_length=255, null=True)
    preview_result = models.CharField(max_length=255)
    result_view = models.TextField()
    photo_pers_identifier = models.CharField(max_length=255)
    photo_secure_number = models.CharField(max_length=255)
