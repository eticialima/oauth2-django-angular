from django.db import models
from django.contrib.auth.models import User, Group
from django.utils.translation import gettext_lazy as _ 
from oauth2_provider.models import Application as OAuth2Application

class ApplicationAccess(models.Model):
    """
    Define quais aplicações um usuário ou grupo tem acesso.
    Na abordagem híbrida, o SERVER apenas controla se o usuário tem acesso à aplicação,
    não as permissões específicas dentro da aplicação.
    """
    application = models.ForeignKey(OAuth2Application, on_delete=models.CASCADE, related_name='accesses')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='app_accesses', null=True, blank=True)
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='app_accesses', null=True, blank=True)
    is_active = models.BooleanField(_('Ativo'), default=True)
    created = models.DateTimeField(_('Criado em'), auto_now_add=True)
    updated = models.DateTimeField(_('Atualizado em'), auto_now=True)
    
    class Meta:
        verbose_name = _('Acesso à Aplicação')
        verbose_name_plural = _('Acessos às Aplicações')
        constraints = [
            models.CheckConstraint(
                check=models.Q(user__isnull=False) | models.Q(group__isnull=False),
                name='user_or_group_not_null'
            ),
            models.UniqueConstraint(
                fields=['application', 'user'],
                condition=models.Q(user__isnull=False),
                name='unique_app_user'
            ),
            models.UniqueConstraint(
                fields=['application', 'group'],
                condition=models.Q(group__isnull=False),
                name='unique_app_group'
            )
        ]

    def __str__(self):
        if self.user:
            return f"{self.user.username} - {self.application.name}"
        return f"{self.group.name} - {self.application.name}"


class UserRole(models.Model):
    """
    Papéis (roles) de alto nível que podem ser atribuídos aos usuários.
    Esses papéis serão enviados para as aplicações cliente para que elas
    possam mapear para permissões específicas.
    """
    name = models.CharField(_('Nome'), max_length=100, unique=True)
    description = models.TextField(_('Descrição'), blank=True)
    
    class Meta:
        verbose_name = _('Papel do Usuário')
        verbose_name_plural = _('Papéis dos Usuários')
        
    def __str__(self):
        return self.name


class UserRoleAssignment(models.Model):
    """
    Atribuição de papéis aos usuários.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='role_assignments')
    role = models.ForeignKey(UserRole, on_delete=models.CASCADE, related_name='user_assignments')
    
    class Meta:
        verbose_name = _('Atribuição de Papel')
        verbose_name_plural = _('Atribuições de Papéis')
        unique_together = ('user', 'role')
        
    def __str__(self):
        return f"{self.user.username} - {self.role.name}"
