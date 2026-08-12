from django.urls import path, include
from rest_framework.routers import DefaultRouter
from server_oauth.views import (
    TokenView, UserInfoView, login_view, token_exchange_view, logout_view, refresh_token_view,
    ApplicationViewSet, ApplicationAccessViewSet, UserRoleViewSet, UserRoleAssignmentViewSet
)

router = DefaultRouter()
router.register(r'applications', ApplicationViewSet)
router.register(r'app-access', ApplicationAccessViewSet)
router.register(r'roles', UserRoleViewSet)
router.register(r'role-assignments', UserRoleAssignmentViewSet)

urlpatterns = [
    path('', include(router.urls)),

    path('token/', TokenView.as_view(), name='token'),

    path('user-info/', UserInfoView.as_view(), name='user-info'),

    path('login/', login_view, name='login'),

    path('token-exchange/', token_exchange_view, name='token-exchange'),

    path('refresh-token/', refresh_token_view, name='refresh-token'),

    path('logout/', logout_view, name='logout'),  # Nova URL para logout
]
