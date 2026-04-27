import { Component, OnInit } from '@angular/core';
import { AuthService } from '../../services/auth.service';
import { Router } from '@angular/router';

@Component({
  selector: 'app-login',
  templateUrl: './login.component.html',
  styleUrls: ['./login.component.scss']
})
export class LoginComponent implements OnInit {
  loading = false;
  error = '';

  constructor(
    private authService: AuthService,
    private router: Router
  ) { }

  ngOnInit(): void {
    // Se o usuário já estiver autenticado, redireciona para o dashboard
    if (this.authService.isAuthenticated()) {
      this.router.navigate(['/dashboard']);
    }
  }

  // Login com redirecionamento para o ServerAuth
  loginWithServerAuth(): void {
    this.loading = true;
    this.error = '';

    this.authService.getAuthUrl().subscribe({
      next: (response) => {
        // Redireciona o usuário para a URL de autenticação do ServerAuth
        window.location.href = response.auth_url;
      },
      error: (err) => {
        this.loading = false;
        this.error = 'Erro ao obter URL de autenticação. Por favor, tente novamente.';
        console.error('Erro ao obter URL de autenticação:', err);
      }
    });
  }


}
