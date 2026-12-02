
import {
  HttpErrorResponse,
  HttpInterceptorFn,
} from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, switchMap, throwError } from 'rxjs';
import { Auth } from '../services/auth';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(Auth);

  const isLoginRequest = req.url.endsWith('/auth/login');
  const isRefreshRequest = req.url.endsWith('/auth/refresh');
  const isLogoutRequest = req.url.endsWith('/auth/logout');

  // Do not intercept login, refresh, or logout requests.
  if (isLoginRequest || isRefreshRequest || isLogoutRequest) {
    return next(req);
  }

  const accessToken = auth.getAccessToken();

  // Send the request normally if no access token exists.
  // The Auth Guard will handle refreshing before protected routes open.
  if (!accessToken) {
    return next(req);
  }

  const authReq = req.clone({
    setHeaders: {
      Authorization: `Bearer ${accessToken}`,
    },
  });

  return next(authReq).pipe(
    catchError((error: unknown) => {
      // Refresh only when the API returns 401 Unauthorized.
      if (
        !(error instanceof HttpErrorResponse) ||
        error.status !== 401
      ) {
        return throwError(() => error);
      }

      // Request a new token pair using the refresh token.
      return auth.refreshToken().pipe(
        switchMap((tokens) => {
          // Retry the original request with the new access token.
          const retryReq = req.clone({
            setHeaders: {
              Authorization: `Bearer ${tokens.access_token}`,
            },
          });

          return next(retryReq);
        }),
        catchError((refreshError: unknown) => {
          // If refreshing fails, end the local session.
          auth.logout();
          return throwError(() => refreshError);
        }),
      );
    }),
  );
};
