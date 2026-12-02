
import { Component, OnInit, inject } from '@angular/core';
import { Router } from '@angular/router';
import { Auth, UserProfile } from '../../services/auth';

@Component({
  selector: 'app-profile',
  standalone: true,
  imports: [],
  templateUrl: './profile.html',
  styleUrl: './profile.css',
})
export class Profile implements OnInit {
  private auth = inject(Auth);
  private router = inject(Router);

  user: UserProfile | null = null;
  loading = true;
  errorMessage = '';

  ngOnInit(): void {
    this.loadMe();
  }

  loadMe(): void {
    this.loading = true;
    this.errorMessage = '';

    this.auth.getProfile().subscribe({
      next: (profile) => {
        this.user = profile;
      },
      error: (error) => {
        if (error.status === 401) {
          this.auth.logout();
          return;
        }

        this.errorMessage = 'Unable to load your profile.';
        this.loading = false;
      },
      complete: () => {
        this.loading = false;
      },
    });
  }

  logout(): void {
    this.auth.logout();
  }
}
