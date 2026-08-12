from django.contrib import admin 
from server_oauth.models import ( 
    ApplicationAccess, 
    UserRole, 
    UserRoleAssignment
)   

@admin.register(ApplicationAccess)
class ApplicationAccessAdmin(admin.ModelAdmin):
    list_display = ('application', 'user', 'group', 'is_active', 'created')
    search_fields = ('application__name', 'user__username', 'group__name')
    list_filter = ('application', 'is_active')
    date_hierarchy = 'created'


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name', 'description')


@admin.register(UserRoleAssignment)
class UserRoleAssignmentAdmin(admin.ModelAdmin):
    list_display = ('user', 'role')
    search_fields = ('user__username', 'role__name')
    list_filter = ('role',)
