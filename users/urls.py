from django.urls import path
from .views import RegisterView, RetrieveUserView, UserPhotosView, UserResultPhotoView, PhotosView
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('register', RegisterView.as_view()),
    path('me', RetrieveUserView.as_view()),
    path('takephoto', UserPhotosView.as_view()),
    path('postphoto', PhotosView.as_view()),
    path('resultphoto', UserResultPhotoView.as_view())
]