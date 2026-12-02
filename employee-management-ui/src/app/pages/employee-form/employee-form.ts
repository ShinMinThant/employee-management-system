import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import {
  EmployeeService,
  EmployeeCreate,
  EmployeeUpdate,
  PositionUpdate,
} from '../../services/employee';

interface PositionForm {
  id?: number;
  name: string;
  description: string;
  effective_date: string;
}

interface EmployeeFormData {
  name: string;
  email: string;
  date_of_birth: string;
  phone: string;
  address: string;
  positions: PositionForm[];
}

@Component({
  selector: 'app-employee-form',
  imports: [FormsModule],
  templateUrl: './employee-form.html',
  styleUrl: './employee-form.css',
})
export class EmployeeForm implements OnInit {
  // Store the employee ID when editing.
  employeeId: number | null = null;

  // Store the employee form data.
  employee: EmployeeFormData = this.emptyEmployee();

  // Store the original data for Cancel.
  private originalEmployee: EmployeeFormData = this.emptyEmployee();

  // Store the deleted position IDs for backend deletion.
  private deletedPositionIds: number[] = [];

  // Store the original deleted position IDs for Cancel.
  private originalDeletePositionsIds: number[] = [];

  isSaving = false;
  isLoading = false;
  submitted = false;

  // ADDED: Display errors on the page.
  formError = '';

  today = this.getTodayDate();

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private employeeService: EmployeeService,
    private cdr: ChangeDetectorRef,
  ) {}

  // Check whether the page is in New or Edit mode.
  ngOnInit(): void {
    const id = this.route.snapshot.paramMap.get('id');

    if (id !== null) {
      this.employeeId = Number(id);
      this.loadSampleEmployee(this.employeeId);
    } else {
      this.saveOriginalData();
    }
  }

  // Create an empty employee form.
  private emptyEmployee(): EmployeeFormData {
    return {
      name: '',
      email: '',
      date_of_birth: '',
      phone: '',
      address: '',
      positions: [],
    };
  }

  // Load employee data from the backend.
  private loadSampleEmployee(id: number): void {
    this.isLoading = true;

    this.employeeService.getEmployee(id).subscribe({
      next: (data) => {
        this.employee = {
          name: data.name,
          email: data.email,
          date_of_birth: data.date_of_birth,
          phone: data.phone,
          address: data.address,
          positions: (data.positions ?? []).map((position) => ({
            id: position.id,
            name: position.name,
            description: position.description,
            effective_date: position.effective_date,
          })),
        };

        this.deletedPositionIds = [];
        this.saveOriginalData();
        this.isLoading = false;
        this.cdr.detectChanges();
      },
      error: (error) => {
        console.error('Failed to load employee:', error);
        this.isLoading = false;
        this.cdr.detectChanges();

        // ADDED: Show the error without an alert.
        this.formError = 'Failed to load employee information.';
      },
    });
  }

  // Save a copy of the current form data.
  private saveOriginalData(): void {
    this.originalEmployee = JSON.parse(
      JSON.stringify(this.employee),
    );

    this.originalDeletePositionsIds = [
      ...this.deletedPositionIds,
    ];
  }

  // Add a new position row.
  addPosition(): void {
    this.employee.positions.push({
      name: '',
      description: '',
      effective_date: '',
    });
    this.submitted = false;
  }

  // Remove a position row and mark existing positions for deletion.
  deletePosition(index: number): void {
    const position = this.employee.positions[index];

    if (!position) {
      return;
    }

    // Only mark existing database positions for deletion.
    if (position.id !== undefined) {
      this.deletedPositionIds.push(position.id);
    }

    // Remove the row from the frontend form.
    this.employee.positions.splice(index, 1);
  }

  // Get today's date in YYYY-MM-DD format.
  private getTodayDate(): string {
    const now = new Date();

    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');

    return `${year}-${month}-${day}`;
  }

  // ADDED: Validate employee fields before saving.
  private validationEmployee(): boolean {
    const name = this.employee.name.trim();
    const email = this.employee.email.trim();
    const dateOfBirth = this.employee.date_of_birth;
    const phone = this.employee.phone.trim();
    const address = this.employee.address.trim();

    const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    const phonePattern = /^[0-9+() -]{7,20}$/;

    return (
      name.length >= 2 &&
      name.length <= 100 &&
      emailPattern.test(email) &&
      !!dateOfBirth &&
      dateOfBirth <= this.today &&
      phonePattern.test(phone) &&
      address.length >= 5
    );
  }

  // Check whether any position row contains data.
  hasPositionData(): boolean {
    return this.employee.positions.some(
      (position) =>
        position.name.trim() !== '' ||
        position.description.trim() !== '' ||
        position.effective_date !== ''
    );
  }

  // Get a validation message for a position field.
  positionError(
    position: PositionForm,
    field: 'name' | 'description' | 'effective_date'
  ): string {
    if (!this.submitted) {
      return '';
    }

    // Existing positions and newly added rows are required.
    const isRequired = position.id !== undefined ||
      this.employee.positions.includes(position);

    if (!isRequired) {
      return '';
    }

    if (field === 'name' && !position.name.trim()) {
      return 'Position name is required.';
    }

    if (
      field === 'description' &&
      !position.description.trim()
    ) {
      return 'Description is required.';
    }

    if (
      field === 'effective_date' &&
      !position.effective_date
    ) {
      return 'Effective date is required.';
    }

    if (
      field === 'effective_date' &&
      position.effective_date > this.today
    ) {
      return 'Future dates are not allowed.';
    }

    return '';
  }

  // Validate all position rows before saving.
  private validationPositions(): boolean {
    return this.employee.positions.every((position) => {
      return (
        this.positionError(position, 'name') === '' &&
        this.positionError(position, 'description') === '' &&
        this.positionError(position, 'effective_date') === ''
      );
    });
  }

  // Save a new employee.
  saveEmployee(): void {
    this.submitted = true;
    this.formError = '';

    if (this.isSaving || this.isLoading) {
      return;
    }

    // ADDED: Validate before sending the request.
    const employeeIsValid = this.validationEmployee();
    const positionsAreValid = this.validationPositions();

    if (!employeeIsValid || !positionsAreValid) {
      return;
    }

    const data: EmployeeCreate = {
      name: this.employee.name.trim(),
      email: this.employee.email.trim(),
      date_of_birth: this.employee.date_of_birth,
      phone: this.employee.phone.trim(),
      address: this.employee.address.trim(),
      positions: this.employee.positions
        .filter(
          (position) =>
            position.name.trim() &&
            position.description.trim() &&
            position.effective_date,
        )
        .map((position) => ({
          name: position.name.trim(),
          description: position.description.trim(),
          effective_date: position.effective_date,
        })),
    };

    this.isSaving = true;

    this.employeeService.createEmployee(data).subscribe({
      next: () => {
        this.router.navigate(['/employees']);
      },
      error: (error) => {
        this.showError('save', error);
        this.isSaving = false;
      },
    });
  }

  // Update an existing employee.
  updateEmployee(): void {
    this.submitted = true;
    this.formError = '';

    if (
      this.employeeId === null ||
      this.isSaving ||
      this.isLoading
    ) {
      return;
    }

    // ADDED: Validate before sending the request.
    const employeeIsValid = this.validationEmployee();
    const positionsAreValid = this.validationPositions();

    if (!employeeIsValid || !positionsAreValid) {
      return;
    }

    const positions: PositionUpdate[] = this.employee.positions
      .filter((position) => {
        // Keep existing positions so backend validation can run.
        if (position.id !== undefined) {
          return true;
        }

        // Ignore completely empty new rows.
        return !!(
          position.name.trim() ||
          position.description.trim() ||
          position.effective_date
        );
      })
      .map((position) => ({
        ...(position.id !== undefined ? { id: position.id } : {}),
        name: position.name.trim(),
        description: position.description.trim(),
        effective_date: position.effective_date,
      }));

    const data: EmployeeUpdate = {
      name: this.employee.name.trim(),
      email: this.employee.email.trim(),
      date_of_birth: this.employee.date_of_birth,
      phone: this.employee.phone.trim(),
      address: this.employee.address.trim(),
      positions,
      delete_position_ids: [
        ...new Set(this.deletedPositionIds),
      ],
    };

    this.isSaving = true;

    this.employeeService
      .updateEmployee(this.employeeId, data)
      .subscribe({
        next: (response) => {
          console.log('Employee updated:', response);
          this.router.navigate(['/employees']);
        },
        error: (error) => {
          this.showError('update', error);
          this.isSaving = false;
        },
      });
  }

  // Display backend and connection errors on the page.
  private showError(action: string, error: any): void {
    console.error('HTTP status:', error.status);
    console.error('Backend response:', error.error);

    const detail = error.error?.detail;

    const message = Array.isArray(detail)
      ? detail
          .map(
            (item: any) =>
              `${item.loc?.join('.')}: ${item.msg}`,
          )
          .join('\n')
      : typeof detail === 'string'
        ? detail
        : error.status === 0
          ? 'Cannot connect to backend. Check FastAPI and CORS.'
          : 'Something went wrong. Please try again.';

    // ADDED: Show errors inline instead of using alert().
    this.formError = `Failed to ${action} employee: ${message}`;
  }

  // Restore original data if changes were made.
  // Navigate to the list if nothing was changed.
  cancelForm(): void {
    const hasChanges =
      JSON.stringify(this.employee) !==
        JSON.stringify(this.originalEmployee) ||
      JSON.stringify(this.deletedPositionIds) !==
        JSON.stringify(this.originalDeletePositionsIds);

    if (hasChanges) {
      this.employee = JSON.parse(
        JSON.stringify(this.originalEmployee),
      );

      this.deletedPositionIds = [
        ...this.originalDeletePositionsIds,
      ];

      this.submitted = false;
      this.formError = '';
    } else {
      this.router.navigate(['/employees']);
    }
  }

  // Navigate back to the employee list.
  goToList(): void {
    this.router.navigate(['/employees']);
  }
}