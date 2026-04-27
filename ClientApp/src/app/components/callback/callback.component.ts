import { Component, OnInit } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-callback',
  templateUrl: './callback.component.html',
  styleUrls: ['./callback.component.scss']
})
export class CallbackComponent implements OnInit {
  loading = true;
  error = '';

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private authService: AuthService
  ) { }

  ngOnInit(): void {
    // Obtém o código de autorização da URL
    this.route.queryParams.subscribe(params => {
      const code = params['code'];
      
      console.log('Callback recebido com código:', code);
      
      if (code) {
        // Troca o código de autorização por tokens
        console.log('Enviando código para troca de token...');
        this.authService.exchangeCodeForToken(code).subscribe({
          next: (response) => {
            console.log('Token recebido com sucesso:', response);
            this.loading = false;
            // Redireciona para o dashboard após autenticação bem-sucedida
            this.router.navigate(['/dashboard']);
          },
          error: (err) => {
            this.loading = false;
            this.error = 'Erro ao processar autenticação. Por favor, tente novamente.';
            console.error('Erro ao trocar código por token:', err);
            console.error('Detalhes do erro:', err.error);
            if (err.error && err.error.error) {
              console.error('Mensagem de erro:', err.error.error);
            }
          }
        });
      } else {
        this.loading = false;
        this.error = 'Código de autorização não fornecido.';
        console.error('Código de autorização não encontrado na URL');
      }
    });
  }
}
