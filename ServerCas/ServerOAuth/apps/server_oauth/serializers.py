from rest_framework import serializers
from django.contrib.auth.models import User, Group
from server_oauth.models import ApplicationAccess, UserRole, UserRoleAssignment
from oauth2_provider.models import Application as OAuth2Application

class UserSerializer(serializers.ModelSerializer):
    groups = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'is_active', 'groups')
        
    def get_groups(self, obj):
        return [{'id': g.id, 'name': g.name} for g in obj.groups.all()]


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ('id', 'name')


class UserRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserRole
        fields = ('id', 'name', 'description')


class ApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = OAuth2Application
        fields = ('id', 'name', 'description', 'client_id', 'client_secret', 'client_type', 'authorization_grant_type', 'redirect_uris', 'skip_authorization', 'created', 'updated')
        read_only_fields = ('client_id', 'client_secret', 'created', 'updated')
        extra_kwargs = {
            'client_secret': {'write_only': True}
        }


class ApplicationAccessSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    group = GroupSerializer(read_only=True)
    application = ApplicationSerializer(read_only=True)
    
    class Meta:
        model = ApplicationAccess
        fields = ('id', 'user', 'group', 'application', 'is_active', 'created', 'updated')


class UserRoleAssignmentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    role = UserRoleSerializer(read_only=True)
    
    class Meta:
        model = UserRoleAssignment
        fields = ('id', 'user', 'role')


class TokenSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    token_type = serializers.CharField()
    expires_in = serializers.IntegerField()
    refresh_token = serializers.CharField(required=False)
    scope = serializers.CharField(required=False)


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(style={'input_type': 'password'})
    client_id = serializers.CharField()
    client_secret = serializers.CharField(required=False)
    grant_type = serializers.CharField(default='password')


class UserInfoSerializer(serializers.Serializer):
    user = UserSerializer() 
    roles = serializers.ListField(child=serializers.DictField())
    applications = serializers.ListField(child=serializers.DictField()) 
