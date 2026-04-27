from django.urls import path
from auth_client.views import (
    auth_url_view,
    token_exchange_view,
    logout_view,
    user_info_view
)

urlpatterns = [
    path('auth-url/', auth_url_view, name='auth-url'),

    path('token-exchange/', token_exchange_view, name='token-exchange'),

    path('logout/', logout_view, name='logout'),
    
    path('user-info/', user_info_view, name='user-info'),
]
