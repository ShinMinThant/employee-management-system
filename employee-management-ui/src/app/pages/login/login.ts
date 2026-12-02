
import { Component, inject ,ChangeDetectorRef } from '@angular/core';
import {
  FormBuilder,
  ReactiveFormsModule,
  Validators,
} from '@angular/forms';
import { Router } from '@angular/router';
import { finalize } from 'rxjs';
import { Auth } from '../../services/auth';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [ReactiveFormsModule],
  templateUrl: './login.html',
  styleUrl: './login.css',
})
export class Login {
  private fb = inject(FormBuilder);
  private auth = inject(Auth);
  private router = inject(Router);
  private cdr = inject(ChangeDetectorRef);

  loading = false;
  showPassword = false;
  submitted = false;
  errorMessage = '';

  loginForm = this.fb.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', Validators.required],
  });


onSubmit(): void {
  if (this.loading) {
    return;
  }

  this.errorMessage = '';
  this.submitted = true;
  this.loginForm.markAllAsTouched();

  if (this.loginForm.invalid) {
    this.cdr.detectChanges();
    return;
  }

  this.loading = true;

  const { email, password } = this.loginForm.getRawValue();

  this.auth
    .login(email.trim(), password)
    .pipe(
      finalize(() => {
        this.loading = false;
        this.cdr.detectChanges();
      }),
    )
    .subscribe({
      next: () => {
        void this.router.navigate(['/employees']);
      },
      error: (error) => {
        this.errorMessage =
          error.status === 401
            ? 'Incorrect email or password.'
            : 'Unable to log in. Please check your connection and try again.';

        this.cdr.detectChanges();
      },
    });
}

}
