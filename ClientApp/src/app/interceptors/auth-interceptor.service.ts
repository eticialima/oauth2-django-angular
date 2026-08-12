import { Injectable } from '@angular/core';
import { HttpRequest, HttpHandler, HttpEvent, HttpInterceptor } from '@angular/common/http';
import { Observable } from 'rxjs';
import { AuthService } from '../services/auth.service';

@Injectable()
export class AuthInterceptorService implements HttpInterceptor {

  constructor(private authService: AuthService) { }

  intercept(request: HttpRequest<any>, next: HttpHandler): Observable<HttpEvent<any>> {
    // Obtém o token de autenticação
    const token = this.authService.getToken();
    
    // Verifica se o token existe e se a requisição é para o ServerApp
    if (token && (request.url.includes('localhost:8001') || request.url.includes('127.0.0.1:8001'))) {
      console.log('Adicionando token à requisição:', request.url);
      // Clona a requisição e adiciona o token no header
      request = request.clone({
        setHeaders: {
          Authorization: `Bearer ${token}`
        }
      });
    }
    
    // Passa a requisição para o próximo handler
    return next.handle(request);
  }
}
