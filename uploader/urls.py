from django.urls import path
from .views import FileUploadView, CreateSessionView, upload_page

urlpatterns = [
    path('', upload_page, name='upload-page'),
    path('upload/', FileUploadView.as_view(), name='file-upload'),
    path('session/', CreateSessionView.as_view(), name='create-session'),
]
