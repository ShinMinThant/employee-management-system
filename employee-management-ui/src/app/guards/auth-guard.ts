
import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { catchError, map, of } from 'rxjs';
import { Auth } from '../services/auth';

export const authGuard: CanActivateFn = (_route, state) => {
  const auth = inject(Auth);
  const router = inject(Router);

  // An access token already exists.
  if (auth.getAccessToken()) {
    return true;
  }

  // No access token: check whether a refresh token exists.
  if (!auth.getRefreshToken()) {
    return router.createUrlTree(['/login'], {
      queryParams: { returnUrl: state.url },
    });
  }

  // Try to obtain a new access token.
  return auth.refreshToken().pipe(
    map(() => true),
    catchError(() => {
      auth.clearSession();

      return of(
        router.createUrlTree(['/login'], {
          queryParams: { returnUrl: state.url },
        }),
      );
    }),
  );
};
