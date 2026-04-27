import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from '../services/auth.service';

export const authGuard: CanActivateFn = (route, state) => {
  const authService = inject(AuthService);
  const router = inject(Router);
  
  // Verifica se o usuário está autenticado
  if (authService.isAuthenticated()) {
    // Verifica se a rota requer um papel (role) específico
    const requiredRole = route.data['requiredRole'] as string;
    if (requiredRole && !authService.hasRole(requiredRole)) {
      // Usuário não tem o papel necessário, redireciona para o dashboard
      router.navigate(['/dashboard']);
      return false;
    }
    
    // Usuário está autenticado e tem o papel necessário (se requerido)
    return true;
  }
  
  // Usuário não está autenticado, redireciona para o login
  router.navigate(['/login']);
  return false;
};
