import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, BehaviorSubject } from 'rxjs';
import { tap, map } from 'rxjs/operators';
import { Router } from '@angular/router';

interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  refresh_token: string;
}

interface UserInfoResponse {
  user: {
    id: number;
    username: string;
    email: string;
    first_name: string;
    last_name: string;
  };
  roles: any[];
  applications: any[];
  token_debug?: {
    access_token: string;
    refresh_token: string;
    token_expires: string;
    token_expired: boolean;
    token_refreshed: boolean;
    time_until_expiry: number;
  };
}

@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private apiUrl = 'http://127.0.0.1:8001/api';
  private authTokenKey = 'auth_token';
  private userInfoKey = 'user_info';

  private isAuthenticatedSubject = new BehaviorSubject<boolean>(this.hasToken());
  public isAuthenticated$ = this.isAuthenticatedSubject.asObservable();

  constructor(
    private http: HttpClient,
    private router: Router
  ) { }

  /**
   * Verifica se o usuário está autenticado
   */
  public isAuthenticated(): boolean {
    return this.hasToken();
  }

  /**
   * Obtém a URL de autenticação do ServerAuth
   */
  public getAuthUrl(): Observable<{auth_url: string}> {
    return this.http.post<{auth_url: string}>(`${this.apiUrl}/oauth/auth-url/`, {});
  }

  /**
   * Troca o código de autorização por tokens
   */
  public exchangeCodeForToken(code: string): Observable<TokenResponse> {
    return this.http.post<TokenResponse>(`${this.apiUrl}/oauth/token-exchange/`, { code })
      .pipe(
        tap(response => {
          // Salva o token
          this.setToken(response);
          // Busca informações do usuário
          this.getUserInfo().subscribe({
            next: (userInfo) => {
              this.setUserInfo(userInfo);
              this.isAuthenticatedSubject.next(true);
            },
            error: (error) => {
              console.error('Erro ao obter informações do usuário:', error);
              this.clearSession();
              this.isAuthenticatedSubject.next(false);
            }
          });
        })
      );
  }

   /**
   * Login direto com username e password
   */
   public loginWithCredentials(username: string, password: string): Observable<TokenResponse> {
    return this.http.post<TokenResponse>(`${this.apiUrl}/oauth/token-exchange/`, { username, password })
      .pipe(
        tap(response => {
          this.setToken(response);
          this.getUserInfo().subscribe({
            next: (userInfo) => {
              this.setUserInfo(userInfo);
              this.isAuthenticatedSubject.next(true);
            },
            error: (error) => {
              console.error('Erro ao obter informações do usuário:', error);
              this.clearSession();
              this.isAuthenticatedSubject.next(false);
            }
          });
        })
      );
  }

  /**
   * Obtém informações do usuário autenticado
   */
  public getUserInfo(): Observable<UserInfoResponse> {
    return this.http.get<UserInfoResponse>(`${this.apiUrl}/oauth/user-info/`, { observe: 'response' })
      .pipe(
        tap(response => {
          // Se recebeu um token debug, atualiza o token local
          if (response.body?.token_debug?.access_token) {
            const tokenResponse: TokenResponse = {
              access_token: response.body.token_debug.access_token,
              refresh_token: response.body.token_debug.refresh_token,
              token_type: 'Bearer',
              expires_in: response.body.token_debug.time_until_expiry
            };
            this.setToken(tokenResponse);
            console.log('[TOKEN] Token atualizado do servidor:', tokenResponse);
          }
        }),
        map(response => response.body as UserInfoResponse)
      );
  }

  /**
   * Realiza logout
   */
  public logout(): Observable<any> {
    return this.http.post(`${this.apiUrl}/oauth/logout/`, {})
      .pipe(
        tap(() => {
          this.clearSession();
          this.isAuthenticatedSubject.next(false);
          this.router.navigate(['/login']);
        })
      );
  }

  /**
   * Obtém o token de autenticação
   */
  public getToken(): string | null {
    return localStorage.getItem(this.authTokenKey);
  }

  /**
   * Obtém informações do usuário armazenadas localmente
   */
  public getStoredUserInfo(): any {
    const userInfo = localStorage.getItem(this.userInfoKey);
    return userInfo ? JSON.parse(userInfo) : null;
  }

  /**
   * Verifica se o usuário tem um determinado papel (role)
   */
  public hasRole(roleName: string): boolean {
    const userInfo = this.getStoredUserInfo();
    if (!userInfo || !userInfo.roles) return false;

    return userInfo.roles.some((role: any) => role.name === roleName);
  }

  /**
   * Verifica se o usuário tem acesso a uma aplicação específica
   */
  public hasAppAccess(clientId: string): boolean {
    const userInfo = this.getStoredUserInfo();
    if (!userInfo || !userInfo.applications) return false;

    return userInfo.applications.some((app: any) => app.client_id === clientId);
  }

  // Métodos privados

  private hasToken(): boolean {
    return !!localStorage.getItem(this.authTokenKey);
  }

  /**
   * Salva os dados da sessão
   */
  private setToken(tokenResponse: TokenResponse): void {
    localStorage.setItem(this.authTokenKey, tokenResponse.access_token);
  }

  private setUserInfo(userInfo: UserInfoResponse): void {
    localStorage.setItem(this.userInfoKey, JSON.stringify(userInfo));
  }

  /**
   * Limpa os dados da sessão
   */
  private clearSession(): void {
    localStorage.removeItem(this.authTokenKey);
    localStorage.removeItem(this.userInfoKey);
  }

  /**
   * Obtém o token formatado para o header Authorization
   */
  public getAuthorizationHeader(): string {
    const token = this.getToken();
    return token ? `Bearer ${token}` : '';
  }
}
