import { Component, OnInit } from '@angular/core';
import { AuthService } from '../../services/auth.service';
import { Router } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';

@Component({
  selector: 'app-dashboard',
  templateUrl: './dashboard.component.html',
  styleUrls: ['./dashboard.component.scss']
})
export class DashboardComponent implements OnInit {
  userInfo: any = null;
  loading = true;
  loading_text = '';
  error = '';

  constructor(
    private authService: AuthService,
    private router: Router
  ) { }

  ngOnInit(): void {
    // Carrega informações do usuário
    this.loadUserInfo();
  }

  setLoadingText(text: string) {
    this.loading_text = text;
  }

  loadUserInfo(): void {
    this.loading = true;
    this.setLoadingText('Carregando informações do usuário...');
  
    // Primeiro tenta obter informações armazenadas localmente
    this.userInfo = this.authService.getStoredUserInfo();
    
    // Depois atualiza com informações do servidor
    this.authService.getUserInfo().subscribe({
      next: (info) => {
        console.log("info", info);
        this.userInfo = info;
        this.loading = false;
      },
      error: (err: HttpErrorResponse) => {
        this.loading = false; 

        // Se der erro de autorização, redireciona para login
        localStorage.clear();
        this.router.navigate(['/login']); 
        this.error = 'Erro ao carregar informações do usuário.';
        console.error('Erro ao obter informações do usuário:', err);
        
      }
    });
  }

  logout(): void {
    this.loading = true;
    this.setLoadingText('Finalizando sessão...');

    this.authService.logout().subscribe({
      next: () => {
        // O redirecionamento é feito no serviço de autenticação
        console.log('Logout realizado com sucesso');
      },
      error: (err) => {
        console.error('Erro ao fazer logout:', err);
        // Mesmo com erro, limpa a sessão e redireciona
        localStorage.clear();
        this.router.navigate(['/login']);
      }
    });
  }

  hasRole(roleName: string): boolean {
    return this.authService.hasRole(roleName);
  }
}
