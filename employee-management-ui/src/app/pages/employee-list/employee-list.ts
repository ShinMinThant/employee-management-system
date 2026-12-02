
import {
  Component,
  OnInit,
  ChangeDetectorRef
} from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { EmployeeService, Employee } from '../../services/employee';
import { Auth, UserProfile } from '../../services/auth';

@Component({
  selector: 'app-employee-list',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './employee-list.html',
  styleUrl: './employee-list.css'
})
export class EmployeeListComponent implements OnInit {

  employees: Employee[] = [];
  user: UserProfile | null = null;

  searchTerm = ''; //Search box ထဲမှာ လက်ရှိရိုက်နေတဲ့စာ
  appliedSearchTerm = ''; //Search button နှိပ်ပြီး Backend ကို တကယ်ပို့မယ့် search စာ

  currentPage = 1;
  pageSize = 10;
  totalEmployees = 0;
  totalPages = 1;

  isLoading = false;
  errorMessage = '';

  constructor(
    private employeeService: EmployeeService,
    private router: Router,
    private cdr: ChangeDetectorRef,
    private auth: Auth,
  ) {}

  ngOnInit(): void {
    this.loadEmployees();
    this.loadProfile();
  }

  // Load profile from the backend
  loadProfile(): void {
    this.auth.getProfile().subscribe({
      next: (profile) => {
        this.user = profile;
        this.cdr.detectChanges(); // Trigger change detection to update the view
      },
      error: (error) => {
        console.error('Failed to load user profile:', error);
      }
    });
  }
  logout(): void {
    this.auth.logout();
  }

  // Load employees from the backend with server-side pagination
  loadEmployees(): void {
    this.isLoading = true;
    this.errorMessage = '';

    this.employeeService.getEmployees(
      this.currentPage,
      this.pageSize,
      this.appliedSearchTerm
    ).subscribe({
      next: (response) => {
        this.employees = response.items;
        this.totalEmployees = response.total_count; //Search နဲ့ ကိုက်ညီတဲ့ Employee အရေအတွက်

        this.totalPages = Math.max(
          1,
          Math.ceil(this.totalEmployees / this.pageSize)
        );

        // Handle cases where the current page becomes empty after deletion
        if (
          this.currentPage > this.totalPages
        ) {
          this.currentPage = this.totalPages;
          this.loadEmployees();
          return;
        }

        this.isLoading = false;
        this.cdr.detectChanges(); // Trigger change detection to update the view
      },
      //If request fail,..
      error: (error) => {
        console.error('Failed to load employees:', error);
        this.errorMessage = 'Failed to load employees from the server.';
        this.isLoading = false;
        this.cdr.detectChanges();
      }
    });
  }

  // Keep this getter if employee-list.html uses paginatedEmployees
  get paginatedEmployees(): Employee[] {
    return this.employees;
  }

  // Search employees on the backend
  searchEmployees(): void {
    this.appliedSearchTerm = this.searchTerm.trim();
    this.currentPage = 1;
    this.loadEmployees();
  }

  // Go to the previous page
  previousPage(): void {
    if (this.currentPage > 1) {
      this.currentPage--;
      this.loadEmployees();
    }
  }

  // Go to the next page
  nextPage(): void {
    if (this.currentPage < this.totalPages) {
      this.currentPage++;
      this.loadEmployees();
    }
  }

  // Navigate to the employee creation form
  createEmployee(): void {
    this.router.navigate(['/employees/new']);
  }

  // Navigate to the employee editing form
  editEmployee(id: number): void {
    this.router.navigate(['/employees', id, 'edit']);
  }

  // Delete an employee and refresh the server-side list
  deleteEmployee(id: number): void {
    const confirmed = confirm(
      'Are you sure you want to delete this employee?'
    );

    if (!confirmed) {
      return;
    }

    this.employeeService.deleteEmployee(id).subscribe({
      next: () => {
        this.loadEmployees();
      },
      error: (error) => {
        console.error('Failed to delete employee:', error);
        this.errorMessage = 'Failed to delete employee.';
        this.cdr.detectChanges();
      }
    });
  }
}
