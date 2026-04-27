import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { LoginComponent } from './components/login/login.component';
import { CallbackComponent } from './components/callback/callback.component';
import { DashboardComponent } from './components/dashboard/dashboard.component';
import { authGuard } from './guards/auth.guard';

const routes: Routes = [
  { path: '', redirectTo: '/login', pathMatch: 'full' },

  { path: 'login', component: LoginComponent },
  
  { path: 'oauth/callback', component: CallbackComponent },

  { path: 'dashboard', component: DashboardComponent, canActivate: [authGuard]},
  
  // Rota para administradores (exemplo de rota com papel específico)
  { path: 'admin', component: DashboardComponent, canActivate: [authGuard], data: { requiredRole: 'admin' }},
  
  // Rota de fallback
  { path: '**', redirectTo: '/login' }
];

@NgModule({
  imports: [RouterModule.forRoot(routes)],
  exports: [RouterModule]
})
export class AppRoutingModule { }
